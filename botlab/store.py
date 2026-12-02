"""PostgreSQL persistence of the online bot laboratory (tables botlab_*). Separate from contest tables."""
from __future__ import annotations

from datetime import datetime, timezone
import json

TABLES = ('botlab_bots', 'botlab_state', 'botlab_positions', 'botlab_equity', 'botlab_runs')
LOCK_KEY = 74120601                           # pg advisory lock: one runner at a time

KEEP = ('symbol', 'side', 'entry_ms', 'entry', 'tp_px', 'sl_px', 'notional', 'hold_i', 'policy', 'flip_days', 'risk', 'tag', 'sigma')


def ts(ms):
    return None if ms is None else datetime.fromtimestamp(int(ms) / 1000, timezone.utc)


def ms(value):
    return None if value is None else int(value.timestamp() * 1000)


def missing_tables(db):
    rows = db.execute("SELECT table_name FROM information_schema.tables WHERE table_schema = 'public' AND table_name = ANY(%s)",
                      (list(TABLES),)).fetchall()
    return sorted(set(TABLES) - {r['table_name'] for r in rows})


def register_bots(db, bots, first_start_ms):
    """Insert new bots (starting at first_start_ms). Never change an existing bot's definition or start."""
    conflicts = []
    for b in bots:
        definition = json.dumps(dict(strategy=b['strategy'], sim=b['sim'], symbols=b['symbols']), sort_keys=True)
        row = db.execute("SELECT definition FROM botlab_bots WHERE id = %s", (b['id'],)).fetchone()
        if row is None:
            db.execute("""INSERT INTO botlab_bots (id, name, description, definition, start_at, capital, risk_label, validation)
                          VALUES (%s, %s, %s, %s::jsonb, %s, %s, %s, %s)""",
                       (b['id'], b['name'], b['description'], definition, ts(first_start_ms), b['sim']['capital'],
                        b.get('risk_label'), b.get('validation')))
            db.execute("INSERT INTO botlab_state (bot_id, last_decision_at, closed_net) VALUES (%s, %s, 0)",
                       (b['id'], ts(first_start_ms - 1)))
        elif json.dumps(row['definition'], sort_keys=True) != definition:
            conflicts.append(b['id'])
        else:
            db.execute("UPDATE botlab_bots SET name = %s, description = %s, risk_label = %s, validation = %s WHERE id = %s",
                       (b['name'], b['description'], b.get('risk_label'), b.get('validation'), b['id']))
    return conflicts


def load_state(db, bot_id):
    bot = db.execute("SELECT start_at, status FROM botlab_bots WHERE id = %s", (bot_id,)).fetchone()
    st = db.execute("SELECT last_decision_at, closed_net, ruined FROM botlab_state WHERE bot_id = %s", (bot_id,)).fetchone()
    rows = db.execute("""SELECT symbol, side, entry_at, entry_price, tp_price, sl_price, notional, hold_candles, exit_policy,
                                flip_days, risk, tag, sigma FROM botlab_positions WHERE bot_id = %s AND status = 'open'""",
                      (bot_id,)).fetchall()
    open_pos = [dict(symbol=r['symbol'], side=r['side'], entry_ms=ms(r['entry_at']), entry=r['entry_price'], tp_px=r['tp_price'],
                     sl_px=r['sl_price'], notional=r['notional'], hold_i=r['hold_candles'], policy=r['exit_policy'],
                     flip_days=r['flip_days'], risk=r['risk'], tag=r['tag'], sigma=r['sigma']) for r in rows]
    return dict(start_ms=ms(bot['start_at']), status=bot['status'], last_decision_ms=ms(st['last_decision_at']),
                closed_net=float(st['closed_net']), ruined=bool(st['ruined']), open=open_pos)


def save_result(db, bot_id, out, eq, now_ms):
    for p in out['closed'] + out['open']:
        closed = p['exit_ms'] is not None
        db.execute("""
            INSERT INTO botlab_positions (bot_id, symbol, side, entry_at, entry_price, tp_price, sl_price, notional, hold_candles,
                exit_policy, flip_days, risk, tag, sigma, status, exit_at, exit_price, reason, ambiguous, gross_pnl, fees, funding,
                net_pnl, mark_price, unrealised, updated_at)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s::jsonb,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,now())
            ON CONFLICT (bot_id, symbol, entry_at) DO UPDATE SET status = EXCLUDED.status, exit_at = EXCLUDED.exit_at,
                exit_price = EXCLUDED.exit_price, reason = EXCLUDED.reason, ambiguous = EXCLUDED.ambiguous,
                gross_pnl = EXCLUDED.gross_pnl, fees = EXCLUDED.fees, funding = EXCLUDED.funding, net_pnl = EXCLUDED.net_pnl,
                mark_price = EXCLUDED.mark_price, unrealised = EXCLUDED.unrealised, updated_at = now()
            WHERE botlab_positions.status = 'open'""",
            (bot_id, p['symbol'], p['side'], ts(p['entry_ms']), p['entry'], p['tp_px'], p['sl_px'], p['notional'], p['hold_i'],
             json.dumps(p['policy']) if p.get('policy') else None, p.get('flip_days'), p['risk'], p.get('tag'), p.get('sigma'),
             'closed' if closed else 'open', ts(p['exit_ms']), p['exit'] if closed else None, p['reason'] if closed else None,
             bool(p['ambiguous']) if closed else None, p['gross_pnl'] if closed else None, p['fees'] if closed else None,
             p['funding'] if closed else None, p['net_pnl'] if closed else None, p.get('mark'), p.get('unrealised')))
    db.execute("UPDATE botlab_state SET last_decision_at = %s, closed_net = %s, ruined = %s, updated_at = now() WHERE bot_id = %s",
               (ts(out['last_decision_ms']), out['closed_net'], out['ruined'], bot_id))
    db.execute("""INSERT INTO botlab_equity (bot_id, day, equity, realised, unrealised, open_positions, updated_at)
                  VALUES (%s, %s, %s, %s, %s, %s, now())
                  ON CONFLICT (bot_id, day) DO UPDATE SET equity = EXCLUDED.equity, realised = EXCLUDED.realised,
                      unrealised = EXCLUDED.unrealised, open_positions = EXCLUDED.open_positions, updated_at = now()""",
               (bot_id, ts(now_ms).date(), eq['equity'], eq['realised'], eq['unrealised'], eq['open_positions']))


def record_run(db, started, status, last_candle_ms, details):
    db.execute("INSERT INTO botlab_runs (started_at, finished_at, status, last_candle_at, details) VALUES (%s, now(), %s, %s, %s::jsonb)",
               (started, status, ts(last_candle_ms), json.dumps(details, default=str)))
