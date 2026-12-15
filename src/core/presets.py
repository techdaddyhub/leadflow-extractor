"""
LeadFlow Intelligence Suite - 11-Vertical B2B Preset Library & Boolean Query Expansion Engine
Provides curated multi-operator boolean matrices, role keywords, domain/path footprints,
and dork query generation across 11 core B2B verticals.
"""

from __future__ import annotations
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Sequence, Tuple

from ..utils.config import EmailTypeFilter, SearchMode


PRESET_CATEGORIES: List[str] = [
    "All Verticals",
    "Wine & Beverage",
    "Logistics & Commerce",
    "Finance & Web3",
]


@dataclass(frozen=True)
class IndustryPreset:
    """Structured B2B vertical preset with boolean matrix, roles, and crawl footprints."""
    id: str
    name: str
    category: str
    icon: str
    yield_badge: str
    description: str
    industry_niche: str
    primary_boolean: str
    boolean_queries: Tuple[str, ...]
    role_keywords: Tuple[str, ...]
    email_prefixes: Tuple[str, ...]
    domain_footprints: Tuple[str, ...]
    priority_paths: Tuple[str, ...]
    seed_domains: Tuple[str, ...] = field(default_factory=tuple)


@dataclass(frozen=True)
class ExpandedQuery:
    """Single expanded search engine query with metadata for logging and telemetry."""
    query: str
    strategy: str
    preset_id: str = "custom"


