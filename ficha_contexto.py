"""Motor v2 · segundo lote de la ficha: historial propio (M8), cartera (CORR-1), eventos macro y aviso de SL real.

Nada de esto predice dirección. Son hechos del propio historial, una suma exacta y cifras medidas en el lab:

- M8 (HIST-1, lab/hist_1.py): ventaja de dirección = % TP − media de p_geo entre cierres TP/SL, IC95 por bootstrap
  de días (semilla 20261205, 5.000 réplicas), lectura solo con >= 50 resueltas; SL en σ por tramos con >= 20
  operaciones; margen perdido en el SL = apalancamiento × |SL/entrada − 1|.
  Diferencia declarada con el lab: el σ de cada operación pasada se aproxima con velas de 1 h de los 30 días previos
  (desviación típica × √H), no con el HAR de VOL-1, para no descargar meses de velas de 5 m.
- Cartera (CORR-1_RESULTADOS.md): tabla de salto conjunto con BTC (2020-07..2025), n_eff ~1,5 con >= 3 posiciones.
- Eventos (VOL-1_RESULTADOS.md): FOMC/IPC dentro del plazo a cualquier plazo y los de los 3 últimos días; varianza
  ×2,6/×3,3 a 4 h y ×1,4/×1,3 a 24 h; a 7 d no hay efecto útil y la cifra no se muestra (el evento sí).
- Mercado ahora (ficha_mercado.py): cambio 24 h / 7 d frente al mercado, volumen, interés abierto, funding. Calendario en macro_events.csv (fuentes oficiales Fed y BLS).
"""
from __future__ import annotations

import csv
import math
import threading
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

import decision_kit as dk
import ficha_mercado
from decision_sheet import HORIZON_HOURS, fee_profile

HOUR = 3_600_000
DAY = 86_400_000
SIGMA_DAYS = 30
MAX_HISTORY_DAYS = 400
SEED, BOOT, MIN_RESOLVED, MIN_BIN = 20261205, 5000, 50, 20
SIGMA_BINS = ((0.0, 0.5, "menos de 0,5σ"), (0.5, 1.0, "0,5–1σ"), (1.0, 2.0, "1–2σ"), (2.0, math.inf, "más de 2σ"))

# CORR-1 · P(SL del alt | SL de BTC) y P(SL) normal, mismo lado, 2020-07..2025 (H1 pasa salvo INJ SHORT 24 h / 7 d)
CO_SL = {
    "ETHUSDT": {"long": {4: (.80, .22), 24: (.79, .24), 168: (.83, .25)}, "short": {4: (.71, .21), 24: (.65, .22), 168: (.66, .24)}},
    "SOLUSDT": {"long": {4: (.71, .25), 24: (.70, .24), 168: (.73, .27)}, "short": {4: (.59, .25), 24: (.54, .24), 168: (.60, .27)}},
    "BNBUSDT": {"long": {4: (.75, .25), 24: (.71, .23), 168: (.71, .21)}, "short": {4: (.60, .24), 24: (.45, .21), 168: (.52, .25)}},
    "XRPUSDT": {"long": {4: (.69, .25), 24: (.69, .24), 168: (.71, .25)}, "short": {4: (.44, .18), 24: (.38, .19), 168: (.46, .21)}},
    "INJUSDT": {"long": {4: (.63, .22), 24: (.62, .23), 168: (.76, .26)}, "short": {4: (.52, .22)}},
}
N_EFF = 1.5
MIN_SAME_SIDE = 3

# VOL-1 · varianza en ventanas con anuncio frente a sin anuncio (exp γ). A 7 d no se muestra.
EVENT_EFFECT = {4: {"FOMC": 2.6, "CPI": 3.3}, 24: {"FOMC": 1.4, "CPI": 1.3}}
EVENT_NAMES = {"FOMC": "comunicado de la Fed", "CPI": "IPC de EE. UU."}
EVENTS_FILE = Path(__file__).with_name("macro_events.csv")
RECENT_DAYS = 3

_hourly: dict[str, dict[int, float]] = {}
_lock = threading.Lock()


# ---------------------------------------------------------------- σ de operaciones pasadas (velas de 1 h)
def _fetch_hourly(symbol, start_ms, end_ms, get_klines):
    out, cursor = {}, int(start_ms) - int(start_ms) % HOUR
    while cursor < end_ms:
        rows = get_klines(symbol, "1h", 1500, start_time_ms=cursor, end_time_ms=int(end_ms) - 1)
        if not rows:
            break
        for r in rows:
            t = int(r[0])
            if t + HOUR <= end_ms:
                out[t] = float(r[4])
        nxt = int(rows[-1][0]) + HOUR
        if nxt <= cursor:
            break
        cursor = nxt
    return out


