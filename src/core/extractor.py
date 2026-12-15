"""
LeadFlow Intelligence Suite - Regex, Structured Schema & DOM Email Extractor
Handles RFC 5322 patterns, mailto links, JSON-LD/Microdata schema, Cloudflare email
obfuscation decoding, footer/contact block prioritization, and text obfuscation unmasking.
"""

from __future__ import annotations
import html
import json
import re
import urllib.parse
from dataclasses import dataclass, asdict
from typing import Any, Dict, List, Optional, Tuple
from bs4 import BeautifulSoup


@dataclass
class ExtractedLead:
    """Represents a validated, enriched, quality-tiered email lead."""
    email: str
    domain: str
    extracted_name: str
    role: str
    country_tld: str
    confidence_score: int
    source_url: str
    http_status: int
    timestamp: str
    quality_tier: str = "Tier 2 (General Business)"
    is_corporate: bool = True
    mx_verified: str = "Unchecked"

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


class EmailExtractor:
    """Production-grade email extraction engine with schema and obfuscation support."""

    # Standard RFC 5322 compliant email regex
    EMAIL_REGEX = re.compile(
        r"[a-zA-Z0-9.!#$%&'*+/=?^_`{|}~-]+@[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?(?:\.[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?)+",
        re.IGNORECASE,
    )

    # Obfuscated email patterns
    OBFUSCATED_PATTERNS = [
        # user [at] domain [dot] com or user (at) domain (dot) com or user {at} domain {dot} com
        re.compile(
            r"([a-zA-Z0-9._%+-]+)\s*(?:\[at\]|\(at\)|\{at\}|\[@\]|\(@\)|@|\s+at\s+)\s*([a-zA-Z0-9.-]+)\s*(?:\[dot\]|\(dot\)|\{dot\}|\[\.\]|\.|\s+dot\s+)\s*([a-zA-Z]{2,}(?:\.[a-zA-Z]{2,})?)",
            re.IGNORECASE,
        ),
        # user AT domain DOT com
        re.compile(
            r"\b([a-zA-Z0-9._%+-]+)\s+AT\s+([a-zA-Z0-9.-]+)\s+DOT\s+([a-zA-Z]{2,})\b",
            re.IGNORECASE,
        ),
    ]

    # File extensions commonly found in image/asset URLs that mimic emails
    INVALID_EXTENSIONS = {
        "png", "jpg", "jpeg", "gif", "svg", "webp", "ico", "bmp", "tiff", "avif",
        "woff", "woff2", "ttf", "eot", "otf", "css", "js", "mjs", "map",
        "mp4", "mp3", "wav", "webm", "pdf", "zip", "tar", "gz", "rar",
        "exe", "dmg", "msi", "json", "xml", "csv", "txt", "php", "asp", "html",
    }

    CONTACT_BLOCK_HINTS = (
        "contact", "footer", "vcard", "impressum", "address",
        "inquiries", "enquiries", "reach-us", "connect", "team",
    )

    def __init__(self, enable_obfuscation: bool = True):
        self.enable_obfuscation = enable_obfuscation

    def extract_from_html(
        self,
        html_content: str,
        source_url: str = "",
        http_status: int = 200,
    ) -> List[Tuple[str, str, int]]:
        """
        Extracts raw email candidates from HTML across mailto links, JSON-LD/Microdata,
        Cloudflare data-cfemail spans, footer/contact blocks, visible text, and obfuscated patterns.
        Returns a list of tuples: (email, candidate_name, base_confidence)
        """
        candidates: Dict[str, Tuple[str, int]] = {}
        if not html_content:
            return []

        decoded_html = html.unescape(html_content)

        soup = None
        try:
            soup = BeautifulSoup(decoded_html, "html.parser")
        except Exception:
            pass

        def _register(raw_email: str, name: str, confidence: int) -> None:
            cleaned = raw_email.strip(".,;:()<>[]\"' \t\r\n")
            if not self._is_valid_syntax(cleaned):
                return
            norm = cleaned.lower()
            clean_name = name.strip() if name else ""
            if not clean_name or "@" in clean_name or len(clean_name) > 60:
                clean_name = self._name_from_email(norm)
            existing = candidates.get(norm)
            if existing is None or confidence > existing[1]:
                candidates[norm] = (clean_name, confidence)

        if soup:
            # 1. Extract from Schema.org JSON-LD scripts BEFORE decomposing <script> tags
            for script in soup.find_all("script", attrs={"type": re.compile(r"ld\+json", re.I)}):
                script_text = script.string or script.get_text() or ""
                if script_text.strip():
                    self._extract_from_jsonld(script_text, _register)

            # 2. Extract from Microdata itemprop="email"
            for el in soup.find_all(attrs={"itemprop": re.compile(r"^email$", re.I)}):
                val = el.get("content") or el.get("href") or el.get_text(strip=True) or ""
                if val.lower().startswith("mailto:"):
                    val = self._parse_mailto(val) or ""
                if val:
                    _register(val, "", 92)

            # 3. Decode Cloudflare data-cfemail protected links/spans
            if self.enable_obfuscation:
                for cf_el in soup.find_all(attrs={"data-cfemail": True}):
                    decoded_cf = self._decode_cfemail(cf_el.get("data-cfemail", ""))
                    if decoded_cf:
                        _register(decoded_cf, "", 90)

            # 4. Extract from mailto: links in DOM
            for a_tag in soup.find_all("a", href=True):
                href = a_tag["href"].strip()
                if href.lower().startswith("mailto:"):
                    clean_mailto = self._parse_mailto(href)
                    if clean_mailto:
                        anchor_name = a_tag.get_text(strip=True)
                        _register(clean_mailto, anchor_name, 92)

            # 5. Strip non-visible elements (scripts, styles, noscript, meta)
            for element in soup(["script", "style", "noscript", "meta"]):
                element.decompose()

            # 6. Prioritize footer / address / contact block emails (higher confidence)
            for block in self._find_contact_blocks(soup):
                block_text = block.get_text(separator=" ")
                for match in self.EMAIL_REGEX.finditer(block_text):
                    _register(match.group(0), "", 88)
                if self.enable_obfuscation:
                    for reconstructed in self._extract_obfuscated_from_text(block_text):
                        _register(reconstructed, "", 82)

            clean_text = soup.get_text(separator=" ")
        else:
            clean_text = decoded_html

        # 7. Extract standard emails from full visible text
        for match in self.EMAIL_REGEX.finditer(clean_text):
            _register(match.group(0), "", 80)

        # 8. Extract obfuscated emails from full visible text if enabled
        if self.enable_obfuscation:
            for reconstructed in self._extract_obfuscated_from_text(clean_text):
                _register(reconstructed, "", 76)

        # 9. Search raw HTML attributes (like data-email, data-mailto)
        for raw_email in self.EMAIL_REGEX.findall(decoded_html):
            _register(raw_email, "", 74)

        return [(email, name, conf) for email, (name, conf) in candidates.items()]

    def _find_contact_blocks(self, soup: BeautifulSoup) -> List[Any]:
        """Locates footer, address, and semantic contact sections in DOM."""
        blocks = list(soup.find_all(["footer", "address"]))
        for tag in soup.find_all(["section", "div"], limit=250):
            attr_parts = []
            cls = tag.get("class")
            if isinstance(cls, list):
                attr_parts.extend(str(c).lower() for c in cls)
            elif cls:
                attr_parts.append(str(cls).lower())
            el_id = str(tag.get("id") or "").lower()
            if el_id:
                attr_parts.append(el_id)
            joined = " ".join(attr_parts)
            if any(h in joined for h in self.CONTACT_BLOCK_HINTS):
                blocks.append(tag)
        return blocks

    def _extract_from_jsonld(self, raw_json: str, register_cb) -> None:
        """Recursively extracts email fields from Schema.org JSON-LD blocks."""
        try:
            payload = json.loads(raw_json)
        except Exception:
            return

        def _walk(node: Any, parent_name: str = "") -> None:
            if isinstance(node, dict):
                current_name = str(node.get("name") or node.get("contactType") or parent_name or "")
                email_val = node.get("email")
                if isinstance(email_val, str):
                    cleaned = email_val.replace("mailto:", "").strip()
                    register_cb(cleaned, current_name, 92)
                elif isinstance(email_val, list):
                    for item in email_val:
                        if isinstance(item, str):
                            register_cb(item.replace("mailto:", "").strip(), current_name, 92)
                for value in node.values():
                    if isinstance(value, (dict, list)):
                        _walk(value, current_name)
            elif isinstance(node, list):
                for item in node:
                    _walk(item, parent_name)

        _walk(payload)

    def _extract_obfuscated_from_text(self, text: str) -> List[str]:
        """Unmasks common textual email obfuscations."""
        found: List[str] = []
        for pattern in self.OBFUSCATED_PATTERNS:
            for match in pattern.finditer(text):
                user, domain, tld = match.groups()
                reconstructed = f"{user}@{domain}.{tld}".strip().lower()
                found.append(reconstructed)
        return found

    @staticmethod
    def _decode_cfemail(encoded_hex: str) -> Optional[str]:
        """Decodes Cloudflare XOR-obfuscated data-cfemail hex string."""
        try:
            hex_str = encoded_hex.strip()
            if len(hex_str) < 4 or len(hex_str) % 2 != 0:
                return None
            key = int(hex_str[:2], 16)
            chars = [
                chr(int(hex_str[i:i + 2], 16) ^ key)
                for i in range(2, len(hex_str), 2)
            ]
            decoded = "".join(chars).strip()
            return decoded if "@" in decoded else None
        except Exception:
            return None

    def _parse_mailto(self, href: str) -> Optional[str]:
        """Extracts clean email address from mailto: URL scheme."""
        try:
            unquoted = urllib.parse.unquote(href)
            email_part = unquoted[7:].split("?")[0].strip()
            first_email = re.split(r"[,;]", email_part)[0].strip()
            return first_email
        except Exception:
            return None

    def _is_valid_syntax(self, email: str) -> bool:
        """Preliminary syntax filter to drop image assets or malformed patterns."""
        if not email or "@" not in email:
            return False
        if len(email) > 254:
            return False

        parts = email.split("@")
        if len(parts) != 2:
            return False

        local_part, domain_part = parts
        if not local_part or not domain_part:
            return False

        if "." not in domain_part:
            return False

        # Reject CDN paths or URLs in local part
        if "/" in local_part or "\\" in local_part or "jsdelivr" in local_part or "unpkg" in local_part:
            return False

        # Reject phone numbers disguised as domains (e.g. 704.246.0864)
        if re.search(r"\d+\.\d+\.\d+", domain_part):
            return False

        ext = domain_part.rsplit(".", 1)[-1].lower()
        if not ext.isalpha() or len(ext) < 2 or len(ext) > 12:
            return False

        if ext in self.INVALID_EXTENSIONS:
            return False

        if ext in {"how", "where", "view", "about", "from", "to", "is", "the", "you", "and", "or", "with", "at", "what", "why"}:
            return False

        if local_part.startswith(".") or local_part.endswith(".") or ".." in local_part:
            return False

        if domain_part.startswith(".") or domain_part.endswith(".") or ".." in domain_part:
            return False

        return True

    def _name_from_email(self, email: str) -> str:
        """Derives clean human-readable name from local part."""
        local = email.split("@")[0]
        cleaned = re.sub(r"\d+", "", local)
        tokens = [t.capitalize() for t in re.split(r"[._\-+]+", cleaned) if len(t) > 1]
        if tokens:
            return " ".join(tokens)
        return local.capitalize()