INDUSTRY_PRESETS: List[IndustryPreset] = [
    # 1. Shipping & Logistics
    IndustryPreset(
        id="shipping_logistics",
        name="Shipping & Logistics",
        category="Logistics & Commerce",
        icon="🚢",
        yield_badge="120+ B2B Leads",
        description="Freight forwarding, 3PL, supply chain, cargo, customs brokers, maritime/air freight, fleet logistics.",
        industry_niche="Shipping & Logistics",
        primary_boolean='("freight forwarding" OR "3PL" OR "customs broker" OR "supply chain" OR "cargo logistics" OR "air freight")',
        boolean_queries=(
            '("freight forwarding" OR "3PL logistics" OR "customs broker") ("sales@" OR "quotes@" OR "operations@") inurl:contact',
            '("maritime freight" OR "air cargo" OR "fleet logistics" OR "supply chain") ("request a quote" OR "business inquiries") inurl:about',
            '("freight forwarder" OR "warehouse distribution" OR "container shipping") ("director" OR "manager" OR "procurement@") inurl:team',
        ),
        role_keywords=("sales@", "operations@", "quotes@", "procurement@", "logistics@", "dispatch@", "director", "manager"),
        email_prefixes=("sales@", "operations@", "quotes@", "logistics@", "procurement@", "info@"),
        domain_footprints=("inurl:contact", "inurl:quote", "inurl:about", "inurl:team", "inurl:services"),
        priority_paths=("/quote", "/request-quote", "/freight", "/services", "/offices", "/locations", "/branches"),
        seed_domains=(
            "https://www.freightnet.com",
            "https://www.jctrans.com",
            "https://www.wcaworld.com",
            "https://www.flexport.com",
            "https://www.expeditors.com",
        ),
    ),
    # 2. Marketing
    IndustryPreset(
        id="marketing",
        name="Marketing",
        category="Logistics & Commerce",
        icon="📣",
        yield_badge="150+ Agency Leads",
        description="Digital agencies, performance marketing, PR firms, SEO/SEM agencies, media buying, brand consultancies.",
        industry_niche="Marketing & Agencies",
        primary_boolean='("digital marketing agency" OR "performance marketing" OR "PR firm" OR "SEO agency" OR "media buying" OR "brand consultancy")',
        boolean_queries=(
            '("digital agency" OR "performance marketing" OR "SEO agency") ("newbusiness@" OR "partnerships@" OR "hello@") inurl:contact',
            '("PR firm" OR "media buying" OR "brand consultancy" OR "creative agency") ("founder" OR "managing director" OR "business inquiries") inurl:team',
            '("growth marketing agency" OR "paid media agency" OR "SEM agency") ("reach out" OR "work with us") inurl:about',
        ),
        role_keywords=("partnerships@", "newbusiness@", "sales@", "press@", "hello@", "founder", "director", "head of growth"),
        email_prefixes=("partnerships@", "sales@", "newbusiness@", "hello@", "press@", "info@"),
        domain_footprints=("inurl:contact", "inurl:team", "inurl:about", "inurl:work-with-us", "inurl:leadership"),
        priority_paths=("/team", "/people", "/agency", "/leadership", "/press", "/new-business", "/partners"),
        seed_domains=(
            "https://clutch.co",
            "https://agencyanalytics.com",
            "https://www.designrush.com",
            "https://www.sortlist.com",
        ),
    ),
    # 3. Bottling Company
    IndustryPreset(
        id="bottling_company",
        name="Bottling Company",
        category="Wine & Beverage",
        icon="🏭",
        yield_badge="90+ Plant Leads",
        description="Beverage bottling plants, contract bottling, packaging facilities, co-packers, PET/glass bottling manufacturers.",
        industry_niche="Beverage Bottling & Co-Packing",
        primary_boolean='("bottling company" OR "contract bottling" OR "beverage co-packer" OR "bottling plant" OR "PET bottling" OR "glass bottling")',
        boolean_queries=(
            '("contract bottling" OR "beverage co-packer" OR "bottling plant") ("sales@" OR "procurement@" OR "inquiries@") inurl:contact',
            '("PET bottling" OR "glass bottling manufacturer" OR "beverage packaging facility") ("production manager" OR "business inquiries" OR "quote") inurl:about',
            '("private label bottling" OR "water bottling company" OR "drink co-packing") ("director" OR "operations@" OR "partnerships@") inurl:team',
        ),
        role_keywords=("sales@", "procurement@", "operations@", "production@", "partnerships@", "plant manager", "director"),
        email_prefixes=("sales@", "procurement@", "operations@", "inquiries@", "info@"),
        domain_footprints=("inurl:contact", "inurl:co-packing", "inurl:services", "inurl:about", "inurl:manufacturing"),
        priority_paths=("/co-packing", "/contract-bottling", "/manufacturing", "/packaging", "/wholesale", "/quote"),
        seed_domains=(
            "https://www.bevnet.com",
            "https://www.packworld.com",
            "https://www.thomasnet.com",
        ),
    ),
    # 4. Wine Factory
    IndustryPreset(
        id="wine_factory",
        name="Wine Factory",
        category="Wine & Beverage",
        icon="🍇",
        yield_badge="110+ Winery Leads",
        description="Wineries, vineyards, wine production facilities, estate cellars, bulk wine producers.",
        industry_niche="Winery & Wine Production",
        primary_boolean='("winery" OR "vineyard estate" OR "wine production" OR "estate cellar" OR "bulk wine producer")',
        boolean_queries=(
            '("winery" OR "vineyard" OR "estate cellar") ("export@" OR "trade@" OR "cellar@" OR "sales@") inurl:contact',
            '("bulk wine producer" OR "wine production facility" OR "private label wine") ("winemaker" OR "export manager" OR "trade inquiries") inurl:trade',
            '("vineyard estate" OR "family winery" OR "wine producer") ("impressum" OR "reach out" OR "business inquiries") inurl:about',
        ),
        role_keywords=("export@", "trade@", "sales@", "cellar@", "winemaker", "estate manager", "director", "owner"),
        email_prefixes=("export@", "trade@", "sales@", "cellar@", "info@", "wine@"),
        domain_footprints=("inurl:contact", "inurl:trade", "inurl:winery", "inurl:about", "inurl:impressum"),
        priority_paths=("/trade", "/export", "/winery", "/vineyard", "/cellar", "/hospitality", "/visit", "/impressum"),
        seed_domains=(
            "https://www.wine-searcher.com",
            "https://www.wineries.com",
            "https://www.worldbulkwinexhibition.com",
        ),
    ),
    # 5. Wine Distributor
    IndustryPreset(
        id="wine_distributor",
        name="Wine Distributor",
        category="Wine & Beverage",
        icon="📦",
        yield_badge="100+ Trade Leads",
        description="Wine importers, wholesale wine & spirits distributors, sommelier supply networks, beverage trade buyers.",
        industry_niche="Wine Import & Wholesale Distribution",
        primary_boolean='("wine distributor" OR "wine importer" OR "wholesale wine" OR "wine and spirits distributor" OR "beverage trade buyer")',
        boolean_queries=(
            '("wine importer" OR "wine distributor" OR "wholesale wine") ("buying@" OR "procurement@" OR "trade@" OR "sales@") inurl:contact',
            '("wine and spirits distributor" OR "fine wine wholesaler" OR "beverage importer") ("portfolio" OR "trade account" OR "buyer") inurl:trade',
            '("wine merchants" OR "sommelier supply" OR "hospitality wine supplier") ("director" OR "purchasing" OR "partnerships@") inurl:team',
        ),
        role_keywords=("buying@", "procurement@", "trade@", "wholesale@", "sales@", "partnerships@", "wine buyer", "director"),
        email_prefixes=("buying@", "trade@", "wholesale@", "sales@", "procurement@", "orders@", "info@"),
        domain_footprints=("inurl:contact", "inurl:trade", "inurl:wholesale", "inurl:portfolio", "inurl:team"),
        priority_paths=("/trade", "/wholesale", "/portfolio", "/importers", "/buyers", "/producers", "/suppliers"),
        seed_domains=(
            "https://www.beveragetradenetwork.com",
            "https://www.usawineratings.com",
            "https://www.londonwinecompetition.com",
        ),
    ),
    # 6. Wine (Retail & Hospitality)
    IndustryPreset(
        id="wine_retail_hospitality",
        name="Wine (Retail & Hospitality)",
        category="Wine & Beverage",
        icon="🍷",
        yield_badge="110+ Hospitality Leads",
        description="Wine bars, specialty wine shops, sommeliers, wine clubs, luxury hospitality wine buyers.",
        industry_niche="Wine Retail, Bars & Hospitality",
        primary_boolean='("wine bar" OR "wine shop" OR "wine merchant" OR "wine club" OR "head sommelier" OR "luxury hospitality wine")',
        boolean_queries=(
            '("wine shop" OR "specialty wine store" OR "wine bar") ("events@" OR "sommelier@" OR "buying@" OR "hello@") inurl:contact',
            '("wine club" OR "fine wine retailer" OR "luxury hotel sommelier") ("head sommelier" OR "beverage director" OR "private events") inurl:about',
            '("tasting room" OR "wine lounge" OR "bottle shop") ("manager" OR "owner" OR "inquiries@") inurl:team',
        ),
        role_keywords=("sommelier@", "buying@", "events@", "hospitality@", "sales@", "beverage director", "owner", "manager"),
        email_prefixes=("sommelier@", "events@", "buying@", "hello@", "sales@", "info@"),
        domain_footprints=("inurl:contact", "inurl:events", "inurl:wine-club", "inurl:about", "inurl:team"),
        priority_paths=("/events", "/private-dining", "/wine-club", "/shop", "/tasting", "/cellar", "/locations"),
        seed_domains=(
            "https://www.decanter.com",
            "https://www.guildsomm.com",
            "https://www.winespectator.com",
        ),
    ),
    # 7. Shopping
    IndustryPreset(
        id="shopping",
        name="Shopping",
        category="Logistics & Commerce",
        icon="🛍️",
        yield_badge="130+ Retail Leads",
        description="Retail chains, brick-and-mortar stores, consumer goods outlets, shopping malls/merchants, wholesale buyers.",
        industry_niche="Retail & Shopping Chains",
        primary_boolean='("retail chain" OR "department store" OR "shopping center" OR "consumer goods retailer" OR "wholesale buyer" OR "merchant")',
        boolean_queries=(
            '("retail store" OR "retail chain" OR "shopping mall") ("buying@" OR "procurement@" OR "leasing@" OR "merchandising@") inurl:contact',
            '("consumer goods" OR "brick and mortar retail" OR "boutique chain") ("wholesale buyer" OR "vendor inquiries" OR "suppliers") inurl:about',
            '("shopping center" OR "retail group" OR "outlet store") ("director" OR "manager" OR "partnerships@") inurl:team',
        ),
        role_keywords=("buying@", "procurement@", "vendors@", "merchandising@", "partnerships@", "leasing@", "buyer", "director"),
        email_prefixes=("buying@", "procurement@", "partnerships@", "sales@", "vendors@", "info@"),
        domain_footprints=("inurl:contact", "inurl:suppliers", "inurl:vendors", "inurl:leasing", "inurl:about"),
        priority_paths=("/suppliers", "/vendors", "/wholesale", "/leasing", "/corporate", "/stores", "/partners"),
        seed_domains=(
            "https://nrf.com",
            "https://www.icsc.com",
            "https://www.retaildive.com",
        ),
    ),
    # 8. E-commerce
    IndustryPreset(
        id="ecommerce",
        name="E-commerce",
        category="Logistics & Commerce",
        icon="🛒",
        yield_badge="160+ DTC Leads",
        description="Shopify/WooCommerce stores, DTC brands, online marketplaces, dropshipping suppliers, digital storefronts.",
        industry_niche="E-commerce & DTC Brands",
        primary_boolean='("powered by shopify" OR "woocommerce" OR "DTC brand" OR "online marketplace" OR "wholesale supplier" OR "dropshipping supplier")',
        boolean_queries=(
            '("shopify" OR "DTC brand" OR "direct to consumer") ("wholesale@" OR "partnerships@" OR "press@" OR "collab@") inurl:contact',
            '("online store" OR "ecommerce brand" OR "dropshipping supplier") ("founder" OR "business inquiries" OR "bulk orders") inurl:about',
            '("online marketplace" OR "digital storefront" OR "retail brand") ("sales@" OR "buying@" OR "hello@") inurl:pages/contact',
        ),
        role_keywords=("partnerships@", "wholesale@", "sales@", "press@", "founder", "head of ecommerce", "manager"),
        email_prefixes=("partnerships@", "wholesale@", "sales@", "press@", "hello@", "support@"),
        domain_footprints=("inurl:pages/contact", "inurl:contact", "inurl:wholesale", "inurl:pages/about", "inurl:press"),
        priority_paths=("/pages/contact", "/pages/contact-us", "/pages/about", "/pages/about-us", "/pages/wholesale", "/wholesale", "/press"),
        seed_domains=(
            "https://www.shopifystores.com",
            "https://www.thingtesting.com",
            "https://www.producthunt.com",
        ),
    ),
    # 9. Investment
    IndustryPreset(
        id="investment",
        name="Investment",
        category="Finance & Web3",
        icon="💼",
        yield_badge="140+ Investor Leads",
        description="Venture capital (VC), angel syndicates, private equity, family offices, seed funds, M&A advisory firms.",
        industry_niche="Venture Capital, PE & Investment",
        primary_boolean='("venture capital" OR "private equity" OR "family office" OR "angel syndicate" OR "seed fund" OR "M&A advisory")',
        boolean_queries=(
            '("venture capital" OR "seed fund" OR "early stage VC") ("pitch@" OR "deals@" OR "invest@" OR "ir@") inurl:contact',
            '("private equity" OR "family office" OR "M&A advisory") ("managing partner" OR "principal" OR "investment team") inurl:team',
            '("angel syndicate" OR "growth equity" OR "capital partners") ("founder" OR "submit deck" OR "business inquiries") inurl:about',
        ),
        role_keywords=("invest@", "deals@", "pitch@", "ir@", "partners@", "managing partner", "principal", "founder"),
        email_prefixes=("invest@", "deals@", "pitch@", "ir@", "partners@", "info@"),
        domain_footprints=("inurl:team", "inurl:contact", "inurl:portfolio", "inurl:investors", "inurl:about"),
        priority_paths=("/team", "/people", "/partners", "/portfolio", "/investors", "/pitch", "/leadership"),
        seed_domains=(
            "https://www.techstars.com",
            "https://www.ycombinator.com",
            "https://www.f6s.com",
            "https://www.openvc.app",
        ),
    ),
    # 10. Financial Institution
    IndustryPreset(
        id="financial_institution",
        name="Financial Institution",
        category="Finance & Web3",
        icon="🏦",
        yield_badge="110+ FinTech Leads",
        description="Commercial banks, microfinance, fintech lenders, asset management, credit unions, payment processors.",
        industry_niche="Banking, FinTech & Asset Management",
        primary_boolean='("commercial bank" OR "microfinance" OR "fintech lender" OR "asset management" OR "credit union" OR "payment processor")',
        boolean_queries=(
            '("asset management" OR "commercial bank" OR "fintech lender") ("ir@" OR "partnerships@" OR "corporate@" OR "sales@") inurl:contact',
            '("payment processor" OR "microfinance institution" OR "credit union") ("business banking" OR "institutional" OR "compliance") inurl:about',
            '("wealth management" OR "lending platform" OR "financial services") ("director" OR "VP" OR "executive team") inurl:leadership',
        ),
        role_keywords=("partnerships@", "ir@", "corporate@", "sales@", "institutional@", "director", "vp", "manager"),
        email_prefixes=("partnerships@", "ir@", "sales@", "corporate@", "press@", "info@"),
        domain_footprints=("inurl:contact", "inurl:leadership", "inurl:investors", "inurl:about", "inurl:partners"),
        priority_paths=("/leadership", "/investors", "/investor-relations", "/institutional", "/corporate", "/partners", "/press"),
        seed_domains=(
            "https://www.finextra.com",
            "https://www.fintechfutures.com",
            "https://www.crunchbase.com",
        ),
    ),
    # 11. Crypto
    IndustryPreset(
        id="crypto",
        name="Crypto",
        category="Finance & Web3",
        icon="₿",
        yield_badge="130+ Web3 Leads",
        description="Web3 startups, crypto exchanges, DeFi protocols, blockchain VCs, token launchpads, OTC desks, custody providers.",
        industry_niche="Crypto, Web3 & Blockchain",
        primary_boolean='("Web3 startup" OR "crypto exchange" OR "DeFi protocol" OR "blockchain VC" OR "token launchpad" OR "OTC desk" OR "crypto custody")',
        boolean_queries=(
            '("Web3" OR "DeFi protocol" OR "crypto exchange") ("partnerships@" OR "listing@" OR "bd@" OR "otc@") inurl:contact',
            '("blockchain VC" OR "crypto fund" OR "token launchpad" OR "digital asset custody") ("founder" OR "business development" OR "invest@") inurl:team',
            '("crypto OTC desk" OR "institutional crypto" OR "Web3 infrastructure") ("press@" OR "grants@" OR "ecosystem@") inurl:about',
        ),
        role_keywords=("partnerships@", "bd@", "listing@", "otc@", "invest@", "press@", "founder", "head of bd"),
        email_prefixes=("partnerships@", "bd@", "listing@", "otc@", "invest@", "press@", "hello@"),
        domain_footprints=("inurl:contact", "inurl:team", "inurl:partners", "inurl:ecosystem", "inurl:about"),
        priority_paths=("/team", "/partners", "/ecosystem", "/institutional", "/otc", "/press", "/grants", "/security"),
        seed_domains=(
            "https://www.coingecko.com",
            "https://defillama.com",
            "https://www.alchemy.com/dapps",
            "https://www.cryptorank.io",
        ),
    ),
]

