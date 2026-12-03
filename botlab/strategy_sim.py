"""Phase B strategy simulator: a complete bot over the verified 5m history, net of costs.

Design: outputs/auditoria_claude_20261201/FASE_B_DISENO.md.
- Market data: one regular 5m grid per symbol (missing candles are NaN), cached as .npz.
- A strategy sees closes strictly before the decision candle; entries fill at the
  OPEN of the decision candle (= the close the strategy last saw, next tradable price).
- Each position's exit is resolved once, vectorially, at opening: SL (stop, taker,
  worse price on gaps), TP (limit, maker), optional max hold (market, taker).
  TP and SL inside the same candle count as SL (conservative) and are tallied.
- The book is updated only at decision instants: positions whose exit candle is
  before the decision candle are realised first, so margin is never reused early.
- Funding: every settlement strictly after the entry instant and before the end of the
  exit candle, at the open of the 5m candle containing it (Binance history as proxy).
"""
from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass, field
from datetime import datetime, timezone
from hashlib import sha256
import json
import math
from pathlib import Path

import numpy as np

from . import funding_history as fh
from . import market_history as mh

VERSION = 'lab-strategy-sim-v3-exit-policies'
STEP = mh.INTERVAL_MS
CACHE = mh.LAB_ROOT / 'data' / 'market_history' / 'grid_cache'
SIM_DIRS = mh.DEFAULT_DIRS + (mh.LAB_ROOT / 'data' / 'market_history' / 'binance_usdm_5m_pre2023',)
FEES = {'kraken_eu_perp': dict(maker=0.0002, taker=0.0005), 'all_taker': dict(maker=0.0005, taker=0.0005)}
PERIODS = (('development', 2023, 2024), ('validation', 2025, 2025), ('seen_2026', 2026, 2026))


# ------------------------------------------------------------------ market data

