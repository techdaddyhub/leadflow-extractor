"""
LeadFlow Intelligence Suite - Smart Filtering, Quality Tiering & Async MX Pipeline
Handles deduplication, disposable/honeypot filtering, Tier 1/2/3 quality scoring,
corporate vs. webmail filtering, TLD classification, and non-blocking async MX verification.
"""

from __future__ import annotations
import asyncio
import re
import socket
from dataclasses import dataclass
from typing import Dict, Optional, Set, Tuple

try:
    import tldextract
except ImportError:
    tldextract = None

try:
    import dns.resolver
except ImportError:
    dns = None

try:
    from email_validator import validate_email
except ImportError:
    validate_email = None

from ..utils.config import CrawlConfig, EmailQualityTier, EmailTypeFilter, ROLE_PATTERNS


COUNTRY_TLD_MAP = {
    "uk": "United Kingdom",
    "co.uk": "United Kingdom",
    "org.uk": "United Kingdom",
    "de": "Germany",
    "ng": "Nigeria",
    "com.ng": "Nigeria",
    "ca": "Canada",
    "au": "Australia",
    "com.au": "Australia",
    "fr": "France",
    "nl": "Netherlands",
    "es": "Spain",
    "it": "Italy",
    "ch": "Switzerland",
    "za": "South Africa",
    "co.za": "South Africa",
    "in": "India",
    "co.in": "India",
    "br": "Brazil",
    "com.br": "Brazil",
    "us": "United States",
    "com": "Global (.com)",
    "net": "Global (.net)",
    "org": "Non-Profit (.org)",
    "io": "Tech (.io)",
    "ai": "AI (.ai)",
    "co": "Global (.co)",
}

FREE_WEBMAIL_DOMAINS: Set[str] = {
    "gmail.com", "googlemail.com", "outlook.com", "hotmail.com", "live.com",
    "msn.com", "yahoo.com", "yahoo.co.uk", "yahoo.fr", "ymail.com", "aol.com",
    "icloud.com", "me.com", "mac.com", "proton.me", "protonmail.com",
    "zoho.com", "gmx.com", "gmx.de", "mail.com", "yandex.com", "yandex.ru",
    "fastmail.com", "tutanota.com", "hey.com",
}

DISPOSABLE_DOMAINS: Set[str] = {
    "mailinator.com", "guerrillamail.com", "guerrillamail.net", "tempmail.com",
    "temp-mail.org", "10minutemail.com", "10minutemail.net", "yopmail.com",
    "sharklasers.com", "trashmail.com", "throwaway.email", "getnada.com",
    "dispostable.com", "fakeinbox.com", "maildrop.cc", "mintemail.com",
    "mohmal.com", "burnermail.io", "mailnesia.com", "spamgourmet.com",
    "mytemp.email", "tempail.com", "emailondeck.com", "inboxbear.com",
    "getairmail.com", "tempmailo.com", "dropmail.me", "moakt.com",
}

HONEYPOT_PREFIXES: Set[str] = {
    "test", "tester", "spam", "spamtrap", "honeypot", "trap", "abuse",
    "noreply", "no-reply", "no_reply", "donotreply", "do-not-reply", "do_not_reply",
    "postmaster", "mailer-daemon", "mailerdaemon", "webmaster", "hostmaster",
    "null", "nobody", "root", "devnull", "bounce", "bounces", "unsubscribe",
    "notifications", "notification", "alerts", "automated", "auto-reply",
    "autoreply", "daemon", "sentry", "example", "placeholder", "yourname", "user",
}

HONEYPOT_DOMAINS: Set[str] = {
    "example.com", "example.org", "example.net", "domain.com", "sample.com",
    "test.com", "yoursite.com", "yourdomain.com", "company.com", "email.com",
    "website.com", "mysite.com", "localhost", "sentry.io", "wixpress.com",
    "schema.org", "w3.org", "googleusercontent.com", "gstatic.com", "gravatar.com",
    "github.com", "facebook.com", "twitter.com", "linkedin.com", "instagram.com",
    "tiktok.com", "youtube.com", "cloudflare.com", "wordpress.org", "mysite.org",
}

MEDIA_EXTENSIONS: Set[str] = {
    "png", "jpg", "jpeg", "gif", "svg", "webp", "ico", "bmp", "tiff", "avif",
    "woff", "woff2", "ttf", "eot", "otf", "css", "js", "mjs", "map",
    "mp4", "mp3", "wav", "pdf", "zip", "tar", "gz", "exe", "dmg",
    "json", "xml", "csv",
}

