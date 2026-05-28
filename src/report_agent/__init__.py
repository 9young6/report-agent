"""Report Agent: Configuration-driven report generation."""

from report_agent.exceptions import ReportGenerationError
from report_agent.fillers.registry import register_filler
from report_agent.generator import ReportGenerator

__all__ = ["ReportGenerator", "ReportGenerationError", "register_filler"]
__version__ = "0.5.0"
