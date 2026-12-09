"""Scheduled runner of the online bot laboratory (Railway cron: `python -m botlab.runner`).

Runs, persists and exits. Idempotent: running it twice, or late, gives the same result,
because every exit and decision is computed from closed 5m candles. It never touches the
contest bots, users' operations or any real exchange account.
"""
from __future__ import annotations

from datetime import datetime, timezone
import sys
import traceback

import psycopg
from psycopg.rows import dict_row

from . import binance, engine, store
from .bots import BOTS, BY_ID
from .market_history import SYMBOLS

DAY_MS = engine.DAY_MS
BENCHMARK_ID = 'ref-btc'


def next_midnight_ms(now_ms):
    return (now_ms // DAY_MS + 1) * DAY_MS


def benchmark(db, m, now_i, start_ms):
    """Buy-and-hold BTC with the same 1,000 USDT, from the laboratory start (reference, not a bot)."""
    row = db.execute("SELECT definition FROM botlab_bots WHERE id = %s", (BENCHMARK_ID,)).fetchone()
    c = m.c['BTCUSDT']
    if row is None:
        k = m.index(start_ms)
        if k < 0 or k > now_i or c[k] != c[k]: return None
        px0 = float(m.o['BTCUSDT'][k])
        db.execute("""INSERT INTO botlab_bots (id, name, description, definition, start_at, capital, risk_label, validation, status)
                      VALUES (%s, 'Referencia: mantener BTC', 'Comprar BTC con 1.000 USDT al inicio y no hacer nada más.',
                              %s::jsonb, %s, 1000, '–', 'Referencia de mercado', 'reference')""",
                   (BENCHMARK_ID, store.json.dumps(dict(benchmark='btc_hold', start_price=px0)), store.ts(start_ms)))
    else:
        px0 = float(row['definition']['start_price'])
    k = now_i
    while k > 0 and c[k] != c[k]: k -= 1
    eq = 1000.0 * float(c[k]) / px0
    db.execute("""INSERT INTO botlab_equity (bot_id, day, equity, realised, unrealised, open_positions, updated_at)
                  VALUES (%s, %s, %s, 1000, %s, 1, now())
                  ON CONFLICT (bot_id, day) DO UPDATE SET equity = EXCLUDED.equity, unrealised = EXCLUDED.unrealised, updated_at = now()""",
               (BENCHMARK_ID, store.ts(m.time(now_i)).date(), eq, eq - 1000.0))
    return eq


def run(database_url, now_ms=None, fetch_candles=binance.fetch_closed_candles, fetch_funding=binance.fetch_funding,
        fetch_hourly=binance.fetch_hourly_closes):
    now_ms = now_ms or binance.now_ms()
    started = datetime.now(timezone.utc)
    with psycopg.connect(database_url, row_factory=dict_row, prepare_threshold=None) as db:
        if not db.execute("SELECT pg_try_advisory_xact_lock(%s) AS ok", (store.LOCK_KEY,)).fetchone()['ok']:
            return dict(status='busy')
        missing = store.missing_tables(db)
        if missing: raise RuntimeError('botlab_tables_missing:' + ','.join(missing))
        lab_start = next_midnight_ms(now_ms)
        conflicts = store.register_bots(db, BOTS, lab_start)
        states = {b['id']: store.load_state(db, b['id']) for b in BOTS if b['id'] not in conflicts}
        active = {k: s for k, s in states.items() if s['status'] == 'active' and not s['ruined']}
        if not active:
            store.record_run(db, started, 'idle', None, dict(conflicts=conflicts))
            db.commit()
            return dict(status='idle', conflicts=conflicts)
        needs = [engine.data_needs(BY_ID[k], s, now_ms) for k, s in active.items()]
        fine, start = min(n[0] for n in needs), min(n[1] for n in needs)
        symbols = sorted({s for k in active for s in BY_ID[k]['symbols']} | {'BTCUSDT'}, key=SYMBOLS.index)
        from binance_request_budget import normal_market_requests
        with normal_market_requests():
            candles = {s: fetch_candles(s, fine, now_ms) for s in symbols}
            hourly = {s: fetch_hourly(s, start, fine) for s in symbols} if start < fine else {}
            funding = {s: fetch_funding(s, start, now_ms) for s in symbols}
        m = binance.build_market(candles, funding, start, hourly)
        now_i = len(m.times) - 1
        details = dict(conflicts=conflicts, window_start=store.ts(start), fine_start=store.ts(fine),
                       last_candle=store.ts(m.time(now_i)), bots={})
        for bot_id, state in active.items():
            bot = BY_ID[bot_id]
            out = engine.step(m, bot, state, now_i)
            eq = engine.equity(bot['sim']['capital'], out['closed_net'], out['open'])
            store.save_result(db, bot_id, out, eq, m.time(now_i))
            details['bots'][bot_id] = dict(opened_or_open=len(out['open']), closed_now=len(out['closed']),
                                           equity=round(eq['equity'], 2), skipped=out['skipped'])
        starts = [s['start_ms'] for s in states.values()]
        details['benchmark_equity'] = benchmark(db, m, now_i, min(starts)) if starts else None
        store.record_run(db, started, 'ok', m.time(now_i), details)
        db.commit()
        return dict(status='ok', **details)


def main():
    sys.path.insert(0, '.')
    import db as app_db
    url = app_db.database_url()
    try:
        result = run(url)
        print('botlab_run', result.get('status'), result.get('last_candle'))
    except Exception as exc:
        traceback.print_exc()
        try:
            with psycopg.connect(url, row_factory=dict_row, prepare_threshold=None) as conn:
                store.record_run(conn, datetime.now(timezone.utc), 'error', None, dict(error=repr(exc)[:2000]))
                conn.commit()
        except Exception:
            pass
        sys.exit(1)


if __name__ == '__main__':
    main()