TIER_1_PREFIXES: Set[str] = {
    "sales", "partnerships", "partner", "partners", "procurement", "buying", "buyer",
    "buyers", "purchasing", "invest", "investor", "investors", "ir", "deals", "pitch",
    "dealflow", "press", "media", "pr", "ceo", "founder", "founders", "cofounder",
    "owner", "president", "director", "managing", "principal", "cto", "cfo", "coo", "cmo",
    "vp", "head", "bizdev", "bd", "newbusiness", "business", "commercial", "enterprise",
    "growth", "trade", "wholesale", "export", "import", "quotes", "logistics", "freight",
    "operations", "ops", "sommelier", "cellar", "events", "hospitality", "vendors",
    "suppliers", "merchandising", "leasing", "otc", "listing", "grants", "ecosystem",
    "institutional", "corporate", "marketing", "collab",
}

TIER_2_GENERAL_PREFIXES: Set[str] = {
    "info", "contact", "hello", "hi", "support", "help", "service", "services",
    "office", "admin", "team", "general", "enquiries", "inquiries", "mail",
    "reception", "care", "customerservice", "billing", "desk", "orders",
    "store", "shop", "winery", "wine", "bookings", "reservations",
}


@dataclass(frozen=True)
class FilteredLead:
    """Validated, enriched, and quality-tiered lead returned by LeadFilter."""
    email: str
    extracted_name: str
    domain: str
    role: str
    country_tld: str
    confidence_score: int
    quality_tier: str
    is_corporate: bool
    mx_verified: str


