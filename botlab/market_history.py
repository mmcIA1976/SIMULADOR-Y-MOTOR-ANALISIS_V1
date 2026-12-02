"""Minimal stand-in for the lab's local-archive module. Online, candles come from Binance REST."""
from pathlib import Path

SYMBOLS = ('BTCUSDT', 'ETHUSDT', 'SOLUSDT', 'BNBUSDT', 'XRPUSDT', 'INJUSDT')
INTERVAL_MS = 300_000
LAB_ROOT = Path(__file__).resolve().parent
DEFAULT_DIRS = ()


def archives(symbol, dirs=DEFAULT_DIRS):
    return []


def load(symbol, dirs=DEFAULT_DIRS):
    raise RuntimeError('local archives are not available online; use botlab.binance')
