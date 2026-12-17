"""Breeze Studio: keep only the shared v3 vocabulary loader for Vietnamese."""
from pathlib import Path
from functools import lru_cache
from .tokenizer import SymbolTable

@lru_cache(maxsize=1)
def v3_table():
    return SymbolTable(Path(__file__).with_name("symbols_v3.json"))
