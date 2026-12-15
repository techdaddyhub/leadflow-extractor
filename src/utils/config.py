"""
LeadFlow Intelligence Suite - Configuration & Settings
Defines application constants, session configurations, and persistence helpers.
"""

from __future__ import annotations
import json
import logging
import os
import sys
import tempfile
from dataclasses import dataclass, field, fields, asdict
from enum import Enum
from pathlib import Path
from typing import List, Dict, Any, Optional

logger = logging.getLogger(__name__)


def get_app_base_dir() -> Path:
    """Returns the runtime base directory for bundled assets (dev, --onefile, or --onedir)."""
    if getattr(sys, "frozen", False):
        meipass = getattr(sys, "_MEIPASS", None)
        if meipass:
            return Path(meipass)
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent.parent.parent


def get_resource_path(*parts: str) -> Path:
    """Resolves a bundled resource path safely in both source and frozen Windows builds."""
    candidate = get_app_base_dir().joinpath(*parts)
    if candidate.exists():
        return candidate
    if getattr(sys, "frozen", False):
        exe_relative = Path(sys.executable).resolve().parent.joinpath(*parts)
        if exe_relative.exists():
            return exe_relative
    return candidate


class CrawlMode(str, Enum):
    DOMAIN_CRAWL = "Domain Deep Crawl"
    KEYWORD_SEARCH = "Keyword & Query Search"
    BULK_LIST = "Bulk Domain List"


class SearchMode(str, Enum):
    SIMPLE = "Simple Keyword"
    DEEP_BOOLEAN = "Deep Boolean Dork Expansion"


class EmailTypeFilter(str, Enum):
    ALL = "All Emails (Corporate + Webmail)"
    CORPORATE_ONLY = "Corporate Domains Only"


class EmailQualityTier(str, Enum):
    TIER_1 = "Tier 1 (High Value)"
    TIER_2 = "Tier 2 (General Business)"
    TIER_3 = "Tier 3 (Webmail)"


ROLE_PATTERNS: Dict[str, List[str]] = {
    "Founders / C-Level": [
        "ceo", "founder", "cofounder", "co-founder", "owner", "president",
        "partner", "director", "managing", "principal", "cto", "cfo", "coo", "cmo", "vp", "head"
    ],
    "Sales / BizDev": [
        "sales", "business", "bizdev", "bd", "deals", "partnerships", "growth",
        "leads", "commercial", "enterprise", "account", "inquiries", "newbusiness", "quotes", "trade", "wholesale"
    ],
    "Procurement / Buying": [
        "procurement", "buying", "buyer", "purchasing", "vendors", "suppliers",
        "merchandising", "sourcing", "supply", "import", "export", "logistics", "freight", "dispatch"
    ],
    "Investment / IR": [
        "invest", "investor", "ir", "pitch", "dealflow", "fund", "capital",
        "portfolio", "otc", "listing", "grants", "ecosystem", "institutional", "corporate"
    ],
    "Press / Media": [
        "press", "media", "pr", "news", "journalists", "comms", "editorial", "marketing", "collab"
    ],
    "Hospitality / Events": [
        "sommelier", "cellar", "hospitality", "events", "tasting", "wine", "leasing", "bookings"
    ],
    "Support / Operations": [
        "support", "help", "service", "billing", "desk", "customerservice",
        "client", "care", "ops", "operations", "production", "admin"
    ],
    "General / Info": [
        "info", "contact", "hello", "team", "office", "mail", "general", "enquiries", "reception"
    ],
}

DEFAULT_COLUMNS = [
    "Email",
    "Quality Tier",
    "Extracted Name",
    "Domain",
    "Role",
    "Country/TLD",
    "MX Status",
    "Confidence Score",
    "Source URL",
    "HTTP Status",
    "Timestamp",
]

COMMON_COUNTRY_TLDS = {
    "All Countries / TLDs": "",
    "Global Commercial (.com)": "com",
    "United Kingdom (.co.uk)": "co.uk",
    "United Kingdom (.uk)": "uk",
    "Nigeria (.ng)": "ng",
    "France (.fr)": "fr",
    "Italy (.it)": "it",
    "Germany (.de)": "de",
    "United States (.us)": "us",
    "Canada (.ca)": "ca",
    "Australia (.au)": "au",
    "Spain (.es)": "es",
    "Netherlands (.nl)": "nl",
    "Switzerland (.ch)": "ch",
    "South Africa (.za)": "za",
    "India (.in)": "in",
    "Brazil (.br)": "br",
    "Tech / Startups (.io)": "io",
}


