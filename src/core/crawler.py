"""
LeadFlow Intelligence Suite - Async Crawler & Multi-Engine Boolean Discovery Engine
High-throughput, respectful HTTP/2 crawler with boolean dork expansion, rate-limiting,
User-Agent rotation, prioritized contact-path crawling, and async MX verification.
"""

from __future__ import annotations
import asyncio
import base64
import random
import time
import urllib.parse
from typing import Any, Callable, Dict, List, Optional, Set, Tuple
from urllib.robotparser import RobotFileParser

import httpx
from bs4 import BeautifulSoup

from ..utils.config import CrawlConfig, CrawlMode, EmailQualityTier
from ..utils.user_agents import UserAgentRotator
from .extractor import EmailExtractor, ExtractedLead
from .filter import LeadFilter
from .presets import ExpandedQuery, QueryExpansionEngine


class AsyncCrawler:
    """Enterprise async web crawler with boolean search discovery and priority contact probing."""

    PRIORITY_LINK_KEYWORDS: Tuple[str, ...] = (
        "contact", "about", "team", "people", "staff", "management",
        "leadership", "directory", "impressum", "connect", "reach-us",
        "partners", "partnership", "wholesale", "trade", "press", "media",
        "investors", "investor", "portfolio", "quote", "export", "import",
        "sommelier", "cellar", "suppliers", "vendors", "co-packing", "offices",
    )

    def __init__(
        self,
        config: CrawlConfig,
        on_lead_found: Optional[Callable[[ExtractedLead], None]] = None,
        on_progress: Optional[Callable[[Dict[str, Any]], None]] = None,
        on_log: Optional[Callable[[str, str], None]] = None,
    ):
        self.config = config
        self.on_lead_found = on_lead_found
        self.on_progress = on_progress
        self.on_log = on_log

        self.ua_rotator = UserAgentRotator(config.user_agent_mode)
        self.extractor = EmailExtractor(enable_obfuscation=config.enable_obfuscation_decoding)
        self.lead_filter = LeadFilter(config)

        self._pause_event = asyncio.Event()
        self._pause_event.set()
        self._stop_requested = False

        self.visited_urls: Set[str] = set()
        self.robots_cache: Dict[str, RobotFileParser] = {}

        # Live telemetry counters
        self.total_leads = 0
        self.total_scanned = 0
        self.queries_executed = 0
        self.queries_total = 0
        self.corporate_count = 0
        self.webmail_count = 0
        self.tier1_count = 0
        self.tier2_count = 0
        self.tier3_count = 0
        self.start_time: float = 0.0

    def pause(self) -> None:
        self._pause_event.clear()
        self._log("INFO", "Crawl worker paused by user.")

    def resume(self) -> None:
        self._pause_event.set()
        self._log("INFO", "Crawl worker resumed.")

    def stop(self) -> None:
        self._stop_requested = True
        self._pause_event.set()
        self._log("WARN", "Stop requested. Finalizing operations...")

    def _log(self, level: str, message: str) -> None:
        if self.on_log:
            self.on_log(level, message)

    def _update_stats(self, current_url: str) -> None:
        elapsed = max(1.0, time.time() - self.start_time)
        rate = round((self.total_leads / elapsed) * 60, 1)
        if self.on_progress:
            self.on_progress({
                "scanned_count": self.total_scanned,
                "leads_count": self.total_leads,
                "queries_executed": self.queries_executed,
                "queries_total": self.queries_total,
                "corporate_count": self.corporate_count,
                "webmail_count": self.webmail_count,
                "tier1_count": self.tier1_count,
                "tier2_count": self.tier2_count,
                "tier3_count": self.tier3_count,
                "current_url": current_url,
                "rate": rate,
                "elapsed": elapsed,
            })

    async def _emit_validated_candidates(
        self,
        raw_candidates: List[Tuple[str, str, int]],
        source_url: str,
        http_status: int,
    ) -> None:
        """Runs extracted candidates through async filter, quality tiering, and MX checks."""
        for raw_email, name, base_conf in raw_candidates:
            if self._stop_requested or self.total_leads >= self.config.hard_stop_ceiling:
                break

            filtered = await self.lead_filter.process_lead_async(
                raw_email=raw_email,
                extracted_name=name,
                source_url=source_url,
                http_status=http_status,
                base_confidence=base_conf,
            )
            if not filtered:
                continue

            lead = ExtractedLead(
                email=filtered.email,
                domain=filtered.domain,
                extracted_name=filtered.extracted_name,
                role=filtered.role,
                country_tld=filtered.country_tld,
                confidence_score=filtered.confidence_score,
                source_url=source_url,
                http_status=http_status,
                timestamp=time.strftime("%Y-%m-%d %H:%M:%S"),
                quality_tier=filtered.quality_tier,
                is_corporate=filtered.is_corporate,
                mx_verified=filtered.mx_verified,
            )

            self.total_leads += 1
            if filtered.is_corporate:
                self.corporate_count += 1
            else:
                self.webmail_count += 1

            if filtered.quality_tier == EmailQualityTier.TIER_1.value:
                self.tier1_count += 1
            elif filtered.quality_tier == EmailQualityTier.TIER_2.value:
                self.tier2_count += 1
            else:
                self.tier3_count += 1

            self._log(
                "SUCCESS",
                f"[{filtered.quality_tier}] {lead.email} ({lead.extracted_name}) - {lead.role}",
            )
            if self.on_lead_found:
                self.on_lead_found(lead)
            self._update_stats(source_url)

    async def run(self) -> None:
        """Main crawl execution routine."""
        self.start_time = time.time()
        self.visited_urls.clear()
        self.robots_cache.clear()
        self.lead_filter.reset()
        self.total_leads = 0
        self.total_scanned = 0
        self.queries_executed = 0
        self.queries_total = 0
        self.corporate_count = 0
        self.webmail_count = 0
        self.tier1_count = 0
        self.tier2_count = 0
        self.tier3_count = 0
        self._stop_requested = False
        self._pause_event.set()

        limits = httpx.Limits(
            max_keepalive_connections=self.config.concurrency_limit * 2,
            max_connections=self.config.concurrency_limit * 3,
        )
        timeout = httpx.Timeout(self.config.timeout_seconds, connect=8.0)

        async with httpx.AsyncClient(
            http2=True,
            limits=limits,
            timeout=timeout,
            follow_redirects=True,
            verify=False,
        ) as client:
            try:
                if self.config.mode == CrawlMode.KEYWORD_SEARCH:
                    await self._run_search_discovery(client)
                elif self.config.mode == CrawlMode.BULK_LIST:
                    await self._run_bulk_crawl(client)
                else:
                    await self._run_deep_domain_crawl(client)
            except asyncio.CancelledError:
                self._log("WARN", "Crawl worker task cancelled.")
            except Exception as e:
                self._log("ERROR", f"Crawl engine unexpected error: {e}")
            finally:
                self._update_stats("Complete")
                self._log(
                    "SUCCESS",
                    f"Session complete: {self.total_leads} leads "
                    f"(Tier 1: {self.tier1_count}, Corp: {self.corporate_count}, Webmail: {self.webmail_count}) "
                    f"across {self.total_scanned} pages & {self.queries_executed} queries.",
                )

    async def _run_search_discovery(self, client: httpx.AsyncClient) -> None:
        """Executes expanded boolean/dork queries across search engines, then deep-crawls discovered domains."""
        expanded_queries = QueryExpansionEngine.build_queries(
            search_query=self.config.search_query,
            industry_niche=self.config.industry_niche,
            role_query=self.config.role_query,
            country_tld=self.config.country_tld,
            target_city=self.config.target_city,
            selected_presets=self.config.selected_presets,
            search_mode=self.config.search_mode,
            email_type_filter=self.config.email_type_filter,
        )
        self.queries_total = len(expanded_queries)
        self._update_stats("Initializing search discovery...")

        self._log(
            "INFO",
            f"Search Discovery ({self.config.search_mode.value}): "
            f"Prepared {len(expanded_queries)} targeted queries | "
            f"Email Filter: {self.config.email_type_filter.value}",
        )

        discovered_urls: List[str] = []
        if expanded_queries:
            try:
                discovered_urls = await self._search_multi_engine(client, expanded_queries)
            except Exception as e:
                self._log("ERROR", f"Search discovery error: {e}")

        # Supplement with vertical-specific curated B2B seeds so results still flow even if engines throttle
        fallback_q = " ".join(
            part for part in (self.config.search_query, self.config.industry_niche) if part
        )
        curated_seeds = QueryExpansionEngine.collect_seed_domains(
            selected_presets=self.config.selected_presets,
            fallback_query=fallback_q,
        )

        clean_discovered = [
            u for u in discovered_urls if self._is_safe_target(u) and "example.com" not in u
        ]
        # Prioritize search-discovered targets first, followed by vertical seeds
        final_targets = list(dict.fromkeys(clean_discovered + curated_seeds))

        if not final_targets:
            self._log("WARN", "No target URLs discovered from search queries.")
            return

        self._log(
            "SUCCESS",
            f"Enqueuing {len(final_targets)} prioritized target domains "
            f"({len(clean_discovered)} discovered + {len(curated_seeds)} vertical seeds)...",
        )
        await self._crawl_queue(client, final_targets)

    async def _search_multi_engine(
        self,
        client: httpx.AsyncClient,
        expanded_queries: List[ExpandedQuery],
    ) -> List[str]:
        """
        Executes expanded boolean queries across Bing, DuckDuckGo HTML, and Yahoo
        with ethical jitter, rate-limiting, and User-Agent rotation between queries.
        """
        all_targets: List[str] = []

        for idx, eq in enumerate(expanded_queries):
            if self._stop_requested or self.total_leads >= self.config.hard_stop_ceiling:
                break
            await self._pause_event.wait()

            self.queries_executed += 1
            self._update_stats(f"Query [{self.queries_executed}/{self.queries_total}]: {eq.query[:65]}")
            self._log("INFO", f"Query {self.queries_executed}/{self.queries_total} [{eq.strategy}]: {eq.query}")

            # 1. Bing Organic Search
            bing_hits = await self._query_bing(client, eq.query)
            all_targets.extend(bing_hits)

            # 2. If Bing returned few hits (or every 2nd query), also query DuckDuckGo HTML & Yahoo
            if not self._stop_requested and (len(bing_hits) < 4 or idx % 2 == 0):
                ddg_hits = await self._query_duckduckgo(client, eq.query)
                all_targets.extend(ddg_hits)

            if not self._stop_requested and len(bing_hits) < 3 and idx < 4:
                yahoo_hits = await self._query_yahoo(client, eq.query)
                all_targets.extend(yahoo_hits)

            # Ethical search rate-limiting with randomized jitter to prevent search engine blocks
            delay = (max(500, self.config.request_delay_ms) + random.randint(150, max(250, self.config.jitter_ms))) / 1000.0
            await asyncio.sleep(delay)

        deduped = list(dict.fromkeys(all_targets))
        self._log(
            "INFO",
            f"Multi-engine discovery gathered {len(deduped)} unique target URLs from {self.queries_executed} queries.",
        )
        return deduped[:90]

    async def _query_bing(self, client: httpx.AsyncClient, query: str) -> List[str]:
        """Queries Bing organic results, harvests snippet emails, and extracts destination URLs."""
        targets: List[str] = []
        try:
            headers = self.ua_rotator.get_headers(referer="https://www.bing.com/")
            params = {"q": query, "count": 25, "mkt": "en-US", "setlang": "en"}
            resp = await client.get("https://www.bing.com/search", params=params, headers=headers, timeout=10.0)
            if resp.status_code != 200:
                return targets

            # Harvest emails appearing directly in search result snippets
            snippet_candidates = self.extractor.extract_from_html(
                resp.text, source_url="https://www.bing.com", http_status=200
            )
            await self._emit_validated_candidates(snippet_candidates, "Bing Search Snippet", 200)

            soup = BeautifulSoup(resp.text, "html.parser")
            for a in soup.find_all("a", href=True):
                href = a["href"]
                if "/ck/a?!" in href and "u=" in href:
                    qs = urllib.parse.parse_qs(urllib.parse.urlparse(href).query)
                    if "u" in qs and qs["u"][0].startswith("a1"):
                        raw = qs["u"][0][2:]
                        raw += "=" * (-len(raw) % 4)
                        try:
                            decoded = base64.urlsafe_b64decode(raw).decode(errors="ignore")
                            if decoded.startswith("http") and self._is_safe_target(decoded):
                                targets.append(decoded)
                        except Exception:
                            pass
                elif href.startswith("http") and self._is_safe_target(href):
                    targets.append(href)
        except Exception as e:
            self._log("WARN", f"Bing query notice: {e}")
        return targets

    async def _query_duckduckgo(self, client: httpx.AsyncClient, query: str) -> List[str]:
        """Queries DuckDuckGo HTML endpoint for resilient organic URL & snippet harvesting."""
        targets: List[str] = []
        try:
            headers = self.ua_rotator.get_headers(referer="https://html.duckduckgo.com/")
            resp = await client.post(
                "https://html.duckduckgo.com/html/",
                data={"q": query},
                headers=headers,
                timeout=10.0,
            )
            if resp.status_code != 200:
                return targets

            snippet_candidates = self.extractor.extract_from_html(
                resp.text, source_url="https://html.duckduckgo.com", http_status=200
            )
            await self._emit_validated_candidates(snippet_candidates, "DuckDuckGo Search Snippet", 200)

            soup = BeautifulSoup(resp.text, "html.parser")
            for a in soup.find_all("a", href=True):
                href = a["href"]
                if "uddg=" in href:
                    qs = urllib.parse.parse_qs(urllib.parse.urlparse(href).query)
                    if "uddg" in qs:
                        decoded = urllib.parse.unquote(qs["uddg"][0])
                        if decoded.startswith("http") and self._is_safe_target(decoded):
                            targets.append(decoded)
                elif href.startswith("http") and self._is_safe_target(href):
                    targets.append(href)
        except Exception:
            pass
        return targets

    async def _query_yahoo(self, client: httpx.AsyncClient, query: str) -> List[str]:
        """Queries Yahoo Search as an additional resilient discovery source."""
        targets: List[str] = []
        try:
            headers = self.ua_rotator.get_headers(referer="https://search.yahoo.com/")
            y_resp = await client.get(
                "https://search.yahoo.com/search",
                params={"p": query},
                headers=headers,
                timeout=10.0,
            )
            if y_resp.status_code != 200:
                return targets

            y_soup = BeautifulSoup(y_resp.text, "html.parser")
            for a in y_soup.find_all("a", href=True):
                href = a["href"]
                if "RU=" in href:
                    raw = href.split("RU=")[1].split("/")[0]
                    decoded = urllib.parse.unquote(raw)
                    if decoded.startswith("http") and self._is_safe_target(decoded):
                        targets.append(decoded)
                elif href.startswith("http") and self._is_safe_target(href):
                    targets.append(href)
        except Exception:
            pass
        return targets

    async def _run_bulk_crawl(self, client: httpx.AsyncClient) -> None:
        """Processes a bulk list of seed domains."""
        urls: List[str] = []
        for entry in self.config.target_urls:
            clean = entry.strip()
            if not clean or "example.com" in clean:
                continue
            if not clean.startswith("http://") and not clean.startswith("https://"):
                clean = f"https://{clean}"
            urls.append(clean)

        self._log("INFO", f"Ingested {len(urls)} target seed URLs for batch crawl.")
        await self._crawl_queue(client, urls)

    async def _run_deep_domain_crawl(self, client: httpx.AsyncClient) -> None:
        """Deep crawls single or multiple target websites."""
        valid_targets = [u.strip() for u in self.config.target_urls if u.strip()]
        if not valid_targets:
            self._log("WARN", "No target URLs provided.")
            return

        if any("example.com" in u for u in valid_targets):
            self._log("WARN", "Target contains 'example.com' (a reserved placeholder with no contact information).")

        await self._crawl_queue(client, valid_targets)

    async def _crawl_queue(self, client: httpx.AsyncClient, seed_urls: List[str]) -> None:
        """
        Asynchronous prioritized BFS link queue with deep contact-path probing,
        depth tracking, and ethical concurrency control.
        """
        priority_paths = QueryExpansionEngine.collect_priority_paths(self.config.selected_presets)
        queue: asyncio.Queue[Tuple[str, int, str]] = asyncio.Queue()
        probed_domains: Set[str] = set()

        for u in seed_urls:
            norm = self._normalize_url(u)
            if not norm:
                continue
            parsed = urllib.parse.urlparse(norm)
            domain = parsed.netloc
            await queue.put((norm, 1, domain))

            # Auto-probe high-yield internal contact/team/impressum/partners paths per domain
            if domain and domain not in probed_domains:
                probed_domains.add(domain)
                root = f"{parsed.scheme}://{domain}"
                for sub in priority_paths[:12]:
                    await queue.put((f"{root}{sub}", 2, domain))

        if queue.empty():
            self._log("WARN", "Queue is empty. No valid seed URLs to begin crawl.")
            return

        semaphore = asyncio.Semaphore(self.config.concurrency_limit)
        active_workers = 0

        async def worker() -> None:
            nonlocal active_workers
            while not self._stop_requested:
                await self._pause_event.wait()

                if self.total_leads >= self.config.hard_stop_ceiling:
                    self._log("WARN", f"Hard stop ceiling reached ({self.config.hard_stop_ceiling} leads). Halting.")
                    self._stop_requested = True
                    break

                try:
                    url, depth, root_domain = await asyncio.wait_for(queue.get(), timeout=6.0)
                except asyncio.TimeoutError:
                    if active_workers == 0:
                        break
                    continue

                active_workers += 1
                try:
                    if url in self.visited_urls:
                        continue

                    self.visited_urls.add(url)

                    async with semaphore:
                        child_links = await self._process_single_page(client, url, depth, root_domain)

                        if depth < self.config.max_depth and not self._stop_requested:
                            for child in child_links:
                                if child not in self.visited_urls:
                                    c_parsed = urllib.parse.urlparse(child)
                                    c_dom = c_parsed.netloc
                                    await queue.put((child, depth + 1, c_dom))
                                    # Probe core contact paths on newly discovered external B2B domains
                                    if c_dom and c_dom not in probed_domains and not self._is_same_domain(c_dom, root_domain):
                                        probed_domains.add(c_dom)
                                        c_root = f"{c_parsed.scheme}://{c_dom}"
                                        for c_sub in priority_paths[:7]:
                                            probe_target = f"{c_root}{c_sub}"
                                            if probe_target not in self.visited_urls:
                                                await queue.put((probe_target, depth + 1, c_dom))
                finally:
                    active_workers -= 1
                    queue.task_done()

                delay = (self.config.request_delay_ms + random.randint(0, self.config.jitter_ms)) / 1000.0
                await asyncio.sleep(delay)

        workers = [asyncio.create_task(worker()) for _ in range(self.config.concurrency_limit)]
        await asyncio.gather(*workers, return_exceptions=True)

    async def _process_single_page(
        self,
        client: httpx.AsyncClient,
        url: str,
        depth: int,
        root_domain: str,
    ) -> List[str]:
        """Fetches page, extracts emails, filters/ranks asynchronously, and discovers prioritized links."""
        if self._stop_requested:
            return []

        parsed_url = urllib.parse.urlparse(url)
        host = parsed_url.netloc.lower()
        if any(w in host for w in ("facebook.com", "instagram.com", "twitter.com", "x.com", "tiktok.com")):
            self._log("WARN", f"Skipping {host}: Social networks require login and block HTTP crawlers.")
            return []

        if self.config.respect_robots_txt:
            allowed = await self._check_robots_txt(client, url)
            if not allowed:
                self._log("WARN", f"Skipped (disallowed by robots.txt): {url}")
                return []

        self.total_scanned += 1
        self._update_stats(url)

        headers = self.ua_rotator.get_headers()
        http_status = 0
        html_text = ""

        try:
            response = await client.get(url, headers=headers)
            http_status = response.status_code
            if http_status == 403:
                self._log("WARN", f"[403 Forbidden] Blocked by site WAF: {url}")
                return []
            elif http_status >= 400:
                return []
            content_type = response.headers.get("content-type", "").lower()
            if content_type and "html" not in content_type and "text" not in content_type and "xml" not in content_type:
                return []
            html_text = response.text
        except Exception as e:
            self._log("WARN", f"Request failed for {url}: {e}")
            return []

        raw_candidates = self.extractor.extract_from_html(
            html_content=html_text,
            source_url=url,
            http_status=http_status,
        )
        await self._emit_validated_candidates(raw_candidates, url, http_status)

        discovered_internal: List[str] = []
        if depth < self.config.max_depth:
            discovered_internal = self._extract_links(html_text, url, root_domain)

        return discovered_internal

    def _extract_links(self, html_text: str, base_url: str, root_domain: str) -> List[str]:
        """Extracts internal hyperlinks, strictly prioritizing contact/team/about/partners/impressum pages."""
        priority_links: List[str] = []
        regular_links: List[str] = []
        try:
            soup = BeautifulSoup(html_text, "html.parser")
            for a in soup.find_all("a", href=True):
                href = a["href"].strip()
                if not href or href.startswith(("#", "javascript:", "mailto:", "tel:")):
                    continue
                resolved = urllib.parse.urljoin(base_url, href)
                parsed = urllib.parse.urlparse(resolved)
                if parsed.scheme not in ("http", "https"):
                    continue

                clean_url = f"{parsed.scheme}://{parsed.netloc}{parsed.path}"

                if self.config.follow_internal_only and self.config.mode != CrawlMode.KEYWORD_SEARCH:
                    if not self._is_same_domain(parsed.netloc, root_domain):
                        continue

                if not self._is_safe_target(clean_url):
                    continue

                lower_path = parsed.path.lower()
                anchor_text = a.get_text(strip=True).lower()
                is_priority = any(
                    k in lower_path or k in anchor_text
                    for k in self.PRIORITY_LINK_KEYWORDS
                )
                if is_priority:
                    priority_links.append(clean_url)
                else:
                    regular_links.append(clean_url)
        except Exception:
            pass

        merged = list(dict.fromkeys(priority_links + regular_links))
        return merged[:50]

    def _is_same_domain(self, netloc1: str, netloc2: str) -> bool:
        h1 = netloc1.lower().split(":")[0].replace("www.", "")
        h2 = netloc2.lower().split(":")[0].replace("www.", "")
        return h1 == h2 or h1.endswith("." + h2) or h2.endswith("." + h1)

    async def _check_robots_txt(self, client: httpx.AsyncClient, url: str) -> bool:
        parsed = urllib.parse.urlparse(url)
        root = f"{parsed.scheme}://{parsed.netloc}"

        if root in self.robots_cache:
            return self.robots_cache[root].can_fetch("*", url)

        robots_url = f"{root}/robots.txt"
        rp = RobotFileParser()
        try:
            resp = await client.get(robots_url, headers=self.ua_rotator.get_headers(), timeout=5.0)
            if resp.status_code == 200:
                rp.parse(resp.text.splitlines())
            else:
                rp.allow_all = True
        except Exception:
            rp.allow_all = True

        self.robots_cache[root] = rp
        return rp.can_fetch("*", url)

    def _normalize_url(self, raw_url: str) -> Optional[str]:
        if not raw_url:
            return None
        url = raw_url.strip()
        if not url.startswith("http://") and not url.startswith("https://"):
            url = f"https://{url}"
        parsed = urllib.parse.urlparse(url)
        if not parsed.netloc:
            return None
        return url

    def _is_safe_target(self, url: str) -> bool:
        """Filters out search engines, social walls, and spam domains."""
        try:
            parsed = urllib.parse.urlparse(url)
            host = parsed.netloc.lower()
            if not host:
                return False
            blocked = (
                "bing.com", "microsoft.com", "msn.com", "live.com", "google.com",
                "duckduckgo.com", "yahoo.com", "w3.org", "schema.org",
                "xvideo", "porn", "adult", "sex", "casino", "betting", "warez", "torrent",
                "facebook.com", "instagram.com", "twitter.com", "x.com", "tiktok.com",
            )
            return not any(b in host for b in blocked)
        except Exception:
            return False
