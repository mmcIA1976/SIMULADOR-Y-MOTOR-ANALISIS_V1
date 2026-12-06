"""Beta decision sheet (motor v2 phase 1) attached to every analysis: sizing, costs, breakeven, warnings.

Pure calculation from `decision_kit.py` (byte-identical copy of the lab's `lab/decision_kit.py`).
It never calls Binance: funding uses the rate the analysis already carries, if any. A failure here
never blocks an analysis; it returns {"available": False, "error": ...} instead.
"""
from __future__ import annotations

import cost_model
import decision_kit as dk

HORIZON_HOURS = {"intraday_short": 4.0, "intraday_wide": 24.0, "short_swing": 168.0, "swing_14d": 336.0}
SHEET_VERSION = "ficha-beta-v2"
SIM_MAX_LEVERAGE = 10.0          # the user simulator allows up to x10 (Hyperliquid-like)


def fee_profile():
    """Same fee profile as the simulator closes (cost_model), if the kit knows it."""
    name = cost_model.active_profile()[0]
    return name if name in dk.PROFILES else dk.DEFAULT_PROFILE


def funding_rate_from(result, depth=0):
    """Latest funding rate (fraction per 8 h) found in the analysis payload, or None."""
    if depth > 6:
        return None
    if isinstance(result, dict):
        number = lambda v: isinstance(v, (int, float)) and not isinstance(v, bool)
        if number(result.get("last_settled_funding_rate")):      # fraction per 8 h (engine market context)
            return float(result["last_settled_funding_rate"])
        if number(result.get("funding_rate_pct")):               # percent per 8 h (legacy engine)
            return float(result["funding_rate_pct"]) / 100.0
        for v in result.values():
            found = funding_rate_from(v, depth + 1)
            if found is not None:
                return found
    elif isinstance(result, list):
        for v in result[:20]:
            found = funding_rate_from(v, depth + 1)
            if found is not None:
                return found
    return None


def _rounded(x):
    if isinstance(x, float):
        return float(f"{x:.6g}")
    if isinstance(x, dict):
        return {k: _rounded(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [_rounded(v) for v in x]
    return x


def liquidation(side, entry, stop, margin, leverage):
    """Approximate liquidation price (same rule as the simulator, which rejects SLs beyond it)."""
    lev = float(leverage)
    move = dk.LIQUIDATION_LOSS_FRACTION / lev
    price = float(entry) * (1 - move if side == "long" else 1 + move)
    beyond = (float(stop) <= price) if side == "long" else (float(stop) >= price)
    return dict(price=price, stop_beyond=beyond, margin_lost=float(margin) * dk.LIQUIDATION_LOSS_FRACTION)


def reference_sizing(reference, entry, capital, hours, funding_rate, risk_fraction=0.01, leverage=2.0):
    """Margin (at x2) that risks `risk_fraction` of capital at the reference plan's SL, and its outcomes."""
    out = []
    for r in reference or []:
        unit = dk.per_notional(r["side"], float(entry), r["stop"], r["take"], hours, dk.PROFILES[fee_profile()],
                               "market", funding_rate)
        notional = float(capital) * risk_fraction / unit["loss"]
        out.append(dict(r, risk_fraction=risk_fraction, leverage=leverage, notional=notional, margin=notional / leverage,
                        win_usdt=notional * unit["win"], loss_usdt=notional * unit["loss"]))
    return out


def build(*, side, entry, stop, take, time_horizon, capital, margin, leverage, entry_type, analysis=None, sigma=None):
    try:
        rate = funding_rate_from(analysis or {})
        s = dk.sheet(side, float(entry), float(stop), float(take), HORIZON_HOURS.get(time_horizon, 24.0), float(capital),
                     margin=float(margin), leverage=float(leverage), risk_fraction=0.01,
                     entry_type="pending" if entry_type == "pending" else "market", funding_rate_8h=rate or 0.0,
                     profile=fee_profile())
        if s["suggested"]["max_leverage"] is None:          # no retail cap at this venue: the simulator's x10 applies
            sized = dk.size_for_risk(float(capital), 0.01, s["per_notional"], SIM_MAX_LEVERAGE)
            s["suggested"] = dict(sized, risk_target=0.01, max_leverage=SIM_MAX_LEVERAGE,
                                  stop_before_liquidation=dk.stop_before_liquidation(s["per_notional"]["move_sl"],
                                                                                      sized["leverage"]))
            s["warnings"] = dk.warnings(s)
        s["liquidation"] = liquidation(side, entry, stop, margin, leverage)
        s["sigma"] = sigma if isinstance(sigma, dict) else {"available": False, "reason": "not_computed"}
        trend = s["sigma"].get("trend_28d") or {}
        if trend.get("reference"):
            trend["reference"] = reference_sizing(trend["reference"], entry, capital,
                                                  HORIZON_HOURS.get(time_horizon, 24.0), rate or 0.0)
        s["funding_source"] = "analysis_latest_rate" if rate is not None else "unavailable_assumed_zero"
        fees = dk.PROFILES[fee_profile()]
        s["fees"] = dict(maker=fees["maker"], taker=fees["taker"], venue=fees["venue"])
        s["sheet_version"] = SHEET_VERSION
        s["available"] = True
        return _rounded(s)
    except Exception as exc:          # the sheet is informative: never break the analysis
        return {"available": False, "sheet_version": SHEET_VERSION, "error": type(exc).__name__}
