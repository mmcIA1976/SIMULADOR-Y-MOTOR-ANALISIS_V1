"""Incremental execution of a paper bot with the lab's own functions (decide / resolve_position).

Each run receives a window of closed 5m candles ending at `now_i` and the persisted state.
Positions are re-resolved with all data available; decisions not yet processed are taken
in order, realising first the positions whose exit candle is before each decision, exactly
as strategy_sim.simulate does. tests/test_botlab.py checks run-by-run == one full run.
"""
from __future__ import annotations

from collections import Counter
import math

import numpy as np

from . import strategy_library as lib
from . import strategy_sim as sim

DAY_MS = 86_400_000
EXIT_LOOKBACK_DAYS = 29          # flip exits read the 28 d return before each check
DECISION_LOOKBACK_DAYS = 61      # 30 d sigma + 28 d trend (+ margin)


def build_strategy(bot):
    spec = dict(bot['strategy'])
    return lib.REGISTRY[spec.pop('name')](tuple(bot['symbols']), **spec)


def config(bot):
    return sim.Config(**bot['sim'])


def window_start_ms(state, now_ms):
    """Earliest candle a run needs for this bot."""
    need = []
    for p in state['open']: need.append(p['entry_ms'] - EXIT_LOOKBACK_DAYS * DAY_MS)
    first_pending = max(state['last_decision_ms'] + 1, state['start_ms'])
    if first_pending <= now_ms: need.append(first_pending - DECISION_LOOKBACK_DAYS * DAY_MS)
    return min(need) if need else now_ms - DAY_MS


def lookback_days(bot):
    """Longest close-to-close lookback the bot reads (trend, consensus/window rules, trend-flip exits)."""
    s = bot['strategy']
    days = [s.get('lookback_hours', 24) / 24.0, s.get('flip_lookback_days') or 0]
    days += list(s.get('ensemble_days') or []) + list(s.get('windows_days') or [])
    return max(days)


def next_decision_ms(bot, from_ms):
    """First decision instant (cadence grid, e.g. 00:00 UTC daily) at or after from_ms."""
    cad = int(bot['strategy'].get('cadence_minutes', 60)) * 60_000
    off = int(bot['strategy'].get('cadence_offset_minutes', 0)) * 60_000
    return -(-(int(from_ms) - off) // cad) * cad + off


def data_needs(bot, state, now_ms):
    """(fine_start, coarse_start): 5m candles are needed from fine_start (30 d sigma before pending decisions,
    exits since the oldest open entry); before that only the 00:00 closes, from coarse_start (trend lookbacks)."""
    sigma_days = bot['strategy'].get('sigma_days', 30)
    lb = lookback_days(bot)
    fine, coarse = [], []
    first_pending = next_decision_ms(bot, max(int(state['last_decision_ms']) + 1, int(state['start_ms'])))
    if first_pending <= now_ms:                      # a real decision instant has passed and is not processed
        fine.append(first_pending - (sigma_days + 1) * DAY_MS)
        coarse.append(first_pending - (lb + 2) * DAY_MS)
    for p in state['open']:
        fine.append(int(p['entry_ms']))
        coarse.append(int(p['entry_ms']) - ((bot['strategy'].get('flip_lookback_days') or 0) + 2) * DAY_MS)
    if not fine: return now_ms - DAY_MS, now_ms - DAY_MS
    f = min(fine)
    return f, min([f] + coarse)


def window(m: sim.Market, a, b):
    """Sub-market with candles [a, b] (inclusive indices) of a larger one (tests and backfills)."""
    sl = slice(a, b + 1)
    return sim.Market(m.times[sl], {s: m.o[s][sl] for s in m.symbols}, {s: m.h[s][sl] for s in m.symbols},
                      {s: m.l[s][sl] for s in m.symbols}, {s: m.c[s][sl] for s in m.symbols}, m.symbols,
                      m.funding, m.funding_integrity)


def step(m: sim.Market, bot, state, now_i=None):
    """state: start_ms, last_decision_ms, closed_net (sum of closed net PnL), open (positions with entry_ms).
    Returns closed, open positions, new state values and skip counters. Pure: no I/O."""
    cfg, strat = config(bot), build_strategy(bot)
    strat.prepare(m)
    now_i = len(m.times) - 1 if now_i is None else now_i
    open_pos = []
    for p in state['open']:
        q = dict(p)
        q['entry_i'] = m.index(int(p['entry_ms']))
        if q['entry_i'] < 0: raise ValueError('window_does_not_cover_open_position')
        sim.resolve_position(m, cfg, q)
        open_pos.append(q)
    every = [*open_pos]
    realised = cfg.capital + float(state['closed_net'])
    first_ms = max(int(state['last_decision_ms']) + 1, int(state['start_ms']))
    a = max(1, -(-(first_ms - int(m.times[0])) // sim.STEP))
    per_day, skipped, last_ms, ruined = Counter(), Counter(), int(state['last_decision_ms']), False
    for i in strat.decision_indices(m, a, now_i + 1):
        still = []
        for p in open_pos:
            if p['exit_i'] < i: realised += p['net_pnl']
            else: still.append(p)
        open_pos = still
        last_ms = m.time(i)
        if realised <= 0:
            skipped['ruined'] += 1
            ruined = True
            break
        for pos in sim.decide(m, strat, cfg, i, realised, open_pos, per_day, skipped):
            pos['entry_ms'] = m.time(i)
            sim.resolve_position(m, cfg, pos)
            every.append(pos)
    for p in every:
        # exit instant: the open of the candle for trend-flip exits, otherwise the close of the exit candle
        p['exit_ms'] = None if p['reason'] == 'end_of_data' else m.time(p['exit_i']) + (0 if p['reason'] == 'flip' else sim.STEP)
        if p['reason'] == 'end_of_data':
            k = now_i
            while k > 0 and math.isnan(m.c[p['symbol']][k]): k -= 1
            px = float(m.c[p['symbol']][k])
            q = p['notional'] / p['entry']
            p['mark'] = px
            p['unrealised'] = q * ((px - p['entry']) if p['side'] == 'long' else (p['entry'] - px)) \
                - p['notional'] * sim.FEES[cfg.fee_profile]['taker']
    closed = [p for p in every if p['exit_ms'] is not None]
    still_open = [p for p in every if p['exit_ms'] is None]
    return dict(closed=closed, open=still_open, last_decision_ms=last_ms, ruined=ruined, skipped=dict(skipped),
                closed_net=float(state['closed_net']) + math.fsum(p['net_pnl'] for p in closed if not p.get('persisted_closed')))


def equity(capital, closed_net, still_open):
    unreal = math.fsum(p.get('unrealised', 0.0) for p in still_open)
    return dict(equity=capital + closed_net + unreal, realised=capital + closed_net, unrealised=unreal,
                open_positions=len(still_open))