@dataclass
class CrawlConfig:
    """Session configuration for scraping engine."""
    mode: CrawlMode = CrawlMode.DOMAIN_CRAWL
    target_urls: List[str] = field(default_factory=list)
    search_query: str = ""
    country_tld: str = ""
    target_city: str = ""
    industry_niche: str = ""
    role_query: str = ""
    selected_presets: List[str] = field(default_factory=list)
    search_mode: SearchMode = SearchMode.DEEP_BOOLEAN
    email_type_filter: EmailTypeFilter = EmailTypeFilter.ALL

    max_depth: int = 2
    batch_target: int = 500
    hard_stop_ceiling: int = 5000

    request_delay_ms: int = 400
    jitter_ms: int = 200
    concurrency_limit: int = 8
    timeout_seconds: int = 15

    respect_robots_txt: bool = False
    follow_internal_only: bool = True
    enable_obfuscation_decoding: bool = True
    enable_mx_validation: bool = False
    enable_deduplication: bool = True
    enable_garbage_filtering: bool = True

    selected_roles: List[str] = field(default_factory=lambda: list(ROLE_PATTERNS.keys()))
    user_agent_mode: str = "Rotating (Modern Browsers)"


class AppConfig:
    """Manages application state, directories, and persistence."""
    APP_NAME = "LeadFlow Email Extractor & Intelligence Suite"
    APP_VERSION = "1.1.0"
    ORGANIZATION = "LeadFlow Intelligence"

    @classmethod
    def get_data_dir(cls) -> Path:
        """Returns a writable local app data directory for LeadFlow with safe fallbacks."""
        candidates: List[Path] = []
        local_app_data = os.environ.get("LOCALAPPDATA")
        if local_app_data:
            candidates.append(Path(local_app_data) / "LeadFlow")
        try:
            candidates.append(Path.home() / "LeadFlow")
        except Exception:
            pass
        candidates.append(Path(tempfile.gettempdir()) / "LeadFlow")

        for path in candidates:
            try:
                path.mkdir(parents=True, exist_ok=True)
                probe = path / ".write_test"
                probe.touch(exist_ok=True)
                probe.unlink(missing_ok=True)
                return path
            except OSError:
                continue

        return Path(tempfile.gettempdir())

    @classmethod
    def get_log_dir(cls) -> Path:
        """Returns a writable log directory."""
        log_dir = cls.get_data_dir() / "logs"
        try:
            log_dir.mkdir(parents=True, exist_ok=True)
            return log_dir
        except OSError:
            return Path(tempfile.gettempdir())

    @classmethod
    def get_log_file(cls) -> Path:
        return cls.get_log_dir() / "leadflow.log"

    @classmethod
    def get_settings_file(cls) -> Path:
        return cls.get_data_dir() / "settings.json"

    @classmethod
    def load_config(cls) -> CrawlConfig:
        filepath = cls.get_settings_file()
        if filepath.exists():
            try:
                with open(filepath, "r", encoding="utf-8") as f:
                    data = json.load(f)
                if not isinstance(data, dict):
                    return CrawlConfig()
                valid_keys = {f.name for f in fields(CrawlConfig)}
                filtered = {k: v for k, v in data.items() if k in valid_keys}
                if "mode" in filtered:
                    filtered["mode"] = CrawlMode(filtered["mode"])
                if "search_mode" in filtered:
                    filtered["search_mode"] = SearchMode(filtered["search_mode"])
                if "email_type_filter" in filtered:
                    filtered["email_type_filter"] = EmailTypeFilter(filtered["email_type_filter"])
                return CrawlConfig(**filtered)
            except Exception as e:
                logger.warning("Failed to load config from %s: %s", filepath, e)
        return CrawlConfig()

    @classmethod
    def save_config(cls, config: CrawlConfig) -> None:
        filepath = cls.get_settings_file()
        try:
            filepath.parent.mkdir(parents=True, exist_ok=True)
            with open(filepath, "w", encoding="utf-8") as f:
                raw = asdict(config)
                raw["mode"] = config.mode.value
                raw["search_mode"] = config.search_mode.value
                raw["email_type_filter"] = config.email_type_filter.value
                json.dump(raw, f, indent=2)
        except Exception as e:
            logger.warning("Failed to save config to %s: %s", filepath, e)

