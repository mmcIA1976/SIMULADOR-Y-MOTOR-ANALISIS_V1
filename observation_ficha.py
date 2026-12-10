"""Observation controls built on the decision sheet (ficha v2).

Every control stores verifiable facts at the moment it is taken: price, the
net result of closing now (fees and funding included), the net result if the
plan's TP or SL executes, the sigma of the time left and the driftless
probability that the target is touched before the stop. No old-engine
prediction, rule signal or learned weight is used. The closing reading is
arithmetic on those facts, never a validated exit rule.
"""
from __future__ import annotations

import math
from datetime import datetime, timezone
from typing import Callable

import cost_model
import ficha_sigma
from decision_sheet import HORIZON_HOURS

FICHA_OBSERVATION_VERSION = "observation-ficha-v2.0"
FICHA_CONTRACT_QUALITY = "ficha_v2"
EQUIVALENT_BAND = 0.03  # +-3 points between driftless odds and break-even odds


def _ms(value) -> int | None:
    if value in (None, ""):
        return None
    if isinstance(value, datetime):
        moment = value
    else:
        moment = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=timezone.utc)
    return int(moment.timestamp() * 1000)


def driftless_tp_first(side: str, price: float, stop: float, take: float) -> float | None:
    """P(touch TP before SL) for a driftless random walk in log price."""
    try:
        d_sl = abs(math.log(float(stop) / float(price)))
        d_tp = abs(math.log(float(take) / float(price)))
    except (ValueError, ZeroDivisionError):
        return None
    if d_sl + d_tp <= 0:
        return None
    return d_sl / (d_sl + d_tp)


def break_even_odds(net_now: float, net_tp: float, net_sl: float) -> float | None:
    """Share of TP-first outcomes that makes holding worth the same as closing now."""
    span = float(net_tp) - float(net_sl)
    if span <= 0:
        return None
    return min(max((float(net_now) - float(net_sl)) / span, 0.0), 1.0)


def checkpoint_metrics(
    operation: dict,
    market_price: float,
    *,
    now_ms: int,
    remaining_seconds: int,
    funding_loader: Callable | None = None,
    get_klines: Callable | None = None,
) -> dict:
    """Facts of one control. Raises nothing for missing sigma: it is reported as unavailable."""
    side = str(operation["side"]).lower()
    price = float(market_price)
    stop = float(operation["stop_loss"])
    take = float(operation["take_profit"])
    start_ms = _ms(operation.get("triggered_at") or operation.get("started_at"))
    now_costs = cost_model.realized_costs(
        operation, price, "manual_close", start_ms=start_ms, end_ms=int(now_ms),
        funding_loader=funding_loader,
    )
    funding = float(now_costs["funding_pnl"])
    tp_costs = cost_model.realized_costs(operation, take, "take_profit")
    sl_costs = cost_model.realized_costs(operation, stop, "stop_loss")
    net_now = float(now_costs["net_pnl"])
    net_tp = float(tp_costs["net_pnl"]) + funding
    net_sl = float(sl_costs["net_pnl"]) + funding
    hours = HORIZON_HOURS.get(str(operation.get("time_horizon") or ""))
    sigma: dict = {"available": False, "reason": "unknown_horizon"}
    if hours:
        try:
            closes = ficha_sigma.closes_5m(str(operation["symbol"]).upper(), int(now_ms), get_klines)
            sigma_full = ficha_sigma.sigma_h(closes, int(now_ms), hours)
        except Exception as exc:  # market data outage: the control keeps its other facts
            sigma_full, sigma = None, {"available": False, "reason": f"sigma_error:{type(exc).__name__}"}
        else:
            if sigma_full is None:
                sigma = {"available": False, "reason": "insufficient_5m_history"}
        if sigma_full is not None:
            remaining_hours = max(int(remaining_seconds), 0) / 3600.0
            if remaining_hours <= 0:
                sigma = {"available": False, "reason": "horizon_finished", "sigma_horizon": sigma_full}
            else:
                sigma_left = sigma_full * math.sqrt(remaining_hours / hours)
                distances = ficha_sigma.distances(side, price, stop, take, sigma_left)
                sigma = {
                    "available": True,
                    "sigma_horizon": sigma_full,
                    "sigma_remaining": sigma_left,
                    "sl_sigma": distances["sl"],
                    "tp_sigma": distances["tp"],
                    "method": "std 5m 30 d x sqrt(horas restantes x 12)",
                }
    return {
        "version": FICHA_OBSERVATION_VERSION,
        "market_price": price,
        "net_now": round(net_now, 4),
        "gross_now": now_costs["gross_pnl"],
        "fees_now": round(float(now_costs["fee_entry"]) + float(now_costs["fee_exit"]), 4),
        "funding_now": round(funding, 4),
        "funding_status": now_costs["funding_status"],
        "net_tp": round(net_tp, 4),
        "net_sl": round(net_sl, 4),
        "tp_first_driftless": driftless_tp_first(side, price, stop, take),
        "break_even_odds": break_even_odds(net_now, net_tp, net_sl),
        "remaining_seconds": max(int(remaining_seconds), 0),
        "sigma": sigma,
        "cost_profile": now_costs["profile"],
    }


