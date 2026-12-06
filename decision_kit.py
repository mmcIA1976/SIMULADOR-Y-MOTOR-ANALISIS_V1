"""Decision kit (motor v2, phase 1): exact sizing (M4), costs and breakeven (M5) and calculation warnings.

Design: outputs/auditoria_claude_20261201/MOTOR_V2_DISENO.md. Pure functions, no I/O and no imports
from the lab, so the same file can be copied byte-identical into the online simulator.

Cost conventions = simulator branch `e` cost_model (cost-model-v1): a market entry pays taker, a resting
LIMIT entry pays maker; the TP rests as a limit (maker), the SL and any market close pay taker. Fees are
charged on notional at the fill price. Funding: longs pay positive rates, shorts receive them; the
expected amount uses the latest known 8-hour rate times the settlements in the horizon (a proxy, shown
as such). Nothing here predicts direction.
"""
from __future__ import annotations

import math

VERSION = 'decision-kit-v1'
PROFILES = {
    'kraken_eu_perp': dict(maker=0.0002, taker=0.0005, venue='Kraken EEA perpetuals (MiFID)', max_retail_leverage_es=2.0),
    'binance_usdm_perp': dict(maker=0.0002, taker=0.0005, venue='Binance USD-M perpetuals VIP0', max_retail_leverage_es=None),
    'hyperliquid_perp': dict(maker=0.00015, taker=0.00045, venue='Hyperliquid perps base tier', max_retail_leverage_es=None),
}
DEFAULT_PROFILE = 'kraken_eu_perp'
FUNDING_INTERVAL_HOURS = 8.0
LIQUIDATION_LOSS_FRACTION = 0.995          # same approximation as the simulator: SL loss must stay below the margin
WARN = dict(max_risk_fraction=0.02, max_breakeven=0.5, min_rr_net=1.0, max_cost_share=0.25)


def check_plan(side, entry, stop, take):
    """Raise ValueError if the plan is not a valid bracket."""
    if side not in ('long', 'short'): raise ValueError('invalid_side')
    for x in (entry, stop, take):
        if not (isinstance(x, (int, float)) and math.isfinite(x) and x > 0): raise ValueError('invalid_price')
    if side == 'long' and not (stop < entry < take): raise ValueError('long_requires_stop_below_take_above')
    if side == 'short' and not (take < entry < stop): raise ValueError('short_requires_stop_above_take_below')


def per_notional(side, entry, stop, take, horizon_hours, fees, entry_type='market', funding_rate_8h=0.0):
    """Outcomes per 1 USDT of entry notional: net gain at TP, net loss at SL and their parts."""
    check_plan(side, entry, stop, take)
    fee_in = fees['maker'] if entry_type == 'pending' else fees['taker']
    move_tp, move_sl = abs(take - entry) / entry, abs(stop - entry) / entry
    fee_tp = fees['maker'] * take / entry
    fee_sl = fees['taker'] * stop / entry
    settlements = max(0.0, float(horizon_hours)) / FUNDING_INTERVAL_HOURS
    funding = (-1.0 if side == 'long' else 1.0) * funding_rate_8h * settlements      # + received, - paid
    return dict(move_tp=move_tp, move_sl=move_sl, fee_entry=fee_in, fee_tp=fee_tp, fee_sl=fee_sl, funding=funding,
                funding_settlements=settlements,
                win=move_tp - fee_in - fee_tp + funding, loss=move_sl + fee_in + fee_sl - funding)


def breakeven_win_rate(win, loss):
    """Share of TP outcomes needed to break even when every trade ends at TP or SL."""
    if win <= 0: return None                 # the TP does not even cover its costs
    return loss / (win + loss)


def size_for_risk(capital, risk_fraction, unit, max_leverage=None):
    """Notional that loses `risk_fraction` of capital at SL (fees and funding included), capped by leverage."""
    if capital <= 0 or risk_fraction <= 0: raise ValueError('invalid_capital_or_risk')
    wanted = capital * risk_fraction / unit['loss']
    cap = None if max_leverage is None else capital * max_leverage
    notional = wanted if cap is None else min(wanted, cap)
    return dict(notional=notional, leverage=notional / capital, risk_usdt=notional * unit['loss'],
                risk_fraction=notional * unit['loss'] / capital, capped_by_leverage=cap is not None and wanted > cap,
                uncapped_notional=wanted)


