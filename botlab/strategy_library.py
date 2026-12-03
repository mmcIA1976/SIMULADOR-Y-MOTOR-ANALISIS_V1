"""Registered strategies for the Phase B simulator. Each one only reads closes before i.

Geometry is shared: TP/SL in multiples of sigma, where sigma is the std of 5m log
returns over `sigma_days` (strictly before the decision) scaled to `horizon_hours`.
"""
from __future__ import annotations

import math

import numpy as np

from .strategy_sim import STEP

DEFAULT_GEOMETRY = dict(tp_sigma=1.0, sl_sigma=1.0, horizon_hours=24, sigma_days=30, max_hold_hours=None,
                        cadence_minutes=60, cadence_offset_minutes=0)


class Base:
    name = 'base'

    def __init__(self, symbols, **params):
        g = {**DEFAULT_GEOMETRY, **{k: v for k, v in params.items() if k in DEFAULT_GEOMETRY}}
        self.params = {**params, **g}
        self.symbols = tuple(symbols)
        self.g = g
        self._sigma = {}

    # -- shared machinery
    def prepare(self, m):
        w = int(self.g['sigma_days'] * 288)
        scale = math.sqrt(self.g['horizon_hours'] * 12)
        for s in self.symbols:
            c = m.c[s]
            r = np.diff(np.log(c), prepend=np.nan)
            ok = np.isfinite(r)
            r0 = np.where(ok, r, 0.0)
            cs, cs2, cn = (np.concatenate([[0.0], np.cumsum(x)]) for x in (r0, r0 * r0, ok.astype(float)))
            n = cn[w:] - cn[:-w]
            mean = (cs[w:] - cs[:-w]) / np.maximum(n, 1)
            var = (cs2[w:] - cs2[:-w]) / np.maximum(n, 1) - mean * mean
            sig = np.full(len(c) + 1, np.nan)
            # sig[i] uses returns of candles i-w .. i-1 (all strictly before decision candle i)
            sig[w:] = np.where(n >= 0.9 * w, np.sqrt(np.maximum(var, 0)) * scale, np.nan)
            self._sigma[s] = sig
        self._prepare(m)

    def _prepare(self, m): pass

    def sigma(self, s, i): return self._sigma[s][i]

    def decision_indices(self, m, start_i, end_i):
        every = int(self.g['cadence_minutes']) * 60_000 // STEP
        offset = int(self.g['cadence_offset_minutes']) * 60_000 // STEP
        first = start_i + (offset - (int(m.times[0]) // STEP + start_i)) % every
        return range(first, end_i, every)

    def proposal(self, s, i, side, score, tag=None):
        sig = self.sigma(s, i)
        if not np.isfinite(sig) or sig <= 0: return None
        hold = self.g['max_hold_hours']
        policy = {k: self.params[k] for k in ('trail_sigma', 'breakeven_sigma', 'breakeven_buffer', 'flip_lookback_days')
                  if self.params.get(k) is not None}
        sl = float(self.params['sl_fraction']) if self.params.get('sl_fraction') is not None else self.g['sl_sigma'] * sig
        if self.params.get('sl_cap_fraction') is not None: sl = min(sl, float(self.params['sl_cap_fraction']))
        return dict(symbol=s, side=side, tp=self.g['tp_sigma'] * sig, sl=sl, score=score, sigma=float(sig),
                    max_hold_minutes=None if hold is None else int(hold * 60), tag=tag, exit_policy=policy or None)

    def propose(self, m, i):
        out = []
        for s in self.symbols:
            side, score = self.side(m, s, i)
            if side is None: continue
            p = self.proposal(s, i, side, score)
            if p: out.append(p)
        return out


class FixedSide(Base):
    name = 'fixed_side'

    def side(self, m, s, i): return self.params.get('side', 'short'), 0.0


class RandomDirection(Base):
    name = 'random'

    def side(self, m, s, i):
        rng = np.random.default_rng([int(self.params.get('seed', 0)), i, self.symbols.index(s)])
        u = rng.random(2)
        return ('long' if u[0] < 0.5 else 'short'), float(u[1])


class Trend(Base):
    """Side = sign of the past `lookback_hours` return of the symbol (or of BTC)."""
    name = 'trend'

    def on_calendar(self, m, s, i):
        cycle = self.params.get('stagger_cycle_days')
        if not cycle: return True
        k = self.symbols.index(s)
        offset = int(round(k * cycle / len(self.symbols)))
        return (m.time(i) // 86_400_000 - offset) % int(cycle) == 0

    def past_return(self, m, s, i, bars):
        c = m.c[s]
        if i - 1 - bars < 0: return None
        a, b = c[i - 1 - bars], c[i - 1]
        if not (np.isfinite(a) and np.isfinite(b)): return None
        return b / a - 1

    def side(self, m, s, i):
        if not self.on_calendar(m, s, i): return None, 0.0
        ref = 'BTCUSDT' if self.params.get('reference') == 'btc' else s
        ens = self.params.get('ensemble_days')
        if ens:                                                # consensus of several lookbacks, size by agreement
            rets = [self.past_return(m, ref, i, int(d) * 288) for d in ens]
            if any(x is None for x in rets): return None, 0.0
            tot = sum(1 if x > 0 else -1 if x < 0 else 0 for x in rets)
            if tot == 0: return None, 0.0
            return ('long' if tot > 0 else 'short'), abs(tot) / len(ens)
        lb = int(self.params.get('lookback_hours', 24) * 12)
        r = self.past_return(m, ref, i, lb)
        if r is None: return None, 0.0
        if abs(r) < float(self.params.get('min_abs_return', 0.0)) or r == 0: return None, 0.0
        k = self.params.get('min_strength')
        if k is not None:                                      # M1: |r28| >= k * sigma(28 d), sigma(28 d) = sigma(14 d) * sqrt(2)
            sig = self.sigma(s, i)
            if not np.isfinite(sig) or abs(r) < float(k) * sig * math.sqrt(2): return None, 0.0
        windows = self.params.get('windows_days')
        if windows:                                            # M2: several lookbacks
            rets = [self.past_return(m, ref, i, int(d) * 288) for d in windows]
            if any(x is None for x in rets): return None, 0.0
            signs = [1 if x > 0 else -1 if x < 0 else 0 for x in rets]
            if self.params.get('window_rule') == 'unanimous':
                if len(set(signs)) != 1 or signs[0] == 0: return None, 0.0
                return ('long' if signs[0] > 0 else 'short'), abs(r)
            tot = sum(signs)
            if tot == 0: return None, 0.0
            return ('long' if tot > 0 else 'short'), abs(r)
        return ('long' if r > 0 else 'short'), abs(r)


def _ensemble_weight(strategy, proposals):
    # consensus strategies size each position by the share of agreeing lookbacks (stored as score)
    if strategy.params.get('ensemble_days'):
        for p in proposals: p['weight'] = p['score']
    return proposals


Trend.propose = lambda self, m, i: _ensemble_weight(self, Base.propose(self, m, i))


class CrossMomentum(Base):
    """Rank symbols by past `lookback_hours` return: LONG the best N, SHORT the worst N."""
    name = 'cross_momentum'

    def propose(self, m, i):
        lb = int(self.params.get('lookback_hours', 168) * 12)
        n = int(self.params.get('n_per_side', 1))
        if i - 1 - lb < 0: return []
        rets = []
        for s in self.symbols:
            a, b = m.c[s][i - 1 - lb], m.c[s][i - 1]
            if np.isfinite(a) and np.isfinite(b): rets.append((b / a - 1, s))
        if len(rets) < 2 * n: return []
        rets.sort()
        out = []
        for r, s in rets[-n:]:
            p = self.proposal(s, i, 'long', abs(r))
            if p: out.append(p)
        for r, s in rets[:n]:
            p = self.proposal(s, i, 'short', abs(r))
            if p: out.append(p)
        return out


class FundingCarry(Base):
    """Side against the mean funding rate of the past `days` (settlements before the decision)."""
    name = 'funding_carry'

    def side(self, m, s, i):
        if s not in m.funding: return None, 0.0
        t, r = m.funding[s]
        now = m.time(i)
        days = float(self.params.get('days', 7))
        a = np.searchsorted(t, now - int(days * 86_400_000), side='left')
        b = np.searchsorted(t, now, side='left')               # strictly before the decision instant
        if b - a < max(1, int(days * 3 * 0.8)): return None, 0.0
        mean = float(r[a:b].mean())
        if mean == 0 or abs(mean) < float(self.params.get('threshold', 0.0)): return None, 0.0
        return ('short' if mean > 0 else 'long'), abs(mean)


class RandomSide:
    """Null model: same proposals, timing, geometry and priority as `base`; side drawn at random."""

    def __init__(self, base, seed):
        self.base, self.seed = base, int(seed)

    def prepare(self, m): self.base.prepare(m)

    def decision_indices(self, m, a, b): return self.base.decision_indices(m, a, b)

    def propose(self, m, i):
        props = self.base.propose(m, i)
        if not props: return props
        rng = np.random.default_rng([self.seed, i])
        flips = rng.random(len(props)) < 0.5
        return [{**p, 'side': ('long' if f else 'short')} for p, f in zip(props, flips)]


REGISTRY = {cls.name: cls for cls in (FixedSide, RandomDirection, Trend, CrossMomentum, FundingCarry)}


def build(spec, symbols):
    spec = dict(spec)
    cls = REGISTRY[spec.pop('name')]
    return cls(symbols, **spec)
