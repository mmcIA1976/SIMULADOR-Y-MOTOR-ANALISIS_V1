"""Minimal stand-in for the lab's funding archive module. Online, funding comes from Binance REST."""
from pathlib import Path

DIR = Path(__file__).resolve().parent


def load(symbol):
    raise RuntimeError('local funding archives are not available online; use botlab.binance')