PRESETS_BY_ID: Dict[str, IndustryPreset] = {p.id: p for p in INDUSTRY_PRESETS}


def get_preset(preset_id: str) -> Optional[IndustryPreset]:
    return PRESETS_BY_ID.get(preset_id)


def get_presets_by_category(category: str) -> List[IndustryPreset]:
    if not category or category == "All Verticals":
        return list(INDUSTRY_PRESETS)
    return [p for p in INDUSTRY_PRESETS if p.category == category]


def compose_preset_selection(preset_ids: Sequence[str]) -> Dict[str, object]:
    """
    Combines one or more selected IndustryPresets into unified UI fields:
    boolean matrix, industry summary, combined role keywords, and priority paths.
    """
    selected = [PRESETS_BY_ID[pid] for pid in preset_ids if pid in PRESETS_BY_ID]
    if not selected:
        return {
            "keywords": "",
            "industry": "",
            "roles": "",
            "priority_paths": [],
            "seed_domains": [],
            "names": [],
        }

    if len(selected) == 1:
        p = selected[0]
        return {
            "keywords": p.primary_boolean,
            "industry": p.industry_niche,
            "roles": ", ".join(p.role_keywords[:6]),
            "priority_paths": list(p.priority_paths),
            "seed_domains": list(p.seed_domains),
            "names": [p.name],
        }

    combined_bool = " OR ".join(p.primary_boolean for p in selected)
    combined_niches = " | ".join(p.name for p in selected)
    roles: List[str] = []
    paths: List[str] = []
    seeds: List[str] = []
    for p in selected:
        for r in p.role_keywords:
            if r not in roles:
                roles.append(r)
        for path in p.priority_paths:
            if path not in paths:
                paths.append(path)
        for seed in p.seed_domains:
            if seed not in seeds:
                seeds.append(seed)

    return {
        "keywords": combined_bool,
        "industry": combined_niches,
        "roles": ", ".join(roles[:10]),
        "priority_paths": paths,
        "seed_domains": seeds,
        "names": [p.name for p in selected],
    }


