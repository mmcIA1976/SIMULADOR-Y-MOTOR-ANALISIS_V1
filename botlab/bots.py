"""Initial roster of the online bot laboratory (paper money).

Strategy definitions mirror trading_lab/lab/strategy_family.py (C1_FROZEN, C1B) and
mejoras_c1 (M1, M4). The online lab is for observation; decisions are taken in the
trading lab with registered tests.
"""
from __future__ import annotations

from .market_history import SYMBOLS

# trading_lab strategy_family.C1_FROZEN (trend 28 d, TP 3σ / SL 1.5σ of 14 d, max 14 d, daily 00:00 UTC)
C1 = dict(name='trend', lookback_hours=672, tp_sigma=3.0, sl_sigma=1.5, horizon_hours=336, max_hold_hours=336,
          sigma_days=30, cadence_minutes=1440, cadence_offset_minutes=0)
C1E = dict(C1, stagger_cycle_days=14)                       # strategy_family.C1B
C1F = dict(C1E, flip_lookback_days=28)                      # C1e + M4 (exit when the 28 d trend flips)
C1E_M1 = dict(C1E, min_strength=0.5)                        # C1e + M1 (skip weak trends)

COMMON_SIM = dict(capital=1000.0, max_leverage=2.0, max_positions=8, one_per_symbol=True, sizing='risk_fraction',
                  risk_fraction=0.01, fee_profile='kraken_eu_perp', include_funding=True)

BOTS = [
    dict(id='c1', name='Tendencia C1', description='Tendencia de 28 días, 6 pares a la vez, mantener 14 días. Candidata sellada.',
         strategy=C1, sim=COMMON_SIM, symbols=list(SYMBOLS), risk_label='1 %', validation='Candidata en prueba sellada'),
    dict(id='c1e', name='Tendencia C1e', description='C1 con entradas escalonadas: cada par en su propio día.',
         strategy=C1E, sim=COMMON_SIM, symbols=list(SYMBOLS), risk_label='1 %', validation='Candidata en prueba sellada'),
    dict(id='c1f', name='Tendencia C1f', description='C1e que además cierra antes si la tendencia de 28 días se da la vuelta.',
         strategy=C1F, sim=COMMON_SIM, symbols=list(SYMBOLS), risk_label='1 %', validation='Candidata sellada desde 01/2027'),
    dict(id='c1e-prudente', name='C1e prudente', description='C1e arriesgando un 0,5 % por operación.',
         strategy=C1E, sim=dict(COMMON_SIM, risk_fraction=0.005), symbols=list(SYMBOLS), risk_label='0,5 %',
         validation='Variante de riesgo (observación)'),
    dict(id='c1e-agresivo', name='C1e agresivo', description='C1e arriesgando un 2 % por operación.',
         strategy=C1E, sim=dict(COMMON_SIM, risk_fraction=0.02), symbols=list(SYMBOLS), risk_label='2 %',
         validation='Variante de riesgo (observación)'),
    dict(id='c1e-filtro', name='C1e con filtro', description='C1e que no entra si la tendencia es débil frente a la volatilidad.',
         strategy=C1E_M1, sim=COMMON_SIM, symbols=list(SYMBOLS), risk_label='1 %',
         validation='No pasó la validación (observación)'),
]
BY_ID = {b['id']: b for b in BOTS}
