"""
LeadFlow Core Processing Engine
"""

from .extractor import EmailExtractor, ExtractedLead
from .filter import FilteredLead, LeadFilter
from .crawler import AsyncCrawler
from .exporter import LeadExporter
from .presets import (
    INDUSTRY_PRESETS,
    PRESET_CATEGORIES,
    ExpandedQuery,
    IndustryPreset,
    QueryExpansionEngine,
    compose_preset_selection,
)

__all__ = [
    "EmailExtractor",
    "ExtractedLead",
    "FilteredLead",
    "LeadFilter",
    "AsyncCrawler",
    "LeadExporter",
    "INDUSTRY_PRESETS",
    "PRESET_CATEGORIES",
    "ExpandedQuery",
    "IndustryPreset",
    "QueryExpansionEngine",
    "compose_preset_selection",
]
