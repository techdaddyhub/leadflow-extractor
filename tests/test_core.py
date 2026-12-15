"""
Unit test verification for LeadFlow core pipeline, 11-vertical preset library,
boolean/dork query expansion, schema/obfuscation extraction, and quality tiering.
"""

import asyncio
import sys
import shutil
from pathlib import Path

# Add project root to path
ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR))

from src.core.extractor import EmailExtractor
from src.core.filter import LeadFilter
from src.core.exporter import LeadExporter
from src.core.presets import (
    INDUSTRY_PRESETS,
    QueryExpansionEngine,
    compose_preset_selection,
)
from src.utils.config import (
    CrawlConfig,
    EmailQualityTier,
    EmailTypeFilter,
    SearchMode,
)


def test_presets_and_query_expansion():
    print("--> 1. Testing 11-Vertical Preset Library & Boolean Expansion...")
    assert len(INDUSTRY_PRESETS) == 11, f"Expected 11 presets, got {len(INDUSTRY_PRESETS)}"

    expected_names = {
        "Shipping & Logistics",
        "Marketing",
        "Bottling Company",
        "Wine Factory",
        "Wine Distributor",
        "Wine (Retail & Hospitality)",
        "Shopping",
        "E-commerce",
        "Investment",
        "Financial Institution",
        "Crypto",
    }
    actual_names = {p.name for p in INDUSTRY_PRESETS}
    assert actual_names == expected_names, f"Preset mismatch: {actual_names ^ expected_names}"

    # Verify each preset has multi-operator boolean matrix, role keywords, and footprints
    for preset in INDUSTRY_PRESETS:
        assert "OR" in preset.primary_boolean, f"{preset.name} missing OR operator"
        assert len(preset.boolean_queries) >= 3, f"{preset.name} needs >=3 boolean query templates"
        assert len(preset.role_keywords) >= 5, f"{preset.name} needs targeted role keywords"
        assert len(preset.domain_footprints) >= 3, f"{preset.name} needs domain footprints"

    # Multi-select composition
    composed = compose_preset_selection(["wine_factory", "wine_distributor"])
    assert "winery" in str(composed["keywords"]).lower()
    assert "wine distributor" in str(composed["keywords"]).lower()
    assert len(composed["names"]) == 2

    # Deep Boolean Dork expansion with Country TLD + City + Corporate Only
    deep_queries = QueryExpansionEngine.build_queries(
        selected_presets=["shipping_logistics", "crypto"],
        country_tld="co.uk",
        target_city="London",
        search_mode=SearchMode.DEEP_BOOLEAN,
        email_type_filter=EmailTypeFilter.CORPORATE_ONLY,
    )
    assert len(deep_queries) >= 6
    assert all("site:.co.uk" in q.query for q in deep_queries)
    assert all("London" in q.query for q in deep_queries)
    assert all("-gmail.com" in q.query for q in deep_queries)

    # Simple Keyword mode produces compact query set
    simple_queries = QueryExpansionEngine.build_queries(
        search_query="wine importer",
        country_tld="fr",
        target_city="Bordeaux",
        search_mode=SearchMode.SIMPLE,
        email_type_filter=EmailTypeFilter.ALL,
    )
    assert 1 <= len(simple_queries) <= 3
    assert all("site:.fr" in q.query and "Bordeaux" in q.query for q in simple_queries)

    # Priority paths include global contact pages + preset-specific paths
    paths = QueryExpansionEngine.collect_priority_paths(["wine_distributor", "ecommerce"])
    for req in ("/contact", "/contact-us", "/about", "/team", "/leadership", "/impressum", "/partners", "/wholesale", "/pages/contact"):
        assert req in paths, f"Missing priority path: {req}"

    print(f"    Verified all 11 verticals, multi-select composition, and {len(deep_queries)} deep boolean queries.")