class QueryExpansionEngine:
    """
    Smart Boolean & Dork Query Expansion Engine.
    Transforms user keywords and/or selected presets + geographic/TLD + email-type filters
    into high-yield search engine queries.
    """

    GLOBAL_PRIORITY_PATHS: Tuple[str, ...] = (
        "/contact",
        "/contact-us",
        "/about",
        "/about-us",
        "/team",
        "/leadership",
        "/impressum",
        "/partners",
        "/press",
    )

    @classmethod
    def build_queries(
        cls,
        search_query: str = "",
        industry_niche: str = "",
        role_query: str = "",
        country_tld: str = "",
        target_city: str = "",
        selected_presets: Optional[Sequence[str]] = None,
        search_mode: SearchMode = SearchMode.DEEP_BOOLEAN,
        email_type_filter: EmailTypeFilter = EmailTypeFilter.ALL,
        max_queries: int = 12,
    ) -> List[ExpandedQuery]:
        """Generates deduplicated, prioritized queries for Simple or Deep Boolean mode."""
        presets = [PRESETS_BY_ID[pid] for pid in (selected_presets or []) if pid in PRESETS_BY_ID]
        geo_suffix = cls._build_geo_clause(country_tld=country_tld, target_city=target_city)

        raw_queries: List[ExpandedQuery] = []
        clean_kw = search_query.strip()
        clean_ind = industry_niche.strip()
        clean_role = role_query.strip()

        # Simple Keyword Mode: fast, lean 2-3 queries
        if search_mode == SearchMode.SIMPLE:
            base_terms = " ".join(part for part in (clean_kw, clean_ind, clean_role) if part).strip()
            if not base_terms and presets:
                base_terms = " OR ".join(p.name for p in presets[:3])
            if base_terms:
                raw_queries.append(
                    ExpandedQuery(
                        query=cls._append_geo(f"{base_terms} contact email", geo_suffix),
                        strategy="simple_contact",
                        preset_id=presets[0].id if presets else "custom",
                    )
                )
                raw_queries.append(
                    ExpandedQuery(
                        query=cls._append_geo(f"{base_terms} about team leadership", geo_suffix),
                        strategy="simple_team",
                        preset_id=presets[0].id if presets else "custom",
                    )
                )
                if email_type_filter == EmailTypeFilter.CORPORATE_ONLY:
                    raw_queries.append(
                        ExpandedQuery(
                            query=cls._append_geo(f'{base_terms} ("sales@" OR "info@" OR "contact@") -gmail.com -yahoo.com', geo_suffix),
                            strategy="simple_corporate",
                            preset_id=presets[0].id if presets else "custom",
                        )
                    )
            return cls._dedupe(raw_queries)[:max_queries]

        # Deep Boolean Dork Expansion Mode
        if presets:
            for preset in presets:
                for idx, tmpl in enumerate(preset.boolean_queries):
                    q = tmpl
                    if email_type_filter == EmailTypeFilter.CORPORATE_ONLY:
                        q = f"{q} -gmail.com -yahoo.com -hotmail.com"
                    raw_queries.append(
                        ExpandedQuery(
                            query=cls._append_geo(q, geo_suffix),
                            strategy=f"preset_dork_{idx + 1}",
                            preset_id=preset.id,
                        )
                    )

                # Add targeted webmail/decision-maker variation when All Emails is enabled
                if email_type_filter == EmailTypeFilter.ALL:
                    webmail_q = (
                        f'{preset.primary_boolean} ("@gmail.com" OR "business inquiries" OR "reach out") '
                        f'("{preset.role_keywords[0]}" OR "{preset.role_keywords[-1]}")'
                    )
                    raw_queries.append(
                        ExpandedQuery(
                            query=cls._append_geo(webmail_q, geo_suffix),
                            strategy="preset_webmail_dork",
                            preset_id=preset.id,
                        )
                    )

        # Also expand custom user keywords if supplied (and distinct from unmodified preset boolean)
        preset_combined = compose_preset_selection([p.id for p in presets])["keywords"] if presets else ""
        if clean_kw and (not presets or clean_kw != preset_combined):
            core_topic = clean_kw
            if clean_ind and clean_ind.lower() not in clean_kw.lower():
                core_topic = f'({clean_kw}) "{clean_ind}"'

            role_clause = cls._build_role_clause(clean_role)
            corp_exclusion = " -gmail.com -yahoo.com -hotmail.com" if email_type_filter == EmailTypeFilter.CORPORATE_ONLY else ""

            raw_queries.extend([
                ExpandedQuery(
                    query=cls._append_geo(
                        f'{core_topic} {role_clause} (inurl:contact OR inurl:about OR inurl:team){corp_exclusion}',
                        geo_suffix,
                    ),
                    strategy="dork_contact_pages",
                ),
                ExpandedQuery(
                    query=cls._append_geo(
                        f'{core_topic} ("sales@" OR "info@" OR "contact@" OR "partnerships@") ("business inquiries" OR "reach out"){corp_exclusion}',
                        geo_suffix,
                    ),
                    strategy="dork_b2b_prefixes",
                ),
                ExpandedQuery(
                    query=cls._append_geo(
                        f'{core_topic} ("founder" OR "director" OR "manager" OR "procurement@") (inurl:team OR inurl:leadership OR inurl:impressum){corp_exclusion}',
                        geo_suffix,
                    ),
                    strategy="dork_executives",
                ),
            ])
            if email_type_filter == EmailTypeFilter.ALL:
                raw_queries.append(
                    ExpandedQuery(
                        query=cls._append_geo(
                            f'{core_topic} ("@gmail.com" OR "@outlook.com" OR "contact@") ("business inquiries" OR "reach out")',
                            geo_suffix,
                        ),
                        strategy="dork_webmail_inquiries",
                    )
                )

        return cls._dedupe(raw_queries)[:max_queries]

    @classmethod
    def collect_priority_paths(cls, selected_presets: Optional[Sequence[str]] = None) -> List[str]:
        """Returns global high-yield contact paths merged with vertical-specific paths."""
        paths: List[str] = list(cls.GLOBAL_PRIORITY_PATHS)
        for pid in (selected_presets or []):
            preset = PRESETS_BY_ID.get(pid)
            if preset:
                for p in preset.priority_paths:
                    if p not in paths:
                        paths.append(p)
        return paths

    @classmethod
    def collect_seed_domains(
        cls,
        selected_presets: Optional[Sequence[str]] = None,
        fallback_query: str = "",
    ) -> List[str]:
        """Returns curated B2B seed domains for selected presets or inferred vertical."""
        seeds: List[str] = []
        for pid in (selected_presets or []):
            preset = PRESETS_BY_ID.get(pid)
            if preset:
                for url in preset.seed_domains:
                    if url not in seeds:
                        seeds.append(url)

        if seeds:
            return seeds

        low_q = fallback_query.lower()
        for preset in INDUSTRY_PRESETS:
            tokens = [preset.name.lower(), preset.industry_niche.lower()] + [
                t.strip('"() ') for t in preset.primary_boolean.lower().split(" or ")
            ]
            if any(tok and len(tok) > 3 and tok in low_q for tok in tokens):
                for url in preset.seed_domains:
                    if url not in seeds:
                        seeds.append(url)
                if len(seeds) >= 8:
                    break

        return seeds

    @staticmethod
    def _build_geo_clause(country_tld: str = "", target_city: str = "") -> str:
        parts: List[str] = []
        city = target_city.strip()
        if city:
            parts.append(f'"{city}"' if " " in city else city)
        tld = country_tld.strip().lstrip(".")
        if tld:
            parts.append(f"site:.{tld}")
        return " ".join(parts)

    @staticmethod
    def _append_geo(query: str, geo_suffix: str) -> str:
        clean = " ".join(query.split())
        if geo_suffix:
            return f"{clean} {geo_suffix}"
        return clean

    @staticmethod
    def _build_role_clause(role_query: str) -> str:
        if not role_query:
            return '("sales@" OR "partnerships@" OR "info@" OR "contact@")'
        tokens = [t.strip() for t in role_query.replace(";", ",").split(",") if t.strip()]
        if not tokens:
            return '("sales@" OR "info@" OR "contact@")'
        quoted = [f'"{t}"' for t in tokens[:5]]
        return f"({' OR '.join(quoted)})"

    @staticmethod
    def _dedupe(queries: List[ExpandedQuery]) -> List[ExpandedQuery]:
        seen = set()
        result: List[ExpandedQuery] = []
        for q in queries:
            key = q.query.lower()
            if key not in seen:
                seen.add(key)
                result.append(q)
        return result