def _usdt(value: float) -> str:
    text = f"{abs(float(value)):,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"{'+' if value >= 0 else '−'}{text} USDT"


def _dec(value: float) -> str:
    return f"{float(value):.1f}".replace(".", ",")


def _pct(value: float) -> str:
    return f"{float(value) * 100:.0f} %"


def _duration(seconds: int) -> str:
    seconds = max(int(seconds), 0)
    days, rest = divmod(seconds, 86400)
    hours, rest = divmod(rest, 3600)
    minutes = rest // 60
    if days:
        return f"{days} d {hours} h"
    if hours:
        return f"{hours} h {minutes} min"
    return f"{max(minutes, 1)} min"


def closure_reading(checkpoints: list[dict]) -> dict:
    """Plain reading of the latest ficha control. Informative only."""
    latest = next((item for item in reversed(checkpoints) if item.get("ficha")), None)
    if latest is None:
        return {
            "policy_version": FICHA_OBSERVATION_VERSION,
            "level": "waiting",
            "label": "Esperando el primer control",
            "headline": "El worker tomará el primer control cuando toque.",
            "reasons": [],
            "production_effect": "none",
        }
    f = latest["ficha"]
    net_now, net_tp, net_sl = float(f["net_now"]), float(f["net_tp"]), float(f["net_sl"])
    reasons: list[str] = []
    p, need = f.get("tp_first_driftless"), f.get("break_even_odds")
    level = "facts"
    if p is not None and need is not None:
        diff = float(p) - float(need)
        reasons.append(
            f"Para que mantener compense, el objetivo tiene que salir antes que el stop al menos el "
            f"{_pct(need)} de las veces; sin tendencia sale el {_pct(p)}."
        )
        if diff > EQUIVALENT_BAND:
            level, label = "hold_math", "Mantener: ligera ventaja matemática"
        elif diff < -EQUIVALENT_BAND:
            level, label = "close_math", "Cerrar: ligera ventaja matemática"
        else:
            level, label = "equivalent", "Mantener o cerrar: equivalentes"
    else:
        label = "Situación de la operación"
    sigma = f.get("sigma") or {}
    remaining = int(f.get("remaining_seconds") or 0)
    if sigma.get("available"):
        sl_s, tp_s = float(sigma["sl_sigma"]), float(sigma["tp_sigma"])
        reasons.append(
            f"Con el tiempo que queda ({_duration(remaining)}) el stop está a {_dec(sl_s)} σ y el objetivo a "
            f"{_dec(tp_s)} σ; 1 σ es el vaivén normal de ese tiempo."
        )
        if min(sl_s, tp_s) >= 2.0:
            reasons.append("Los dos están lejos para el tiempo que queda: lo más probable es que no toque ninguno antes del final del plazo.")
    elif sigma.get("reason") == "horizon_finished":
        reasons.append("El plazo del plan ya ha terminado.")
    reasons.append("Es aritmética sin tendencia, no una predicción del mercado: ninguna regla de cierre está validada todavía.")
    return {
        "policy_version": FICHA_OBSERVATION_VERSION,
        "level": level,
        "label": label,
        "headline": (
            f"Si cierras ahora: {_usdt(net_now)} netos. Si mantienes: {_usdt(net_tp)} en el objetivo "
            f"o {_usdt(net_sl)} en el stop."
        ),
        "reasons": reasons,
        "checkpoint_code": latest.get("checkpoint_code"),
        "production_effect": "none",
    }
