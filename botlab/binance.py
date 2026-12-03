"""Closed 5m candles and funding history from Binance USD-M, through the app's shared request budget.

Uses market_data.get_klines / get_futures_json, so the bot lab respects the same
Binance budget and failover as the web app and the contest worker.
"""
from __future__ import annotations

import time
import urllib.parse

import numpy as np

from . import strategy_sim as sim

STEP = sim.STEP
HOUR = 3_600_000
PAGE = 1500
PAUSE_SECONDS = 1.5          # spread requests: never a burst against the shared budget
RETRY_SECONDS, RETRIES = 20.0, 15   # budget exhausted: wait and retry (up to ~5 min) instead of failing


def _call(fn, *args, sleep=time.sleep, **kwargs):
    """Paced call through the app's shared Binance budget; waits and retries while it is exhausted."""
    deferred = None
    try:
        from binance_request_budget import BinanceDeferred as deferred
    except ImportError:
        pass
    for attempt in range(RETRIES + 1):
        try:
            out = fn(*args, **kwargs)
            sleep(PAUSE_SECONDS)
            return out
        except Exception as exc:
            if deferred is None or not isinstance(exc, deferred) or attempt == RETRIES: raise
            sleep(RETRY_SECONDS)


def fetch_closed_candles(symbol, start_ms, now_ms, get_klines=None):
    """{open_time: (o, h, l, c)} for closed 5m candles with open_time >= start_ms."""
    if get_klines is None:
        import market_data
        get_klines = market_data.get_klines
    out, cursor = {}, int(start_ms) - int(start_ms) % STEP
    last_closed_open = (int(now_ms) // STEP) * STEP - STEP        # the candle that closed most recently
    while cursor <= last_closed_open:
        rows = _call(get_klines, symbol, '5m', PAGE, start_time_ms=cursor, end_time_ms=last_closed_open + STEP - 1)
        if not rows: break
        for r in rows:
            t = int(r[0])
            if t > last_closed_open or int(r[6]) >= now_ms: continue
            out[t] = (float(r[1]), float(r[2]), float(r[3]), float(r[4]))
        nxt = int(rows[-1][0]) + STEP
        if nxt <= cursor: break
        cursor = nxt
    return out


def fetch_funding(symbol, start_ms, now_ms, get_json=None):
    """(times_ms, rates) of funding settlements in [start_ms, now_ms]."""
    if get_json is None:
        import market_data
        get_json = market_data.get_futures_json
    times, rates, cursor = [], [], int(start_ms)
    while cursor <= now_ms:
        path = (f"/fapi/v1/fundingRate?symbol={urllib.parse.quote(symbol)}&startTime={cursor}"
                f"&endTime={int(now_ms)}&limit=1000")
        rows = _call(get_json, path) or []
        if not rows: break
        for r in rows:
            times.append(int(r['fundingTime'])); rates.append(float(r['fundingRate']))
        nxt = int(rows[-1]['fundingTime']) + 1
        if nxt <= cursor or len(rows) < 1000: break
        cursor = nxt
    order = np.argsort(times)
    return np.array(times, dtype=np.int64)[order], np.array(rates, dtype=np.float64)[order]


def fetch_hourly_closes(symbol, start_ms, end_ms, get_klines=None):
    """{open_time_of_the_last_5m_candle_of_each_hour: close} from closed 1h candles in [start_ms, end_ms).
    The close of an hour equals the close of its last 5m candle, so the 5m grid gets the exact value."""
    if get_klines is None:
        import market_data
        get_klines = market_data.get_klines
    out, cursor = {}, int(start_ms) - int(start_ms) % HOUR
    while cursor < end_ms:
        rows = _call(get_klines, symbol, '1h', PAGE, start_time_ms=cursor, end_time_ms=int(end_ms) - 1)
        if not rows: break
        for r in rows:
            t = int(r[0])
            if t + HOUR > end_ms: continue
            out[t + HOUR - STEP] = float(r[4])
        nxt = int(rows[-1][0]) + HOUR
        if nxt <= cursor: break
        cursor = nxt
    return out


def build_market(candles_by_symbol, funding_by_symbol, start_ms, hourly_closes=None):
    """Regular 5m grid from start_ms to the last candle that every symbol has closed. Where only an hourly close
    is known (older part of the window), the grid holds that close and NaN open/high/low."""
    if not candles_by_symbol or not all(candles_by_symbol.values()):
        raise RuntimeError('no_closed_candles:' + ','.join(s for s, c in candles_by_symbol.items() if not c))
    last = min(max(c) for c in candles_by_symbol.values())
    first = int(start_ms) - int(start_ms) % STEP
    n = (last - first) // STEP + 1
    times = first + np.arange(n, dtype=np.int64) * STEP
    grids = {k: {} for k in 'ohlc'}
    for s, candles in candles_by_symbol.items():
        arr = {k: np.full(n, np.nan) for k in 'ohlc'}
        for t, (o, h, l, c) in candles.items():
            k = (t - first) // STEP
            if 0 <= k < n:
                arr['o'][k], arr['h'][k], arr['l'][k], arr['c'][k] = o, h, l, c
        for t, c in ((hourly_closes or {}).get(s) or {}).items():
            k = (t - first) // STEP
            if 0 <= k < n and np.isnan(arr['c'][k]): arr['c'][k] = c
        for k in 'ohlc': grids[k][s] = arr[k]
    return sim.Market(times, grids['o'], grids['h'], grids['l'], grids['c'], tuple(candles_by_symbol),
                      dict(funding_by_symbol), {})


def now_ms():
    return int(time.time() * 1000)