def test_extractor_quality_tiers_and_exporter():
    print("\n--> 2. Testing Extractor (mailto, JSON-LD, footer, Cloudflare cfemail, obfuscation)...")
    extractor = EmailExtractor(enable_obfuscation=True)

    # Encode "partnerships@bordeauxtrade.fr" with Cloudflare XOR key 0x2a
    key = 0x2A
    cf_email = "partnerships@bordeauxtrade.fr"
    cf_hex = f"{key:02x}" + "".join(f"{ord(c) ^ key:02x}" for c in cf_email)

    sample_html = f"""
    <html>
    <head>
      <script type="application/ld+json">
      {{
        "@context": "https://schema.org",
        "@type": "Organization",
        "name": "Acme Logistics",
        "contactPoint": {{
          "@type": "ContactPoint",
          "contactType": "Procurement",
          "email": "procurement@acmelogistics.co.uk"
        }}
      }}
      </script>
    </head>
    <body>
      <h1>Contact Acme Enterprise</h1>
      <p>Founder & CEO: <a href="mailto:sarah.connor@acme.co.uk?subject=Hello">Sarah Connor</a></p>
      <p>Sales Inquiries: sales@acme.co.uk</p>
      <p>Hidden Team: press [at] acme [dot] com</p>
      <p>Cloudflare Protected: <span data-cfemail="{cf_hex}">[email protected]</span></p>
      <footer>
        <p>General Inquiries: info@acme.co.uk</p>
        <p>Independent Buyer: buyer.wine@gmail.com</p>
      </footer>
      <p>Junk: logo@2x.png, test@example.com, noreply@acme.com, fake@mailinator.com, user@sentry.io</p>
    </body>
    </html>
    """

    results = extractor.extract_from_html(sample_html, "https://acme.co.uk")
    extracted_emails = {r[0] for r in results}
    assert "procurement@acmelogistics.co.uk" in extracted_emails, "JSON-LD email not extracted"
    assert "partnerships@bordeauxtrade.fr" in extracted_emails, "Cloudflare cfemail not decoded"
    assert "sarah.connor@acme.co.uk" in extracted_emails
    assert "press@acme.com" in extracted_emails
    assert "info@acme.co.uk" in extracted_emails
    assert "buyer.wine@gmail.com" in extracted_emails
    print(f"    Extracted {len(results)} raw candidates across all extractors.")

    print("\n--> 3. Testing Filter Pipeline, Disposable Blocking & Quality Tiering...")
    cfg = CrawlConfig(email_type_filter=EmailTypeFilter.ALL)
    filter_engine = LeadFilter(cfg)
    filtered = []

    async def _run_async_filter():
        for email, name, conf in results:
            res = await filter_engine.process_lead_async(email, name, "https://acme.co.uk", 200, conf)
            if res:
                filtered.append(res)
                print(
                    f"    [ACCEPTED] {res.email} | Tier: {res.quality_tier} | "
                    f"Role: {res.role} | Country: {res.country_tld} | Conf: {res.confidence_score}%"
                )
            else:
                print(f"    [REJECTED] {email}")

    asyncio.run(_run_async_filter())

    by_email = {r.email: r for r in filtered}

    # Verify junk, honeypot, and disposable domains were rejected
    for bad in ("logo@2x.png", "test@example.com", "noreply@acme.com", "fake@mailinator.com", "user@sentry.io"):
        assert bad not in by_email, f"Junk email should have been rejected: {bad}"

    # Verify Tier 1 (High Value)
    assert by_email["sarah.connor@acme.co.uk"].quality_tier == EmailQualityTier.TIER_1.value
    assert by_email["sales@acme.co.uk"].quality_tier == EmailQualityTier.TIER_1.value
    assert by_email["procurement@acmelogistics.co.uk"].quality_tier == EmailQualityTier.TIER_1.value
    assert by_email["partnerships@bordeauxtrade.fr"].quality_tier == EmailQualityTier.TIER_1.value
    assert by_email["press@acme.com"].quality_tier == EmailQualityTier.TIER_1.value

    # Verify Tier 2 (General Business)
    assert by_email["info@acme.co.uk"].quality_tier == EmailQualityTier.TIER_2.value
    assert by_email["info@acme.co.uk"].is_corporate is True

    # Verify Tier 3 (Webmail)
    assert by_email["buyer.wine@gmail.com"].quality_tier == EmailQualityTier.TIER_3.value
    assert by_email["buyer.wine@gmail.com"].is_corporate is False

    # Verify Corporate Domains Only filter blocks webmail
    corp_filter = LeadFilter(CrawlConfig(email_type_filter=EmailTypeFilter.CORPORATE_ONLY))
    assert corp_filter.process_lead("buyer.wine@gmail.com", "", "https://acme.co.uk") is None
    assert corp_filter.process_lead("sales@acme.co.uk", "", "https://acme.co.uk") is not None

    print(f"\n--> 4. Filter & Tiering verified: {len(filtered)} valid leads ranked cleanly.")

    print("\n--> 5. Testing Exporter (CSV, Excel XLSX, JSON)...")
    tmp_dir = ROOT_DIR / "test_exports"
    tmp_dir.mkdir(exist_ok=True)

    sample_leads = [
        {
            "email": r.email,
            "quality_tier": r.quality_tier,
            "extracted_name": r.extracted_name,
            "domain": r.domain,
            "role": r.role,
            "country_tld": r.country_tld,
            "mx_verified": r.mx_verified,
            "confidence_score": r.confidence_score,
            "source_url": "https://acme.co.uk",
            "http_status": 200,
            "timestamp": "2026-12-15 12:00:00",
            "is_corporate": r.is_corporate,
        }
        for r in filtered
    ]

    csv_file = LeadExporter.to_csv(sample_leads, tmp_dir / "test.csv")
    xlsx_file = LeadExporter.to_excel(sample_leads, tmp_dir / "test.xlsx")
    json_file = LeadExporter.to_json(sample_leads, tmp_dir / "test.json")

    assert Path(csv_file).exists() and Path(csv_file).stat().st_size > 0
    assert Path(xlsx_file).exists() and Path(xlsx_file).stat().st_size > 0
    assert Path(xlsx_file).suffix == ".xlsx", f"Expected .xlsx export, got {xlsx_file}"
    assert Path(json_file).exists() and Path(json_file).stat().st_size > 0

    import openpyxl
    wb = openpyxl.load_workbook(xlsx_file)
    ws = wb.active
    assert ws.cell(row=1, column=1).value == "Email"
    assert ws.cell(row=1, column=2).value == "Quality Tier"
    assert ws.cell(row=1, column=7).value == "MX Status"
    assert ws.max_row == len(sample_leads) + 1
    wb.close()

    shutil.rmtree(tmp_dir, ignore_errors=True)
    print("    Exporter verification PASSED.")


if __name__ == "__main__":
    test_presets_and_query_expansion()
    test_extractor_quality_tiers_and_exporter()
    print("\n==========================================")
    print("  ALL CORE ENGINE TESTS PASSED CLEANLY!   ")
    print("==========================================")
