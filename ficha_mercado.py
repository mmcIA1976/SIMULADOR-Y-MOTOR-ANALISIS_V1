"""Ficha v2 · bloque «Qué está pasando ahora»: hechos del mercado en el momento del análisis. No predice nada.

- Cambio a 24 h (Binance USD-M, ventana móvil) del activo y de la media simple de las 6 criptos del simulador.
- Cambio a 7 días: precio actual frente al cierre diario de hace 7 días.
- Volumen 24 h frente a la media diaria de los 30 días completos anteriores.
- Interés abierto: cambio en 24 h (Binance, velas de 1 h) y tamaño en Hyperliquid.
- Funding actual de Hyperliquid (se liquida cada hora): quién paga a quién.
La lectura precio × interés abierto es la descriptiva habitual (quién mueve el precio); el lab no le ha medido
capacidad de predecir (C10, 10/12/2026: tampoco pivotes ni Fibonacci), así que se presenta como contexto.
Cada dato falla por su cuenta; las respuestas se guardan en memoria unos minutos.
"""
from __future__ import annotations

import json
import threading
import time
import urllib.request

SYMBOLS = ("BTCUSDT", "ETHUSDT", "SOLUSDT", "BNBUSDT", "XRPUSDT", "INJUSDT")
HL_URL = "https://api.hyperliquid.xyz/info"
OI_FLAT = 0.01            # |cambio de interés abierto| menor que esto: «apenas cambia»
TTL_FAST, TTL_SLOW = 90, 600

_cache: dict = {}
_lock = threading.Lock()


def _cached(key, ttl, fn):
    now = time.time()
    with _lock:
        hit = _cache.get(key)
        if hit and now - hit[0] < ttl:
            return hit[1]
    value = fn()
    with _lock:
        _cache[key] = (now, value)
    return value


def _hl_contexts():
    req = urllib.request.Request(HL_URL, data=json.dumps({"type": "metaAndAssetCtxs"}).encode(),
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=6) as r:
        meta, ctxs = json.loads(r.read().decode())
    return {u["name"]: c for u, c in zip(meta["universe"], ctxs)}


def _ticker(md, symbol):
    t = md.get_24h_ticker(symbol) or {}
    return dict(change=float(t["priceChangePercent"]) / 100, quote_volume=float(t["quoteVolume"]),
                price=float(t["lastPrice"]))


def _daily(md, symbol):
    rows = md.get_klines(symbol, "1d", 38)
    return [(int(r[0]), float(r[4]), float(r[7])) for r in rows]


def _oi_change(md, symbol):
    rows = md.get_open_interest_history(symbol, period="1h", limit=25)
    vals = [float(r["sumOpenInterestValue"]) for r in rows if r.get("sumOpenInterestValue") not in (None, "")]
    if len(vals) < 20 or vals[0] <= 0:
        return None
    return vals[-1] / vals[0] - 1


def reading(change_24h, oi_change):
    """Descriptive reading of price × open interest (who is moving the price), or None."""
    if change_24h is None or oi_change is None:
        return None
    if abs(oi_change) < OI_FLAT:
        return "oi_flat"
    if change_24h < 0:
        return "down_oi_down" if oi_change < 0 else "down_oi_up"
    return "up_oi_up" if oi_change > 0 else "up_oi_down"


def block(symbol, now_ms=None, md=None, hl=None):
    if md is None:
        import market_data as md
    hl = hl or _hl_contexts
    symbol = symbol.upper()
    out = dict(available=True, symbol=symbol, universe=list(SYMBOLS))
    tickers = {}
    for s in SYMBOLS:
        try:
            tickers[s] = _cached(("t", s), TTL_FAST, lambda s=s: _ticker(md, s))
        except Exception:
            pass
    own = tickers.get(symbol)
    if own:
        out["change_24h"] = own["change"]
        others = [t["change"] for t in tickers.values()]
        if len(others) >= 4:
            out["market_change_24h"] = sum(others) / len(others)
            out["market_n"] = len(others)
            out["relative_24h"] = own["change"] - out["market_change_24h"]
    try:
        days = _cached(("d", symbol), TTL_SLOW, lambda: _daily(md, symbol))
        if len(days) >= 9 and own:
            out["change_7d"] = own["price"] / days[-8][1] - 1
        past = [d[2] for d in days[:-1]][-30:]
        if len(past) >= 20 and own:
            avg = sum(past) / len(past)
            out["volume_24h"] = own["quote_volume"]
            out["volume_avg_30d"] = avg
            out["volume_ratio"] = own["quote_volume"] / avg if avg > 0 else None
    except Exception:
        pass
    try:
        out["oi_change_24h"] = _cached(("oi", symbol), TTL_FAST, lambda: _oi_change(md, symbol))
    except Exception:
        out["oi_change_24h"] = None
    out["reading"] = reading(out.get("change_24h"), out.get("oi_change_24h"))
    try:
        ctx = _cached(("hl",), TTL_FAST, hl).get(symbol[:-4] if symbol.endswith("USDT") else symbol)
        if ctx:
            mark = float(ctx["markPx"])
            f = float(ctx["funding"])
            out["hyperliquid"] = dict(funding_hourly=f, funding_annual=f * 24 * 365,
                                      open_interest_usd=float(ctx["openInterest"]) * mark,
                                      day_volume_usd=float(ctx.get("dayNtlVlm") or 0), mark=mark)
    except Exception:
        pass
    if "change_24h" not in out and "hyperliquid" not in out:
        return dict(available=False, reason="no_market_data")
    return out
