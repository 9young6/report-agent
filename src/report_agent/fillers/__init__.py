"""Fillers package: built-in fillers and registration utilities."""
from report_agent.fillers.base import BaseFiller
from report_agent.fillers.registry import FillerRegistry, register_filler

# Import built-in fillers to trigger registration
from . import (  # noqa: F401  # trigger @register_filler side-effects
    rag_filler,
    calc_filler,
    llm_filler,
    db_filler,
    table_filler,
    image_filler,
)

__all__ = ["BaseFiller", "FillerRegistry", "register_filler"]