class LeadFilter:
    """Multi-stage intelligent filter, quality ranker, and async MX verifier."""

    def __init__(self, config: CrawlConfig):
        self.config = config
        self.seen_emails: Set[str] = set()
        self.mx_cache: Dict[str, bool] = {}
        self._mx_locks: Dict[str, asyncio.Lock] = {}
        self._tld_extractor = None
        if tldextract:
            try:
                self._tld_extractor = tldextract.TLDExtract(cache_dir=False, suffix_list_urls=())
            except Exception:
                self._tld_extractor = None

    def reset(self) -> None:
        """Clears in-memory deduplication set and caches."""
        self.seen_emails.clear()
        self.mx_cache.clear()
        self._mx_locks.clear()

    def process(
        self,
        raw_email: str,
        extracted_name: str,
        source_url: str,
        http_status: int = 200,
        base_confidence: int = 80,
    ) -> Optional[Tuple[str, str, str, str, str, int]]:
        """
        Backward-compatible synchronous wrapper returning:
            (email, name, domain, role, country_tld, confidence) or None if rejected.
        """
        result = self.process_lead(
            raw_email=raw_email,
            extracted_name=extracted_name,
            source_url=source_url,
            http_status=http_status,
            base_confidence=base_confidence,
        )
        if not result:
            return None
        return (
            result.email,
            result.extracted_name,
            result.domain,
            result.role,
            result.country_tld,
            result.confidence_score,
        )

    def process_lead(
        self,
        raw_email: str,
        extracted_name: str,
        source_url: str,
        http_status: int = 200,
        base_confidence: int = 80,
    ) -> Optional[FilteredLead]:
        """Synchronous filtering, quality tiering, and optional MX verification."""
        pre = self._validate_and_enrich(raw_email, extracted_name, base_confidence)
        if not pre:
            return None

        email, name, domain, role_label, country_name, confidence, quality_tier, is_corporate = pre
        mx_status = "Unchecked"

        if self.config.enable_mx_validation:
            has_mx = self._check_mx_record(domain)
            if not has_mx:
                return None
            mx_status = "Valid"
            confidence = min(100, confidence + 8)

        if self.config.enable_deduplication:
            self.seen_emails.add(email)

        return FilteredLead(
            email=email,
            extracted_name=name,
            domain=domain,
            role=role_label,
            country_tld=country_name,
            confidence_score=confidence,
            quality_tier=quality_tier,
            is_corporate=is_corporate,
            mx_verified=mx_status,
        )

    async def process_lead_async(
        self,
        raw_email: str,
        extracted_name: str,
        source_url: str,
        http_status: int = 200,
        base_confidence: int = 80,
    ) -> Optional[FilteredLead]:
        """Async filtering, quality tiering, and non-blocking MX record verification."""
        pre = self._validate_and_enrich(raw_email, extracted_name, base_confidence)
        if not pre:
            return None

        email, name, domain, role_label, country_name, confidence, quality_tier, is_corporate = pre
        mx_status = "Unchecked"

        if self.config.enable_mx_validation:
            has_mx = await self.verify_mx_async(domain)
            if not has_mx:
                return None
            mx_status = "Valid"
            confidence = min(100, confidence + 8)

        if self.config.enable_deduplication:
            if email in self.seen_emails:
                return None
            self.seen_emails.add(email)

        return FilteredLead(
            email=email,
            extracted_name=name,
            domain=domain,
            role=role_label,
            country_tld=country_name,
            confidence_score=confidence,
            quality_tier=quality_tier,
            is_corporate=is_corporate,
            mx_verified=mx_status,
        )

    async def verify_mx_async(self, domain: str) -> bool:
        """Performs cached, per-domain serialized async DNS MX lookup off the event loop."""
        dom = domain.lower().strip()
        if dom in self.mx_cache:
            return self.mx_cache[dom]

        lock = self._mx_locks.setdefault(dom, asyncio.Lock())
        async with lock:
            if dom in self.mx_cache:
                return self.mx_cache[dom]
            return await asyncio.to_thread(self._check_mx_record, dom)

    def _validate_and_enrich(
        self,
        raw_email: str,
        extracted_name: str,
        base_confidence: int,
    ) -> Optional[Tuple[str, str, str, str, str, int, str, bool]]:
        """Core validation, junk filtering, TLD mapping, role matching, and tier scoring."""
        email = raw_email.strip().lower()

        # 1. Deduplication
        if self.config.enable_deduplication and email in self.seen_emails:
            return None

        # 2. Basic format sanity
        if "@" not in email:
            return None
        local, domain = email.split("@", 1)
        if not local or not domain or "." not in domain:
            return None

        # 3. Garbage, disposable, & honeypot filtering
        if self.config.enable_garbage_filtering:
            if not self._passes_garbage_filter(local, domain):
                return None

        # 4. Corporate vs Webmail filter
        is_corporate = domain not in FREE_WEBMAIL_DOMAINS
        if self.config.email_type_filter == EmailTypeFilter.CORPORATE_ONLY and not is_corporate:
            return None

        # 5. TLD Extraction & Country Classifier
        registered_domain, suffix = self._extract_tld_info(domain)
        country_name = COUNTRY_TLD_MAP.get(suffix, f".{suffix}".upper() if suffix else "Unknown")

        if self.config.country_tld:
            target = self.config.country_tld.lower().strip(".")
            if not (suffix == target or suffix.endswith(f".{target}") or domain.endswith(f".{target}")):
                return None

        # 6. Syntax validation via email-validator if installed
        confidence = base_confidence
        if validate_email:
            try:
                validate_email(email, check_deliverability=False)
                confidence = min(100, confidence + 5)
            except Exception:
                return None

        # 7. Role Classification
        role_label = self._classify_role(local)

        # 8. Quality Tier Classification (Tier 1 / Tier 2 / Tier 3)
        quality_tier, tier_bonus = self.classify_quality_tier(local, domain, role_label, is_corporate)
        confidence = min(100, confidence + tier_bonus)

        # Clean display name
        clean_name = extracted_name.strip() if extracted_name else ""
        if not clean_name or clean_name.lower() == local.lower():
            clean_name = self._format_name(local)

        return (email, clean_name, domain, role_label, country_name, confidence, quality_tier, is_corporate)

    def classify_quality_tier(
        self,
        local: str,
        domain: str,
        role_label: str,
        is_corporate: bool,
    ) -> Tuple[str, int]:
        """
        Ranks extracted emails into 3 actionable B2B quality tiers:
        - Tier 1 (High Value): Role-based B2B (sales@, partnerships@, procurement@, buying@,
          invest@, press@, ceo@, founder@) or named executive emails on custom corporate domains.
        - Tier 2 (General Business): info@, contact@, hello@, support@ on custom corporate domains.
        - Tier 3 (Webmail): Verified contacts on free webmail providers (@gmail.com, @outlook.com, etc.).
        """
        if not is_corporate or domain in FREE_WEBMAIL_DOMAINS:
            return (EmailQualityTier.TIER_3.value, 0)

        cleaned = re.sub(r"[^a-zA-Z]", "", local).lower()

        # Check explicit Tier 1 high-value B2B role prefixes
        for pat in TIER_1_PREFIXES:
            if cleaned == pat or cleaned.startswith(pat) or cleaned.endswith(pat):
                return (EmailQualityTier.TIER_1.value, 10)

        # Check explicit Tier 2 general business prefixes
        for pat in TIER_2_GENERAL_PREFIXES:
            if cleaned == pat or cleaned.startswith(pat):
                return (EmailQualityTier.TIER_2.value, 4)

        # Named executive / individual mailbox on a custom corporate domain -> Tier 1
        if role_label in (
            "Founders / C-Level",
            "Sales / BizDev",
            "Procurement / Buying",
            "Investment / IR",
            "Press / Media",
            "Hospitality / Events",
            "Personal",
        ):
            return (EmailQualityTier.TIER_1.value, 8)

        # Likely a first-name corporate mailbox (e.g. sarah@acmelogistics.com)
        if cleaned.isalpha() and 3 <= len(cleaned) <= 14:
            return (EmailQualityTier.TIER_1.value, 7)

        return (EmailQualityTier.TIER_2.value, 4)

    def _passes_garbage_filter(self, local: str, domain: str) -> bool:
        """Determines if email is disposable, honeypot, spam trap, or image/asset artifact."""
        if domain in HONEYPOT_DOMAINS or domain in DISPOSABLE_DOMAINS:
            return False

        # Reject subdomains of disposable or honeypot domains
        for blocked_dom in DISPOSABLE_DOMAINS:
            if domain.endswith(f".{blocked_dom}"):
                return False

        cleaned_local = local.strip().lower()
        if cleaned_local in HONEYPOT_PREFIXES:
            return False

        # Catch prefix variants like noreply-123@, do-not-reply.system@
        for prefix in ("noreply", "no-reply", "no_reply", "donotreply", "do-not-reply", "mailer-daemon", "spamtrap", "honeypot"):
            if cleaned_local.startswith(prefix):
                return False

        # Suspicious artifact / build tokens
        if any(token in cleaned_local for token in ("u002f", "u003c", "webpack", "react", "avatar", "sprite", "bundle", "chunk")):
            return False

        # Ending in static media/asset extension
        ext = domain.rsplit(".", 1)[-1].lower()
        if ext in MEDIA_EXTENSIONS:
            return False

        # Image resolution or retina asset strings (e.g. icon@2x.png, banner_200x200@...)
        if re.search(r"\d+x\d+", cleaned_local) or cleaned_local.endswith("@2x") or domain.startswith(("2x.", "3x.")):
            return False

        # Disallow hex-hash tracking addresses (e.g. 8f9c2a4b6d8e0f1a2b3c@sentry.io)
        if len(cleaned_local) >= 24 and re.fullmatch(r"[0-9a-f._-]+", cleaned_local):
            return False

        # Disallow whitespace or invalid characters
        if any(c in cleaned_local for c in (" ", "\t", "\n", "\r", "\\", "/", "<", ">")):
            return False

        return True

    def _extract_tld_info(self, domain: str) -> Tuple[str, str]:
        """Returns (registered_domain, suffix) with offline-safe fallback."""
        if self._tld_extractor:
            try:
                ext = self._tld_extractor(domain)
                registered = ext.registered_domain or domain
                suffix = ext.suffix or domain.rsplit(".", 1)[-1]
                return registered, suffix
            except Exception:
                self._tld_extractor = None

        parts = domain.lower().split(".")
        if len(parts) >= 3:
            two_part_suffix = f"{parts[-2]}.{parts[-1]}"
            if two_part_suffix in COUNTRY_TLD_MAP:
                return ".".join(parts[-3:]), two_part_suffix
        suffix = parts[-1] if len(parts) > 1 else ""
        registered = ".".join(parts[-2:]) if len(parts) >= 2 else domain
        return registered, suffix

    def _classify_role(self, local: str) -> str:
        """Identifies corporate role from local mailbox prefix."""
        cleaned = re.sub(r"[^a-zA-Z]", "", local).lower()

        for role_name, patterns in ROLE_PATTERNS.items():
            for pat in patterns:
                if pat == cleaned or cleaned.startswith(pat) or cleaned.endswith(pat):
                    return role_name

        # Named executive / personal format (first.last, first_last, jsmith)
        if ("." in local or "_" in local or "-" in local) and len(local) > 4:
            return "Personal"

        return "General / Inquiries"

    def _check_mx_record(self, domain: str) -> bool:
        """Queries DNS MX records for domain with in-memory caching."""
        dom = domain.lower().strip()
        if dom in self.mx_cache:
            return self.mx_cache[dom]

        if dns:
            try:
                answers = dns.resolver.resolve(dom, "MX", lifetime=3.0)
                if len(answers) > 0:
                    self.mx_cache[dom] = True
                    return True
            except Exception:
                pass

        # Fallback A/AAAA check only if dnspython is unavailable
        if dns is None:
            try:
                socket.getaddrinfo(dom, 25, socket.AF_UNSPEC, socket.SOCK_STREAM)
                self.mx_cache[dom] = True
                return True
            except Exception:
                pass

        self.mx_cache[dom] = False
        return False

    def _format_name(self, local: str) -> str:
        """Transforms sarah.connor into Sarah Connor."""
        cleaned = re.sub(r"\d+", "", local)
        parts = [p.capitalize() for p in re.split(r"[._\-+]+", cleaned) if len(p) > 1]
        return " ".join(parts) if parts else local.capitalize()