def hourly_closes(symbol, start_ms, now_ms, get_klines=None):
    """{open_time: close} of closed 1h candles in [start_ms, now_ms) (in-memory cache; only missing edges are fetched)."""
    if get_klines is None:
        import market_data
        get_klines = market_data.get_klines
    end = (int(now_ms) // HOUR) * HOUR
    start = int(start_ms) - int(start_ms) % HOUR
    with _lock:
        have = _hourly.setdefault(symbol, {})
        if not have:
            have.update(_fetch_hourly(symbol, start, end, get_klines))
        else:
            first, last = min(have), max(have)
            if start < first:
                have.update(_fetch_hourly(symbol, start, first, get_klines))
            if last + HOUR < end:
                have.update(_fetch_hourly(symbol, last + HOUR, end, get_klines))
        return have


def sigma_at(closes, t_ms, horizon_hours):
    """std of 1h log returns of the 30 days of candles closed before t_ms × √H; None if < 90 % of them exist."""
    last_open = (int(t_ms) // HOUR) * HOUR - HOUR
    times = [t for t in range(last_open - SIGMA_DAYS * 24 * HOUR, last_open + HOUR, HOUR) if t in closes]
    if len(times) < 2:
        return None
    t = np.array(times, dtype=np.int64)
    c = np.log(np.array([closes[x] for x in times], dtype=float))
    r = np.diff(c)[np.diff(t) == HOUR]
    if len(r) < 0.9 * SIGMA_DAYS * 24:
        return None
    return float(r.std() * math.sqrt(float(horizon_hours)))


# ---------------------------------------------------------------- M8 · historial propio
def _ms(value):
    if value is None:
        return None
    if isinstance(value, datetime):
        dt = value
    else:
        dt = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return int(dt.timestamp() * 1000)


def op_features(op):
    e, sl, tp = float(op["entry"]), float(op["stop_loss"]), float(op["take_profit"])
    d_sl, d_tp = abs(math.log(sl / e)), abs(math.log(tp / e))
    lev = float(op.get("leverage") or 0) or None
    return dict(symbol=str(op["symbol"]).upper(), reason=op.get("close_reason"),
                t=_ms(op.get("started_at")) or _ms(op.get("created_at")),
                hours=HORIZON_HOURS.get(op.get("time_horizon"), 24.0), d_sl=d_sl,
                p_geo=d_sl / (d_sl + d_tp) if d_sl + d_tp > 0 else None, leverage=lev,
                margin_loss=min(lev * abs(sl / e - 1), dk.LIQUIDATION_LOSS_FRACTION) if lev else None)


def edge(rows, rng=None):
    """Same estimator as lab/hist_1.edge: TP share − mean p_geo among TP/SL closes, day-block bootstrap."""
    res = [r for r in rows if r["reason"] in ("take_profit", "stop_loss") and r["p_geo"] is not None and r["t"]]
    if not res:
        return dict(n_resolved=0, reading="not_enough", min_resolved=MIN_RESOLVED)
    rng = rng or np.random.default_rng(SEED)
    y = np.array([r["reason"] == "take_profit" for r in res], float)
    p = np.array([r["p_geo"] for r in res])
    d = y - p
    _, inv = np.unique(np.array([r["t"] // DAY for r in res]), return_inverse=True)
    S, N = np.bincount(inv, weights=d), np.bincount(inv).astype(float)
    ix = rng.integers(0, len(S), (BOOT, len(S)))
    b = S[ix].sum(1) / N[ix].sum(1)
    ci = [float(np.quantile(b, .025)), float(np.quantile(b, .975))]
    if len(res) < MIN_RESOLVED:
        reading = "not_enough"
    else:
        reading = "above_chance" if ci[0] > 0 else "below_chance" if ci[1] < 0 else "no_edge_shown"
    return dict(n_resolved=len(res), tp_share=float(y.mean()), mean_p_geo=float(p.mean()), edge=float(d.mean()),
                ci95=ci, reading=reading, min_resolved=MIN_RESOLVED)


def sl_sigma_summary(rows):
    vals = [r for r in rows if r.get("sl_sigma") is not None]
    if not vals:
        return dict(n=0)
    x = np.array([r["sl_sigma"] for r in vals])
    bins = []
    for a, b, label in SIGMA_BINS:
        sel = [r for r in vals if a <= r["sl_sigma"] < b]
        if len(sel) >= MIN_BIN:
            bins.append(dict(label=label, n=len(sel), sl_share=float(np.mean([r["reason"] == "stop_loss" for r in sel]))))
    return dict(n=len(vals), median=float(np.median(x)), bins=bins, min_bin=MIN_BIN,
                method="σ aproximada con velas de 1 h de los 30 días previos a cada operación")


def margin_loss_summary(rows):
    levs = [r["leverage"] for r in rows if r["leverage"]]
    if not levs:
        return dict(n=0)
    values, counts = np.unique(np.array(levs), return_counts=True)
    habitual = float(values[int(np.argmax(counts))])
    x = np.array([r["margin_loss"] for r in rows if r["leverage"] == habitual and r["margin_loss"] is not None])
    if not len(x):
        return dict(n=0)
    return dict(n=int(len(x)), leverage=habitual, share_of_ops=float(counts.max() / len(levs)),
                median=float(np.median(x)), p90=float(np.quantile(x, .9)))


def history(ops, now_ms, get_klines=None):
    """M8 block from the user's closed operations (dicts with the operations columns)."""
    rows = []
    for op in ops:
        try:
            f = op_features(op)
        except (TypeError, ValueError, ZeroDivisionError, KeyError):
            continue
        if f["t"]:
            rows.append(f)
    out = dict(available=True, n_closed=len(rows), edge=edge(rows), margin_loss=margin_loss_summary(rows))
    try:
        by_symbol = {}
        for r in rows:
            if r["t"] < now_ms - MAX_HISTORY_DAYS * DAY:
                continue                           # σ only for the last 400 days (bounded Binance requests)
            by_symbol.setdefault(r["symbol"], []).append(r)
        for symbol, items in by_symbol.items():
            closes = hourly_closes(symbol, min(r["t"] for r in items) - (SIGMA_DAYS + 1) * DAY, now_ms, get_klines)
            for r in items:
                s = sigma_at(closes, r["t"], r["hours"])
                r["sl_sigma"] = r["d_sl"] / s if s else None
        out["sl_sigma"] = sl_sigma_summary(rows)
    except Exception as exc:                       # informative: a Binance failure only drops this part
        out["sl_sigma"] = dict(n=0, error=type(exc).__name__)
    return out


# ---------------------------------------------------------------- Cartera · CORR-1
def loss_at_sl(op):
    """USDT lost if this position's SL fills (fees included; the whole margin if the SL is beyond liquidation)."""
    side, e, sl, tp = op["side"], float(op["entry"]), float(op["stop_loss"]), float(op["take_profit"])
    margin, lev = float(op["margin"]), float(op["leverage"])
    unit = dk.per_notional(side, e, sl, tp, 0.0, dk.PROFILES[fee_profile()])
    if not dk.stop_before_liquidation(unit["move_sl"], lev):
        return margin * dk.LIQUIDATION_LOSS_FRACTION
    return margin * lev * unit["loss"]


def co_sl(symbol_a, symbol_b, side, hours):
    """CORR-1 figure for a pair that includes BTC, or None."""
    pair = {symbol_a, symbol_b}
    if "BTCUSDT" not in pair or len(pair) != 2:
        return None
    alt = (pair - {"BTCUSDT"}).pop()
    hit = CO_SL.get(alt, {}).get(side, {}).get(int(hours))
    return None if hit is None else dict(alt=alt, conditional=hit[0], normal=hit[1])


def portfolio(open_ops, new_op, new_loss, capital):
    """Sum of SL losses (open training positions + this plan), BTC co-SL facts and the n_eff message."""
    losses = []
    for op in open_ops:
        try:
            losses.append(loss_at_sl(op))
        except (TypeError, ValueError, KeyError):
            continue
    total = sum(losses) + float(new_loss)
    side, symbol = new_op["side"], new_op["symbol"].upper()
    hours = HORIZON_HOURS.get(new_op.get("time_horizon"), 24.0)
    same = [op for op in open_ops if op.get("side") == side]
    pairs, seen = [], set()
    for op in same:
        fact = co_sl(symbol, str(op["symbol"]).upper(), side, hours)
        if fact and fact["alt"] not in seen:
            seen.add(fact["alt"])
            pairs.append(fact)
    n_same = len(same) + 1
    return dict(available=True, open_positions=len(open_ops), total_loss=total,
                total_share=total / capital if capital else None, side=side, hours=hours, same_side=n_same,
                co_sl=pairs, n_eff=N_EFF if n_same >= MIN_SAME_SIDE else None)


# ---------------------------------------------------------------- Eventos FOMC / IPC
def load_events(path=EVENTS_FILE):
    out = []
    with open(path, newline="", encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            out.append(dict(event=r["event"], utc_ms=_ms(r["utc"]), source=r["source"]))
    return out


def events(now_ms, hours, calendar=None):
    """Scheduled FOMC/CPI releases inside (now, now + H] at any horizon, plus those of the last 3 days.
    The measured effect (VOL-1) is attached only at 4 h and 24 h; at 7 d it is not useful and is not shown."""
    effect = EVENT_EFFECT.get(int(hours))
    calendar = load_events() if calendar is None else calendar
    end = now_ms + int(hours * HOUR)
    items = []
    for e in calendar:
        if now_ms < e["utc_ms"] <= end:
            item = dict(event=e["event"], name=EVENT_NAMES[e["event"]], utc_ms=e["utc_ms"])
            if effect is not None:
                item.update(variance_ratio=effect[e["event"]], move_ratio=math.sqrt(effect[e["event"]]))
            items.append(item)
    recent = [dict(event=e["event"], name=EVENT_NAMES[e["event"]], utc_ms=e["utc_ms"])
              for e in calendar if now_ms - RECENT_DAYS * DAY <= e["utc_ms"] <= now_ms]
    nxt = {}
    for e in sorted((e for e in calendar if e["utc_ms"] > end), key=lambda e: e["utc_ms"]):
        nxt.setdefault(e["event"], dict(event=e["event"], name=EVENT_NAMES[e["event"]], utc_ms=e["utc_ms"]))
    all_future = [e["utc_ms"] for e in calendar if e["utc_ms"] > now_ms]
    return dict(available=True, shown=bool(items or recent), items=items, recent=recent,
                next_after=sorted(nxt.values(), key=lambda e: e["utc_ms"]), effect_measured=effect is not None,
                calendar_until_ms=max(all_future) if all_future else None)


# ---------------------------------------------------------------- Lectura de la base de datos
COLUMNS = "symbol, side, entry, stop_loss, take_profit, margin, leverage, time_horizon, started_at, created_at, close_reason, mode"


def user_operations(db, user_id):
    closed = db.execute(f"SELECT {COLUMNS} FROM operations WHERE user_id = ? AND status = 'CLOSED'", (user_id,)).fetchall()
    open_ = db.execute(f"SELECT {COLUMNS} FROM operations WHERE user_id = ? AND mode = 'training' "
                       "AND status IN ('OPEN', 'PENDING_ENTRY')", (user_id,)).fetchall()
    return [dict(r) for r in closed], [dict(r) for r in open_]


def build(db, user_id, proposal, sheet, now_ms, get_klines=None, market_block=None):
    """All second-batch blocks; each one fails on its own without breaking the analysis."""
    out = {}
    try:
        closed, open_ops = user_operations(db, user_id)
    except Exception as exc:
        err = dict(available=False, reason=type(exc).__name__)
        return dict(history=err, portfolio=err, events=_safe(lambda: events(now_ms, HORIZON_HOURS.get(proposal["time_horizon"], 24.0))))
    out["history"] = _safe(lambda: history(closed, now_ms, get_klines))
    if out["history"].get("available") and (out["history"].get("sl_sigma") or {}).get("n"):
        try:                                       # this plan with the same 1 h σ, so the comparison is like for like
            hours = HORIZON_HOURS.get(proposal["time_horizon"], 24.0)
            sym = str(proposal["symbol"]).upper()
            s = sigma_at(hourly_closes(sym, now_ms - (SIGMA_DAYS + 1) * DAY, now_ms, get_klines), now_ms, hours)
            if s and proposal.get("entry") and proposal.get("stop_loss"):
                out["history"]["sl_sigma"]["this_plan"] = abs(math.log(float(proposal["stop_loss"]) / float(proposal["entry"]))) / s
        except Exception:
            pass
    new_loss = ((sheet or {}).get("chosen") or {}).get("loss_usdt")
    liq = (sheet or {}).get("liquidation") or {}
    if liq.get("stop_beyond"):
        new_loss = liq.get("margin_lost")
    out["portfolio"] = (_safe(lambda: portfolio(open_ops, proposal, new_loss, float(sheet.get("capital") or 0)))
                        if new_loss is not None else dict(available=False, reason="no_sheet"))
    out["events"] = _safe(lambda: events(now_ms, HORIZON_HOURS.get(proposal["time_horizon"], 24.0)))
    out["market"] = _safe(lambda: (market_block or ficha_mercado.block)(str(proposal["symbol"]).upper(), now_ms))
    return out


def _safe(fn):
    try:
        return fn()
    except Exception as exc:
        return dict(available=False, reason=type(exc).__name__)
