"""Motor v2 · distancias en σ y probabilidad de toque validada (fase 0 del lab).

σ_H = desviación típica (poblacional) de los rendimientos logarítmicos de 5 m de los 30 días estrictamente
anteriores a la decisión, escalada a H con √(H·12). Es la definición de MOTOR_V2_FASE0_REGISTRO.md y de
botlab/strategy_library.py.

Probabilidad de que el precio toque un nivel a d·σ_H dentro de 24 h: tabla empírica (modelo B) de H-V2-2,
la única aceptada (errores de validación de 2,0 y 2,4 pp). Informe del lab
strategy-b01364b0d1d4a05e585ced3059cb0272bffc61009c8a166faf3fbdab25a95b10. A 4 h y 7 d ningún modelo pasó:
solo se da la distancia en σ.

Velas: Binance USD-M a través de market_data.get_klines (presupuesto compartido de la app). La primera
consulta de un par descarga 30 días (6 páginas); después solo las velas nuevas (caché en memoria).
"""
from __future__ import annotations

import math
import threading

import numpy as np

STEP = 300_000
WINDOW = 30 * 288              # returns in the σ window
MIN_SHARE = 0.9                # same tolerance as strategy_library (n >= 0.9 w)
PAGE = 1500
TOUCH_24H = ((0.25, 0.7490079365079365), (0.5, 0.5187251984126984), (0.75, 0.3607390873015873),
             (1.0, 0.24615575396825398), (1.5, 0.11879960317460317), (2.0, 0.06312003968253968),
             (2.5, 0.036830357142857144), (3.0, 0.021081349206349208))
TOUCH_SOURCE = "lab H-V2-2 modelo B (24 h), informe strategy-b01364b0"

_cache: dict[str, dict[int, float]] = {}
_lock = threading.Lock()


def _fetch(symbol, start_ms, last_closed_open, get_klines):
    out, cursor = {}, int(start_ms)
    while cursor <= last_closed_open:
        rows = get_klines(symbol, "5m", PAGE, start_time_ms=cursor, end_time_ms=last_closed_open + STEP - 1)
        if not rows:
            break
        for r in rows:
            t = int(r[0])
            if t <= last_closed_open:
                out[t] = float(r[4])
        nxt = int(rows[-1][0]) + STEP
        if nxt <= cursor:
            break
        cursor = nxt
    return out


