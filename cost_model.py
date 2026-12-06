"""Realistic trading costs for simulated closes: fees, funding and SL slippage.

Default profile = Hyperliquid perps, base tier (user decision 06/12/2026: the
user simulator trades as on Hyperliquid, leverage up to x10): maker 0.015 %,
taker 0.045 % on notional; Hyperliquid settles funding hourly. Funding is approximated with Binance USD-M
historical funding of the same symbol (the market the simulator already uses).
Profiles are configurable with SIM_COST_PROFILE; fees are always explicit.
"""
from __future__ import annotations

import os
from typing import Callable

COST_MODEL_VERSION = "cost-model-v1-fees-funding-sl-slippage"
PROFILES = {
    "kraken_eu_perp": dict(maker=0.0002, taker=0.0005, venue="Kraken EEA perpetuals (MiFID)", max_retail_leverage_es=2),
    "binance_usdm_perp": dict(maker=0.0002, taker=0.0005, venue="Binance USD-M perpetuals VIP0", max_retail_leverage_es=None),
    "hyperliquid_perp": dict(maker=0.00015, taker=0.00045, venue="Hyperliquid perps base tier", max_retail_leverage_es=None),
    "coinbase_spot_eu": dict(maker=0.0025, taker=0.0050, venue="Coinbase Advanced spot EU", max_retail_leverage_es=1),
}
DEFAULT_PROFILE = "hyperliquid_perp"
FundingLoader = Callable[[str, int, int], list]


def active_profile() -> tuple[str, dict]:
    name = (os.environ.get("SIM_COST_PROFILE") or DEFAULT_PROFILE).strip()
    if name not in PROFILES:
        raise ValueError(f"unknown_cost_profile:{name}")
    return name, PROFILES[name]


def entry_role(operation: dict) -> str:
    """Market entries take liquidity; a resting LIMIT entry that fills adds it."""
    entry_type = str(operation.get("entry_type") or "market").lower()
    return "maker" if entry_type == "pending" else "taker"


def exit_role(close_reason: str | None) -> str:
    """TP rests as a limit order (maker); SL, manual and expiry closes are market (taker)."""
    return "maker" if close_reason == "take_profit" else "taker"


def gross_pnl(operation: dict, close_price: float) -> float:
    entry = float(operation["entry"])
    notional = float(operation["margin"]) * float(operation["leverage"])
    variation = (float(close_price) - entry) / entry
    if operation["side"] == "short":
        variation = -variation
    return notional * variation


def funding_pnl(operation: dict, start_ms: int, end_ms: int, loader: FundingLoader | None) -> tuple[float, str, int]:
    """Sum of funding payments while open. Longs pay positive rates, shorts receive them."""
    if loader is None or end_ms <= start_ms:
        return 0.0, "not_applicable" if end_ms <= start_ms else "no_loader", 0
    try:
        events = loader(str(operation["symbol"]).upper(), int(start_ms), int(end_ms)) or []
    except Exception:
        return 0.0, "unavailable", 0
    entry = float(operation["entry"])
    units = float(operation["margin"]) * float(operation["leverage"]) / entry
    sign = -1.0 if operation["side"] == "long" else 1.0
    total, count = 0.0, 0
    for event in events:
        try:
            when = int(event["fundingTime"])
            rate = float(event["fundingRate"])
            mark = float(event.get("markPrice") or 0) or entry
        except (KeyError, TypeError, ValueError):
            continue
        if start_ms < when <= end_ms:
            total += sign * units * mark * rate
            count += 1
    return total, "binance_usdm_funding_proxy", count


def realized_costs(operation: dict, close_price: float, close_reason: str | None, *, start_ms: int | None = None,
                   end_ms: int | None = None, funding_loader: FundingLoader | None = None) -> dict:
    name, profile = active_profile()
    entry = float(operation["entry"])
    entry_notional = float(operation["margin"]) * float(operation["leverage"])
    exit_notional = entry_notional * float(close_price) / entry
    in_role, out_role = entry_role(operation), exit_role(close_reason)
    fee_entry = entry_notional * profile[in_role]
    fee_exit = exit_notional * profile[out_role]
    gross = gross_pnl(operation, close_price)
    funding, funding_status, funding_events = (
        funding_pnl(operation, start_ms, end_ms, funding_loader) if start_ms is not None and end_ms is not None
        else (0.0, "no_window", 0))
    net = gross - fee_entry - fee_exit + funding
    return dict(cost_model_version=COST_MODEL_VERSION, profile=name, venue=profile["venue"],
                entry_role=in_role, exit_role=out_role, maker_rate=profile["maker"], taker_rate=profile["taker"],
                gross_pnl=round(gross, 4), fee_entry=round(fee_entry, 4), fee_exit=round(fee_exit, 4),
                funding_pnl=round(funding, 4), funding_status=funding_status, funding_events=funding_events,
                net_pnl=round(net, 4))


def stop_fill_price(operation: dict, observed_price: float | None) -> float:
    """A stop executes at market: if the observed price already went through the level, fill there."""
    level = float(operation["stop_loss"])
    if observed_price is None:
        return level
    observed = float(observed_price)
    worse = observed < level if operation["side"] == "long" else observed > level
    return observed if worse else level


def minimum_notional_for_net_target(target: float, reward_fraction: float, *, entry_role_name: str = "taker") -> float | None:
    """Notional so that a TP hit nets at least `target` after entry fee and a maker TP exit."""
    _, profile = active_profile()
    net_per_notional = reward_fraction - profile[entry_role_name] - profile["maker"] * (1 + reward_fraction)
    if net_per_notional <= 0:
        return None
    return target / net_per_notional