@dataclass
class Market:
    times: np.ndarray                      # open_time ms of the common grid
    o: dict
    h: dict
    l: dict
    c: dict
    symbols: tuple
    funding: dict = field(default_factory=dict)   # symbol -> (times_ms, rates)
    funding_integrity: dict = field(default_factory=dict)

    def index(self, ms):
        return int((ms - int(self.times[0])) // STEP)

    def time(self, i):
        return int(self.times[0]) + i * STEP


def _archives_key(symbol):
    files = mh.archives(symbol, SIM_DIRS)
    return sha256(json.dumps([(p.name, p.stat().st_size) for p in files]).encode()).hexdigest()[:16]


def load_symbol(symbol):
    CACHE.mkdir(parents=True, exist_ok=True)
    path = CACHE / f'{symbol}_{_archives_key(symbol)}.npz'
    if path.exists():
        z = np.load(path)
        return {k: z[k] for k in z.files}
    candles, conflicts, _ = mh.load(symbol, SIM_DIRS)
    if conflicts: raise ValueError(f'conflicting_candles:{symbol}:{len(conflicts)}')
    arr = {k: np.array([c[k] for c in candles], dtype=np.int64 if k == 'open_time' else np.float64)
           for k in ('open_time', 'open', 'high', 'low', 'close')}
    np.savez(path, **arr)
    return arr


def load_market(symbols=mh.SYMBOLS, funding=True):
    raw = {s: load_symbol(s) for s in symbols}
    start = min(int(r['open_time'][0]) for r in raw.values())
    end = max(int(r['open_time'][-1]) for r in raw.values())
    n = (end - start) // STEP + 1
    times = start + np.arange(n, dtype=np.int64) * STEP
    grids = {k: {} for k in 'ohlc'}
    for s, r in raw.items():
        idx = (r['open_time'] - start) // STEP
        for k, src in zip('ohlc', ('open', 'high', 'low', 'close')):
            g = np.full(n, np.nan)
            g[idx] = r[src]
            grids[k][s] = g
    fund, integ = {}, {}
    if funding:
        for s in symbols:
            t, r, _, info = fh.load(s)
            fund[s], integ[s] = (t, r), info
    return Market(times, grids['o'], grids['h'], grids['l'], grids['c'], tuple(symbols), fund, integ)


# ------------------------------------------------------------------ exits

def resolve_exit_policy(m: Market, symbol, side, entry_i, entry_px, tp_px, sl_px, max_hold_i, policy):
    """Dynamic stop (trailing / break-even) recomputed at each 5m close from extremes already seen.

    policy: trail (absolute price distance or None), be_trigger / be_level (absolute prices or None).
    reason: tp, sl (initial stop), stop_moved (trailing or break-even), time, end_of_data.
    """
    o, h, l, c = m.o[symbol], m.h[symbol], m.l[symbol], m.c[symbol]
    n = len(c)
    last = min(n - 1, entry_i + max_hold_i)
    long = side == 'long'
    hh, ll = h[entry_i:last + 1], l[entry_i:last + 1]
    if long:
        ext = np.maximum.accumulate(np.where(np.isnan(hh), -np.inf, hh))
        prev = np.concatenate([[entry_px], np.maximum(ext[:-1], entry_px)])
        stop = np.full(len(hh), sl_px)
        if policy.get('trail') is not None: stop = np.maximum(stop, prev - policy['trail'])
        if policy.get('be_trigger') is not None:
            stop = np.where(prev >= policy['be_trigger'], np.maximum(stop, policy['be_level']), stop)
        sl_hit, tp_hit = ll <= stop, hh >= tp_px
    else:
        ext = np.minimum.accumulate(np.where(np.isnan(ll), np.inf, ll))
        prev = np.concatenate([[entry_px], np.minimum(ext[:-1], entry_px)])
        stop = np.full(len(hh), sl_px)
        if policy.get('trail') is not None: stop = np.minimum(stop, prev + policy['trail'])
        if policy.get('be_trigger') is not None:
            stop = np.where(prev <= policy['be_trigger'], np.minimum(stop, policy['be_level']), stop)
        sl_hit, tp_hit = hh >= stop, ll <= tp_px
    hit = sl_hit | tp_hit
    if hit.any():
        k = int(np.argmax(hit))
        idx = entry_i + k
        if sl_hit[k]:
            level, op = float(stop[k]), o[idx]
            gap = k > 0 and not math.isnan(op) and ((op < level) if long else (op > level))
            return idx, (op if gap else level), ('sl' if level == sl_px else 'stop_moved'), bool(tp_hit[k])
        return idx, tp_px, 'tp', False
    k = last
    while k > entry_i and math.isnan(c[k]): k -= 1
    return last, float(c[k]), ('time' if last == entry_i + max_hold_i else 'end_of_data'), False


def resolve_exit(m: Market, symbol, side, entry_i, entry_px, tp_px, sl_px, max_hold_i=None, chunk=4096):
    """Return (exit_index, exit_price, reason, ambiguous). reason in tp/sl/time/end_of_data."""
    o, h, l, c = m.o[symbol], m.h[symbol], m.l[symbol], m.c[symbol]
    n = len(c)
    last = n - 1 if max_hold_i is None else min(n - 1, entry_i + max_hold_i)
    long = side == 'long'
    i = entry_i
    while i <= last:
        j = min(last + 1, i + chunk)
        hh, ll = h[i:j], l[i:j]
        sl_hit = (ll <= sl_px) if long else (hh >= sl_px)
        tp_hit = (hh >= tp_px) if long else (ll <= tp_px)
        any_hit = sl_hit | tp_hit
        if any_hit.any():
            k = int(np.argmax(any_hit))
            idx = i + k
            if sl_hit[k]:
                op = o[idx]
                gap = idx > entry_i and not math.isnan(op) and ((op < sl_px) if long else (op > sl_px))
                return idx, (op if gap else sl_px), 'sl', bool(tp_hit[k])
            return idx, tp_px, 'tp', False
        i = j
    if max_hold_i is not None and last == entry_i + max_hold_i:
        k = last
        while k > entry_i and math.isnan(c[k]): k -= 1
        return last, float(c[k]), 'time', False
    k = n - 1
    while k > entry_i and math.isnan(c[k]): k -= 1
    return n - 1, float(c[k]), 'end_of_data', False


# ------------------------------------------------------------------ book

@dataclass
class Config:
    start: str = '2023-03-01'
    end: str = '2026-12-01'
    capital: float = 1000.0
    max_leverage: float = 2.0
    max_positions: int = 8
    one_per_symbol: bool = True
    daily_cap: int | None = None
    sizing: str = 'risk_fraction'            # risk_fraction | notional_fraction | net_target
    risk_fraction: float = 0.01               # of realised equity lost at SL (incl. fees)
    notional_fraction: float = 0.25
    net_target: float = 20.0
    fee_profile: str = 'kraken_eu_perp'
    include_funding: bool = True
    max_same_side: int | None = None

    def as_dict(self): return dict(self.__dict__)


def _ms(day): return int(datetime.fromisoformat(day).replace(tzinfo=timezone.utc).timestamp() * 1000)


def size(cfg: Config, equity, free_margin, tp_d, sl_d, fees):
    cap = max(0.0, free_margin) * cfg.max_leverage
    if cfg.sizing == 'risk_fraction':
        notional = equity * cfg.risk_fraction / (sl_d + 2 * fees['taker'])
    elif cfg.sizing == 'notional_fraction':
        notional = equity * cfg.notional_fraction
    elif cfg.sizing == 'net_target':
        edge = tp_d - fees['taker'] - fees['maker']
        if edge <= 0: return None, 'fees_exceed_tp_distance'
        notional = cfg.net_target / edge
        if notional > cap: return None, 'insufficient_margin_for_target'
    else:
        raise ValueError('unknown_sizing')
    notional = min(notional, cap)
    if notional <= 0: return None, 'no_free_margin'
    return notional, None


def flip_exit_index(m: Market, symbol, side, entry_i, exit_i, lookback_days):
    """First later 00:00 decision instant (<= exit_i) where the past return over lookback_days opposes the position."""
    day = 288
    first = entry_i + day - (m.time(entry_i) // STEP) % day if (m.time(entry_i) // STEP) % day else entry_i + day
    idx = np.arange(first, exit_i + 1, day)
    bars = lookback_days * day
    idx = idx[idx - 1 - bars >= 0]
    if not len(idx): return None
    c, o = m.c[symbol], m.o[symbol]
    r = c[idx - 1] / c[idx - 1 - bars] - 1
    against = (r < 0) if side == 'long' else (r > 0)
    against &= np.isfinite(r) & np.isfinite(o[idx])
    k = np.flatnonzero(against)
    return int(idx[k[0]]) if len(k) else None


def funding_pnl(m: Market, symbol, side, qty, entry_i, exit_i):
    if symbol not in m.funding: return 0.0, 0
    t, r = m.funding[symbol]
    a = np.searchsorted(t, m.time(entry_i), side='right')
    b = np.searchsorted(t, m.time(exit_i) + STEP, side='left')
    if b <= a: return 0.0, 0
    idx = np.clip((t[a:b] - int(m.times[0])) // STEP, 0, len(m.times) - 1)
    px = m.o[symbol][idx]
    px = np.where(np.isnan(px), m.c[symbol][np.maximum(idx - 1, 0)], px)
    paid = float(np.nansum(qty * px * r[a:b]))
    return (-paid if side == 'long' else paid), int(b - a)


def open_position(m: Market, cfg: Config, fees, prop, i, realised, open_pos):
    """Portfolio checks, sizing and levels for one proposal at decision candle i.
    Returns (position, None) or (None, skip_reason). The position has no exit yet."""
    s = prop['symbol']
    if cfg.one_per_symbol and any(p['symbol'] == s for p in open_pos): return None, 'symbol_busy'
    if cfg.max_same_side is not None and sum(p['side'] == prop['side'] for p in open_pos) >= cfg.max_same_side:
        return None, 'same_side_cap'
    px = m.o[s][i]
    if math.isnan(px): return None, 'no_price'
    tp_d, sl_d = float(prop['tp']), float(prop['sl'])
    if not (tp_d > 0 and sl_d > 0) or sl_d >= 0.9 / cfg.max_leverage: return None, 'invalid_geometry'
    used = math.fsum(p['notional'] / cfg.max_leverage for p in open_pos)
    notional, why = size(cfg, realised, realised - used, tp_d, sl_d, fees)
    if notional is None: return None, why
    notional *= float(prop.get('weight', 1.0))              # consensus sizing (1.0 for every other strategy)
    if notional <= 0: return None, 'zero_weight'
    long = prop['side'] == 'long'
    hold = prop.get('max_hold_minutes')
    hold_i = None if hold is None else max(1, int(hold) // 5 - 1)   # closes at entry + hold exactly
    pol = prop.get('exit_policy')
    flip_days = (pol or {}).get('flip_lookback_days')
    if pol and set(pol) <= {'flip_lookback_days'}: pol = None
    absolute = None
    if pol:
        if hold_i is None: return None, 'policy_requires_max_hold'
        sgn = 1 if long else -1
        sig = float(prop['sigma'])
        absolute = dict(trail=None if pol.get('trail_sigma') is None else pol['trail_sigma'] * sig * px)
        if pol.get('breakeven_sigma') is not None:
            absolute.update(be_trigger=px * (1 + sgn * pol['breakeven_sigma'] * sig),
                            be_level=px * (1 + sgn * pol.get('breakeven_buffer', 0.001)))
    return dict(symbol=s, side=prop['side'], entry_i=i, entry=px,
                tp_px=px * (1 + tp_d) if long else px * (1 - tp_d), sl_px=px * (1 - sl_d) if long else px * (1 + sl_d),
                notional=notional, hold_i=hold_i, policy=absolute, flip_days=flip_days,
                risk=notional * (sl_d + 2 * fees['taker']), tag=prop.get('tag'), sigma=prop.get('sigma')), None


def decide(m: Market, strategy, cfg: Config, i, realised, open_pos, per_day, skipped):
    """Open new positions at decision candle i (appended to open_pos and returned, exits unresolved)."""
    fees = FEES[cfg.fee_profile]
    day = m.time(i) // 86_400_000
    new = []
    for prop in sorted(strategy.propose(m, i), key=lambda p: -p.get('score', 0.0)):
        if len(open_pos) >= cfg.max_positions: skipped['max_positions'] += 1; break
        if cfg.daily_cap is not None and per_day[day] >= cfg.daily_cap: skipped['daily_cap'] += 1; break
        pos, why = open_position(m, cfg, fees, prop, i, realised, open_pos)
        if pos is None: skipped[why] += 1; continue
        open_pos.append(pos)
        new.append(pos)
        per_day[day] += 1
    return new


def resolve_position(m: Market, cfg: Config, pos):
    """Fill the exit of a position with the data available in m. Returns True if it has closed.
    'end_of_data' means still open (live use); in a full-history run it is the last candle."""
    fees = FEES[cfg.fee_profile]
    s, side, i, px = pos['symbol'], pos['side'], pos['entry_i'], pos['entry']
    if pos.get('policy'):
        ex_i, ex_px, reason, amb = resolve_exit_policy(m, s, side, i, px, pos['tp_px'], pos['sl_px'], pos['hold_i'], pos['policy'])
    else:
        ex_i, ex_px, reason, amb = resolve_exit(m, s, side, i, px, pos['tp_px'], pos['sl_px'], pos['hold_i'])
    if pos.get('flip_days'):
        f = flip_exit_index(m, s, side, i, ex_i, int(pos['flip_days']))
        if f is not None: ex_i, ex_px, reason, amb = f, float(m.o[s][f]), 'flip', False
    long = side == 'long'
    qty = pos['notional'] / px
    gross = qty * ((ex_px - px) if long else (px - ex_px))
    fee = pos['notional'] * fees['taker'] + qty * ex_px * (fees['maker'] if reason == 'tp' else fees['taker'])
    fund, fund_n = funding_pnl(m, s, side, qty, i, ex_i) if cfg.include_funding else (0.0, 0)
    pos.update(exit_i=ex_i, exit=ex_px, reason=reason, ambiguous=amb, gross_pnl=gross, fees=fee, funding=fund,
               funding_events=fund_n, net_pnl=gross - fee + fund)
    return reason != 'end_of_data'


def simulate(m: Market, strategy, cfg: Config):
    start_i, end_i = max(1, m.index(_ms(cfg.start))), min(len(m.times) - 1, m.index(_ms(cfg.end)))
    realised, trades, open_pos, skipped = cfg.capital, [], [], Counter()
    per_day = Counter()
    for i in strategy.decision_indices(m, start_i, end_i):
        still = []
        for p in open_pos:
            if p['exit_i'] < i: realised += p['net_pnl']
            else: still.append(p)
        open_pos = still
        if realised <= 0:
            skipped['ruined'] += 1
            break
        for pos in decide(m, strategy, cfg, i, realised, open_pos, per_day, skipped):
            resolve_position(m, cfg, pos)
            trades.append(pos)
    return dict(trades=trades, skipped=dict(skipped), start_i=start_i, end_i=end_i)


# ------------------------------------------------------------------ metrics

def daily_equity(m: Market, sim, capital):
    """Mark-to-market equity at each UTC day close (realised + open unrealised - entry fee)."""
    day0 = m.time(sim['start_i']) // 86_400_000
    day1 = m.time(sim['end_i']) // 86_400_000
    ndays = int(day1 - day0 + 1)
    realised = np.zeros(ndays)
    unreal = np.zeros(ndays)
    for t in sim['trades']:
        dexit = int(m.time(t['exit_i']) // 86_400_000 - day0)
        if dexit < ndays: realised[dexit] += t['net_pnl']
        d_entry = int(m.time(t['entry_i']) // 86_400_000 - day0)
        for d in range(d_entry, min(dexit, ndays)):
            idx = min(int((day0 + d + 1) * 86_400_000 - m.times[0]) // STEP - 1, len(m.times) - 1)
            px = m.c[t['symbol']][idx]
            if math.isnan(px): continue
            q = t['notional'] / t['entry']
            unreal[d] += q * ((px - t['entry']) if t['side'] == 'long' else (t['entry'] - px)) - t['notional'] * 0.0005
    eq = capital + np.cumsum(realised) + unreal
    return eq


def summary(trades, capital):
    n = len(trades)
    if not n: return dict(trades=0)
    net = math.fsum(t['net_pnl'] for t in trades)
    res = [t for t in trades if t['reason'] in ('tp', 'sl')]
    return dict(trades=n, net_pnl=net, gross_pnl=math.fsum(t['gross_pnl'] for t in trades),
                fees=math.fsum(t['fees'] for t in trades), funding=math.fsum(t.get('funding', 0.0) for t in trades),
                return_pct=100 * net / capital,
                tp_rate_resolved=(sum(t['reason'] == 'tp' for t in res) / len(res)) if res else None,
                reasons=dict(Counter(t['reason'] for t in trades)),
                mean_r=math.fsum(t['net_pnl'] / t['risk'] for t in trades) / n,
                ambiguous_same_candle=sum(t['ambiguous'] for t in trades))


def max_drawdown(eq):
    if len(eq) == 0: return None
    peak = np.maximum.accumulate(eq)
    dd = (eq - peak) / peak
    return float(-dd.min())


def report(m: Market, sim, cfg: Config):
    trades = sim['trades']
    eq = daily_equity(m, sim, cfg.capital)
    year = lambda t: datetime.fromtimestamp(m.time(t['entry_i']) / 1000, timezone.utc).year
    periods = {name: summary([t for t in trades if a <= year(t) <= b], cfg.capital) for name, a, b in PERIODS}
    by = defaultdict(list)
    for t in trades: by[f"{t['symbol']}|{t['side']}"].append(t)
    daily_ret = np.diff(eq) / eq[:-1] if len(eq) > 1 else np.array([])
    day0 = m.time(sim['start_i']) // 86_400_000
    months = {}
    for k, v in enumerate(eq):
        key = datetime.fromtimestamp((day0 + k) * 86_400, timezone.utc).strftime('%Y-%m')
        months.setdefault(key, [v, v])[1] = v
    prev, month_pnl = cfg.capital, {}
    for key in sorted(months):
        month_pnl[key] = months[key][1] - prev
        prev = months[key][1]
    by_year = defaultdict(list)
    for t in trades: by_year[str(year(t))].append(t)
    return dict(all=summary(trades, cfg.capital), periods=periods,
                by_year={y: summary(v, cfg.capital) for y, v in sorted(by_year.items())},
                by_symbol_side={k: dict(trades=len(v), net_pnl=math.fsum(t['net_pnl'] for t in v)) for k, v in sorted(by.items())},
                final_equity=float(eq[-1]) if len(eq) else cfg.capital, max_drawdown=max_drawdown(eq),
                daily_sharpe_annualised=float(daily_ret.mean() / daily_ret.std() * math.sqrt(365)) if len(daily_ret) > 1 and daily_ret.std() > 0 else None,
                daily_volatility=float(daily_ret.std()) if len(daily_ret) > 1 else None,
                worst_month=min(month_pnl.items(), key=lambda kv: kv[1]) if month_pnl else None,
                month_pnl=month_pnl,
                skipped=sim['skipped'],
                funding=('included_binance_history' if cfg.include_funding and m.funding else 'excluded'),
                funding_integrity=m.funding_integrity if cfg.include_funding else None)


def null_comparison(value, null_values):
    arr = np.array(null_values, dtype=float)
    return dict(value=value, null_mean=float(arr.mean()), null_p05=float(np.quantile(arr, 0.05)),
                null_p95=float(np.quantile(arr, 0.95)), share_null_at_or_above=float((arr >= value).mean()), n=len(arr))