def closes_5m(symbol, now_ms, get_klines=None):
    """{open_time: close} of closed 5m candles covering the σ window before now_ms (cached per symbol)."""
    if get_klines is None:
        import market_data
        get_klines = market_data.get_klines
    last_closed_open = (int(now_ms) // STEP) * STEP - STEP
    start = last_closed_open - WINDOW * STEP
    with _lock:
        have = {t: c for t, c in _cache.get(symbol, {}).items() if t >= start}
        first = max(have) + STEP if have else start
        if first <= last_closed_open:
            have.update(_fetch(symbol, first, last_closed_open, get_klines))
        _cache[symbol] = have
        return dict(have)


def sigma_h(closes, now_ms, horizon_hours):
    """σ_H from closes strictly before now_ms; None if fewer than 90 % of the window's returns exist."""
    last_closed_open = (int(now_ms) // STEP) * STEP - STEP
    times = [t for t in sorted(closes) if last_closed_open - WINDOW * STEP <= t <= last_closed_open]
    if len(times) < 2:
        return None
    t = np.array(times, dtype=np.int64)
    c = np.array([closes[x] for x in times], dtype=float)
    r = np.diff(np.log(c))[np.diff(t) == STEP]          # only returns between consecutive candles
    if len(r) < MIN_SHARE * WINDOW:
        return None
    return float(np.sqrt(np.mean(r * r) - np.mean(r) ** 2) * math.sqrt(float(horizon_hours) * 12))


def touch_24h(d):
    """Probability of touching a level at d·σ_24h within 24 h (linear between the validated grid points)."""
    if not math.isfinite(d) or d < 0:
        return None
    lo, hi = TOUCH_24H[0], TOUCH_24H[-1]
    if d < lo[0]:
        return dict(probability=lo[1], bound="above", note=f"más del {lo[1]:.0%}")
    if d > hi[0]:
        return dict(probability=hi[1], bound="below", note=f"menos del {hi[1]:.0%}")
    for (d0, p0), (d1, p1) in zip(TOUCH_24H, TOUCH_24H[1:]):
        if d0 <= d <= d1:
            return dict(probability=p0 + (p1 - p0) * (d - d0) / (d1 - d0), bound=None, note=None)
    return None


def distances(side, entry, stop, take, sigma):
    """Distances of SL and TP from the entry in σ_H units (log scale)."""
    if not sigma or sigma <= 0:
        return None
    return dict(sl=abs(math.log(float(stop) / float(entry))) / sigma, tp=abs(math.log(float(take) / float(entry))) / sigma)


TREND_BARS = 28 * 288            # 28 days of 5m candles (C1 / H-V2-1: lookback 672 h)
TREND_PAIRS = ("BTCUSDT", "ETHUSDT", "SOLUSDT", "BNBUSDT", "XRPUSDT", "INJUSDT")
TREND_TESTED_GEOMETRY = dict(sl_sigma=1.5, tp_sigma=3.0)
TREND_GEOMETRY_BAND = dict(sl=(1.0, 2.0), tp=(2.0, 4.0))       # display criterion: "close to what was tested"
# Fase 0 H-V2-1 at 7 d (MOTOR_V2_FASE0_RESULTADOS.md, report strategy-b01364b0): net USDT with 1.000 capital,
# 1 % risk, x2, Kraken fees + funding; null share = share of random-side runs that did as well.
TREND_EVIDENCE_7D = (
    dict(period="2020–22", role="validación", net=731, long=539, short=192, null_share=0.00),
    dict(period="2023–24", role="desarrollo", net=417, long=602, short=-185, null_share=None),
    dict(period="2025", role="validación", net=194, long=124, short=70, null_share=0.02),
    dict(period="2026", role="informativo", net=151, long=22, short=129, null_share=None),
)
TREND_SOURCE = "lab fase 0 H-V2-1 (7 d), informe strategy-b01364b0; MOTOR-1a en prueba sellada M7"
# C1 at 14 d (C_RESULTADOS.md, HIST_2020_2022_RESULTADOS.md): same rule, SL 1,5σ / TP 3σ, close at 14 d; per side.
# Development 2023-24 (+217) is in-sample and has no per-side figures in the report, so it is not shown.
TREND_EVIDENCE_14D = (
    dict(period="2020–22", role="validación", net=370, long=380, short=-10, null_share=0.01),
    dict(period="2025", role="validación", net=130, long=92, short=38, null_share=0.02),
    dict(period="2026", role="informativo", net=122, long=23, short=98, null_share=0.20),
)
# Reference plans (rule that worked): side = 28 d trend, SL/TP in σ of the horizon, close at the horizon.
# exits = (tp, sl, time, total) summed over the reported periods; results = net USDT per 1.000, 1 % risk, by side.
REFERENCE_PLANS = {
    168: (
        dict(key="wide", label="amplia", tested=True, sl_sigma=1.5, tp_sigma=3.0, exits=(90, 218, 1582, 1890),
             exits_scope="2020–2026, 6 criptos",
             results=(dict(period="2020–22", long=539, short=192), dict(period="2023–24", long=602, short=-185),
                      dict(period="2025", long=124, short=70), dict(period="2026", long=22, short=129))),
        dict(key="tight", label="ajustada", tested=False, sl_sigma=1.0, tp_sigma=1.0, exits=(825, 623, 1084, 2532),
             exits_scope="2020–2026, 6 criptos",
             results=(dict(period="2020–22", long=637, short=228), dict(period="2023–24", long=692, short=-196),
                      dict(period="2025", long=101, short=137), dict(period="2026", long=-14, short=199))),
    ),
    336: (
        dict(key="wide", label="amplia", tested=True, sl_sigma=1.5, tp_sigma=3.0, exits=(6, 15, 141, 162),
             exits_scope="2025, 6 criptos",
             results=(dict(period="2020–22", long=380, short=-10), dict(period="2025", long=92, short=38),
                      dict(period="2026", long=23, short=98))),
    ),
}

TREND_EVIDENCE = {168: (TREND_EVIDENCE_7D, TREND_SOURCE),
                  336: (TREND_EVIDENCE_14D, "lab C1 (14 d), C_RESULTADOS y HIST_2020_2022; prueba sellada C1")}


def trend_28d(closes, now_ms, side):
    """Sign of the return over the 28 days before the decision (last closed 5m close vs 28 d earlier)."""
    last = (int(now_ms) // STEP) * STEP - STEP
    first = last - TREND_BARS * STEP
    if last not in closes or first not in closes:
        return dict(available=False, reason="missing_candles")
    ret = closes[last] / closes[first] - 1
    if ret == 0:
        return dict(available=False, reason="flat")
    trend_side = "long" if ret > 0 else "short"
    return dict(available=True, return_28d=float(ret), direction="up" if ret > 0 else "down",
                aligned=(side == trend_side))


def block(symbol, side, entry, stop, take, horizon_hours, now_ms, get_klines=None):
    """σ block for the decision sheet: σ_H, distances, (24 h only) validated touch and (7 d only) 28 d trend."""
    closes = closes_5m(symbol, now_ms, get_klines)
    s = sigma_h(closes, now_ms, horizon_hours)
    if s is None:
        return dict(available=False, reason="insufficient_5m_history")
    d = distances(side, entry, stop, take, s)
    out = dict(available=True, sigma_h=s, horizon_hours=float(horizon_hours), sl_sigma=d["sl"], tp_sigma=d["tp"],
               method="std 5m 30 d x sqrt(H*12) (fase 0)")
    if float(horizon_hours) == 24.0:
        out["touch_24h"] = dict(sl=touch_24h(d["sl"]), tp=touch_24h(d["tp"]), source=TOUCH_SOURCE)
    if int(horizon_hours) in TREND_EVIDENCE:
        evidence, source = TREND_EVIDENCE[int(horizon_hours)]
        t = trend_28d(closes, now_ms, side)
        if t.get("available"):
            lo_sl, hi_sl = TREND_GEOMETRY_BAND["sl"]
            lo_tp, hi_tp = TREND_GEOMETRY_BAND["tp"]
            t.update(tested_pair=symbol in TREND_PAIRS, evidence=list(evidence), source=source, horizon_hours=float(horizon_hours),
                     tested_geometry=TREND_TESTED_GEOMETRY,
                     geometry_close=(lo_sl <= d["sl"] <= hi_sl) and (lo_tp <= d["tp"] <= hi_tp))
        if t.get("available"):
            trend_side = "long" if t["direction"] == "up" else "short"
            sign = 1.0 if trend_side == "long" else -1.0
            t["reference"] = [dict(r, side=trend_side, horizon_hours=float(horizon_hours),
                                   stop=float(entry) * math.exp(-sign * r["sl_sigma"] * s),
                                   take=float(entry) * math.exp(sign * r["tp_sigma"] * s))
                              for r in REFERENCE_PLANS.get(int(horizon_hours), ())]
        out["trend_28d"] = t
    return out
