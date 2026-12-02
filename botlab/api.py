"""Read-only API of the online bot laboratory. Requires a logged-in user, like the rest of the app."""
from __future__ import annotations

import json
import math
from pathlib import Path

from fastapi import APIRouter, Cookie, HTTPException

from .bots import BOTS
from .store import TABLES

ORDER = {b['id']: k for k, b in enumerate(BOTS)}
EXPECTATIONS_PATH = Path(__file__).resolve().parent / 'expectations.json'
MIN_DAYS = 30


def load_expectations(path=EXPECTATIONS_PATH):
    try:
        return json.loads(path.read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return {}


EXPECTATIONS = load_expectations()


def place(value, band, higher_is_better=True):
    """Same rule as trading_lab ciclo_mensual.place (percentile bands 5/25/50/75/95)."""
    p = {int(k): v for k, v in band.items()}
    if higher_is_better:
        if value < p[5]: return 'por_debajo_p5'
        if value < p[25]: return 'bajo'
        if value > p[95]: return 'por_encima_p95'
        return 'normal'
    if value > p[95]: return 'peor_que_p95'
    if value > p[75]: return 'alto'
    return 'normal'


def band_for_days(bands, days):
    """bands: {'30': {...}, '90': {...}}; returns (band dict, horizon label) or (None, first_horizon) if too early.
    Percentile values are interpolated linearly in days between the horizons that bracket `days`;
    beyond the longest horizon the longest band is used."""
    hs = sorted(int(h) for h in bands)
    if not hs or days < hs[0]: return None, (hs[0] if hs else None)
    if days >= hs[-1]: return bands[str(hs[-1])], hs[-1]
    lo = max(h for h in hs if h <= days)
    hi = min(h for h in hs if h >= days)
    if lo == hi: return bands[str(lo)], lo
    w = (days - lo) / (hi - lo)
    a, b = bands[str(lo)], bands[str(hi)]
    mix = lambda x, y: {k: x[k] + w * (y[k] - x[k]) for k in x}
    out = dict(return_pct=mix(a['return_pct'], b['return_pct']), max_drawdown_pct=mix(a['max_drawdown_pct'], b['max_drawdown_pct']))
    if 'share_negative' in a and 'share_negative' in b:
        out['share_negative'] = a['share_negative'] + w * (b['share_negative'] - a['share_negative'])
    return out, days


def expectation(bot_id, days, return_pct, drawdown_pct, expectations=None):
    """Where a bot stands against its historical bands for the elapsed horizon (lab study expectativas_bots)."""
    exp = EXPECTATIONS if expectations is None else expectations
    bands = ((exp.get('bots') or {}).get(bot_id) or {}).get('bands') or {}
    if not bands: return dict(status='sin_referencia')
    b, h = band_for_days(bands, days)
    if b is None:
        f = bands[str(h)]
        return dict(status='demasiado_pronto', days=days, min_days=h,
                    next_band=dict(horizon_days=h, return_p5=f['return_pct']['5'], return_p50=f['return_pct']['50'],
                                   return_p95=f['return_pct']['95'], drawdown_p95=f['max_drawdown_pct']['95']))
    ret_pos = place(return_pct, b['return_pct'])
    dd_pos = place(drawdown_pct, b['max_drawdown_pct'], higher_is_better=False)
    if ret_pos == 'por_debajo_p5' or dd_pos == 'peor_que_p95': status = 'por_debajo'
    elif ret_pos == 'por_encima_p95': status = 'por_encima'
    else: status = 'dentro'
    return dict(status=status, days=days, horizon_days=int(h), return_position=ret_pos, drawdown_position=dd_pos,
                return_p5=b['return_pct']['5'], return_p50=b['return_pct']['50'], return_p95=b['return_pct']['95'],
                drawdown_p95=b['max_drawdown_pct']['95'], share_negative=b.get('share_negative'))


def max_drawdown(values):
    peak, worst = None, 0.0
    for v in values:
        peak = v if peak is None or v > peak else peak
        if peak and peak > 0: worst = max(worst, (peak - v) / peak)
    return worst


def _num(x):
    return None if x is None or (isinstance(x, float) and not math.isfinite(x)) else float(x)


def make_router(current_user, connect, session_cookie):
    router = APIRouter()

    def available(db):
        rows = db.execute("SELECT table_name FROM information_schema.tables WHERE table_schema = 'public'").fetchall()
        return set(TABLES) <= {r['table_name'] for r in rows}

    @router.get('/api/botlab/overview')
    def overview(session_token: str | None = Cookie(default=None, alias=session_cookie)) -> dict:
        current_user(session_token)
        with connect() as db:
            if not available(db): return dict(available=False, bots=[])
            bots = db.execute("SELECT id, name, description, start_at, capital, risk_label, validation, status FROM botlab_bots ORDER BY created_at, id").fetchall()
            out = []
            bots = sorted(bots, key=lambda b: ORDER.get(b['id'], len(ORDER)))
            for b in bots:
                eq = db.execute("SELECT day, equity FROM botlab_equity WHERE bot_id = ? ORDER BY day", (b['id'],)).fetchall()
                agg = db.execute("""SELECT count(*) AS n, count(*) FILTER (WHERE net_pnl > 0) AS wins, coalesce(sum(net_pnl), 0) AS net,
                                           coalesce(sum(fees), 0) AS fees, coalesce(sum(funding), 0) AS funding
                                    FROM botlab_positions WHERE bot_id = ? AND status = 'closed'""", (b['id'],)).fetchone()
                op = db.execute("""SELECT count(*) AS n, count(*) FILTER (WHERE side = 'long') AS longs, coalesce(sum(unrealised), 0) AS unreal
                                   FROM botlab_positions WHERE bot_id = ? AND status = 'open'""", (b['id'],)).fetchone()
                values = [float(r['equity']) for r in eq]
                capital = float(b['capital'])
                equity = values[-1] if values else capital
                days = (eq[-1]['day'] - b['start_at'].date()).days + 1 if eq and b['start_at'] else 0
                dd_pct = 100 * max_drawdown([capital] + values)
                out.append(dict(id=b['id'], name=b['name'], description=b['description'], risk_label=b['risk_label'],
                                validation=b['validation'], status=b['status'], start_at=b['start_at'].isoformat() if b['start_at'] else None,
                                capital=capital, equity=equity, return_pct=100 * (equity / capital - 1),
                                max_drawdown=dd_pct, closed_trades=int(agg['n'] or 0),
                                expected=expectation(b['id'], days, 100 * (equity / capital - 1), dd_pct)
                                if b['status'] != 'reference' else None,
                                win_rate=(100 * int(agg['wins']) / int(agg['n'])) if agg['n'] else None,
                                net_closed=_num(agg['net']), fees=_num(agg['fees']), funding=_num(agg['funding']),
                                open_positions=int(op['n'] or 0), open_long=int(op['longs'] or 0), unrealised=_num(op['unreal']),
                                curve=[dict(day=r['day'].isoformat(), equity=float(r['equity'])) for r in eq]))
            run = db.execute("SELECT status, finished_at, last_candle_at FROM botlab_runs ORDER BY id DESC LIMIT 1").fetchone()
            last_ok = db.execute("SELECT finished_at, last_candle_at FROM botlab_runs WHERE status = 'ok' ORDER BY id DESC LIMIT 1").fetchone()
        iso = lambda r, k: r[k].isoformat() if r and r[k] else None
        return dict(available=True, bots=out,
                    last_run=dict(status=run['status'] if run else None, finished_at=iso(run, 'finished_at')),
                    last_ok=dict(finished_at=iso(last_ok, 'finished_at'), last_candle_at=iso(last_ok, 'last_candle_at')),
                    expectations=dict(report_id=EXPECTATIONS.get('report_id'), data_end=EXPECTATIONS.get('data_end')))

    @router.get('/api/botlab/bots/{bot_id}')
    def bot_detail(bot_id: str, session_token: str | None = Cookie(default=None, alias=session_cookie)) -> dict:
        current_user(session_token)
        with connect() as db:
            if not available(db): return dict(available=False)
            b = db.execute("SELECT id, name, description, start_at, capital, risk_label, validation, status FROM botlab_bots WHERE id = ?", (bot_id,)).fetchone()
            if b is None: raise HTTPException(status_code=404, detail='Bot no encontrado')
            cols = """symbol, side, entry_at, entry_price, tp_price, sl_price, notional, risk, status, exit_at, exit_price, reason,
                      gross_pnl, fees, funding, net_pnl, mark_price, unrealised"""
            open_rows = db.execute(f"SELECT {cols} FROM botlab_positions WHERE bot_id = ? AND status = 'open' ORDER BY entry_at", (bot_id,)).fetchall()
            closed_rows = db.execute(f"SELECT {cols} FROM botlab_positions WHERE bot_id = ? AND status = 'closed' ORDER BY exit_at DESC LIMIT 300", (bot_id,)).fetchall()
            eq = db.execute("SELECT day, equity, open_positions FROM botlab_equity WHERE bot_id = ? ORDER BY day", (bot_id,)).fetchall()

        def row(r):
            d = dict(r)
            for k in ('entry_at', 'exit_at'): d[k] = d[k].isoformat() if d.get(k) else None
            return d
        return dict(available=True, bot=dict(b, start_at=b['start_at'].isoformat() if b['start_at'] else None),
                    open=[row(r) for r in open_rows], closed=[row(r) for r in closed_rows],
                    curve=[dict(day=r['day'].isoformat(), equity=float(r['equity']), open_positions=r['open_positions']) for r in eq])

    return router