def stop_before_liquidation(move_sl, leverage):
    """Same rule as the simulator: the SL loss must be below ~99.5 % of the margin."""
    return move_sl * leverage < LIQUIDATION_LOSS_FRACTION


def sheet(side, entry, stop, take, horizon_hours, capital, *, margin=None, leverage=None, risk_fraction=0.01,
          profile=DEFAULT_PROFILE, entry_type='market', funding_rate_8h=0.0):
    """Decision sheet for one plan.

    `margin`/`leverage` = what the user chose (optional); the sheet also gives the size that risks
    `risk_fraction` of capital under the profile's retail leverage limit.
    """
    fees = PROFILES[profile]
    unit = per_notional(side, entry, stop, take, horizon_hours, fees, entry_type, funding_rate_8h)
    lev_cap = fees['max_retail_leverage_es']
    suggested = size_for_risk(capital, risk_fraction, unit, lev_cap)
    out = dict(version=VERSION, profile=profile, venue=fees['venue'], side=side, entry=entry, stop=stop, take=take,
               horizon_hours=horizon_hours, capital=capital, entry_type=entry_type, funding_rate_8h=funding_rate_8h,
               per_notional=unit,
               rr_gross=unit['move_tp'] / unit['move_sl'],
               rr_net=(unit['win'] / unit['loss']) if unit['loss'] > 0 else None,
               breakeven_win_rate=breakeven_win_rate(unit['win'], unit['loss']),
               cost_share_of_target=(unit['fee_entry'] + unit['fee_tp'] - min(0.0, unit['funding'])) / unit['move_tp'],
               suggested=dict(suggested, risk_target=risk_fraction, max_leverage=lev_cap,
                              stop_before_liquidation=stop_before_liquidation(unit['move_sl'], suggested['leverage'])))
    if margin is not None and leverage is not None:
        notional = float(margin) * float(leverage)
        out['chosen'] = dict(margin=margin, leverage=leverage, notional=notional,
                             win_usdt=notional * unit['win'], loss_usdt=notional * unit['loss'],
                             fees_if_tp=notional * (unit['fee_entry'] + unit['fee_tp']),
                             fees_if_sl=notional * (unit['fee_entry'] + unit['fee_sl']),
                             funding_usdt=notional * unit['funding'],
                             risk_fraction=notional * unit['loss'] / capital,
                             stop_before_liquidation=stop_before_liquidation(unit['move_sl'], float(leverage)))
    out['warnings'] = warnings(out)
    return out


def warnings(s):
    """Calculation-only warnings (no market prediction). Codes are stable; texts are for the user."""
    w = []
    if s['breakeven_win_rate'] is None:
        w.append(('tp_does_not_cover_costs', 'El objetivo no cubre ni las comisiones: aunque acierte, pierdes.'))
    elif s['breakeven_win_rate'] > WARN['max_breakeven']:
        w.append(('needs_majority_hits', f"Necesitas acertar más del {s['breakeven_win_rate'] * 100:.0f} % para no perder."))
    if s['rr_net'] is not None and s['rr_net'] < WARN['min_rr_net']:
        w.append(('reward_below_risk_after_costs', 'Tras costes, ganas menos en el TP de lo que pierdes en el SL.'))
    if s['cost_share_of_target'] > WARN['max_cost_share']:
        w.append(('costs_eat_target', f"Los costes se comen el {s['cost_share_of_target'] * 100:.0f} % del recorrido hasta el TP."))
    c = s.get('chosen')
    if c:
        if c['risk_fraction'] > WARN['max_risk_fraction']:
            w.append(('risk_above_2pct', f"Si salta el SL pierdes el {c['risk_fraction'] * 100:.1f} % del capital (habitual: 1–2 %)."))
        cap = s['suggested']['max_leverage']
        if cap is not None and float(c['leverage']) > cap:
            w.append(('leverage_above_retail_limit', f"Apalancamiento ×{float(c['leverage']):g}: en España el límite para minoristas en cripto es ×{cap:g}."))
        if not c['stop_before_liquidation']:
            w.append(('stop_beyond_liquidation', 'El SL queda más allá del precio de liquidación aproximado.'))
    if s['suggested']['capped_by_leverage']:
        w.append(('size_capped_by_leverage', 'El SL está tan cerca que el tamaño para arriesgar lo previsto supera el apalancamiento permitido.'))
    return [dict(code=k, text=t) for k, t in w]
