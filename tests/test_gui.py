"""
Headless/Offscreen GUI verification for PyQt6 MainWindow, 11-Vertical Presets,
Multi-Select Boolean Matrix, Tier Filtering, and Live Telemetry KPIs.
"""

import os
import sys
from pathlib import Path

# Set offscreen platform for automated test runs
os.environ["QT_QPA_PLATFORM"] = "offscreen"

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR))

from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import QTimer
from src.app.main_window import MainWindow
from src.utils.config import DEFAULT_COLUMNS, EmailQualityTier, EmailTypeFilter, SearchMode


def test_ui():
    print("--> Initializing QApplication (offscreen mode)...")
    app = QApplication(sys.argv)

    print("--> Instantiating MainWindow...")
    window = MainWindow()

    # Verify initial components
    assert window.windowTitle() == "LeadFlow Email Extractor & Intelligence Suite"
    assert window.tab_widget.count() == 5
    assert window.table.columnCount() == len(DEFAULT_COLUMNS)
    assert window.table.rowCount() == 0
    assert window.combo_industry_vertical.count() == 12, (
        f"Expected Custom + 11 industry verticals, found {window.combo_industry_vertical.count()}"
    )

    print("--> Testing 11-vertical dropdown selection & search mode controls...")
    # Index 1 is Shipping & Logistics by default
    assert window.combo_industry_vertical.currentData() == "shipping_logistics"
    assert "freight forwarding" in window.edit_keywords.toPlainText().lower()

    # Select Wine Distributor (index 5) and Crypto (index 11) via dropdown
    wine_idx = window.combo_industry_vertical.findData("wine_distributor")
    assert wine_idx > 0
    window.combo_industry_vertical.setCurrentIndex(wine_idx)
    assert "wine distributor" in window.edit_keywords.toPlainText().lower()

    crypto_idx = window.combo_industry_vertical.findData("crypto")
    assert crypto_idx > 0
    window.combo_industry_vertical.setCurrentIndex(crypto_idx)
    assert "web3" in window.edit_keywords.toPlainText().lower()

    # Combine with City, Country TLD, and Corporate Only filter
    window.edit_city.setText("London")
    window.combo_email_type.setCurrentIndex(0)  # Corporate Domains Only
    cfg = window._compile_current_config()
    assert cfg.target_city == "London"
    assert cfg.search_mode == SearchMode.DEEP_BOOLEAN
    assert cfg.email_type_filter == EmailTypeFilter.CORPORATE_ONLY
    assert cfg.selected_presets == ["crypto"]
    print("    Industry vertical dropdown and targeting filters compiled cleanly.")

    print("--> Simulating receiving Tier 1 and Tier 3 leads...")
    lead_tier1 = {
        "email": "alex.mercer@innovate.co.uk",
        "quality_tier": EmailQualityTier.TIER_1.value,
        "extracted_name": "Alex Mercer",
        "domain": "innovate.co.uk",
        "role": "Founders / C-Level",
        "country_tld": "United Kingdom",
        "mx_verified": "Valid",
        "confidence_score": 95,
        "source_url": "https://innovate.co.uk/team",
        "http_status": 200,
        "timestamp": "2026-12-15 12:30:00",
        "is_corporate": True,
    }
    lead_tier3 = {
        "email": "wine.buyer@gmail.com",
        "quality_tier": EmailQualityTier.TIER_3.value,
        "extracted_name": "Wine Buyer",
        "domain": "gmail.com",
        "role": "Procurement / Buying",
        "country_tld": "Global (.com)",
        "mx_verified": "Valid",
        "confidence_score": 80,
        "source_url": "https://winedirectory.example/buyers",
        "http_status": 200,
        "timestamp": "2026-12-15 12:31:00",
        "is_corporate": False,
    }
    window._handle_lead_found(lead_tier1)
    window._handle_lead_found(lead_tier3)

    assert window.table.rowCount() == 2
    assert window.table.item(0, 0).text() == "alex.mercer@innovate.co.uk"
    assert window.table.item(0, 1).text() == EmailQualityTier.TIER_1.value
    assert window.table.item(1, 1).text() == EmailQualityTier.TIER_3.value

    # Verify Tier filter hides Tier 3 when Tier 1 Only is selected
    window.combo_tier_filter.setCurrentIndex(1)  # Tier 1 Only
    assert not window.table.isRowHidden(0)
    assert window.table.isRowHidden(1)
    window.combo_tier_filter.setCurrentIndex(0)  # Reset to All
    print("    Quality-tiered rows and live tier filter verified cleanly.")

    print("--> Simulating real-time telemetry progress update...")
    window._handle_progress_update({
        "leads_count": 2,
        "scanned_count": 12,
        "queries_executed": 4,
        "queries_total": 10,
        "corporate_count": 1,
        "webmail_count": 1,
        "rate": 24.0,
        "current_url": "https://innovate.co.uk/contact",
    })
    assert window.card_leads.value_label.text() == "2"
    assert window.card_queries.value_label.text() == "4 / 10"
    assert window.card_scanned.value_label.text() == "12"
    assert window.card_corp_ratio.value_label.text() == "50% (1/1)"
    assert window.card_rate.value_label.text() == "24.0 / min"
    print("    KPI metrics and reactive state updated cleanly.")

    print("--> Simulating intelligence summary generation...")
    window._update_intelligence_summary()
    summary_text = window.txt_summary.toPlainText()
    assert "EMAIL QUALITY TIER DISTRIBUTION" in summary_text
    assert "Tier 1 (High Value)" in summary_text
    assert "Corporate vs. Free Webmail" in summary_text
    print("    Intelligence report generated cleanly.")

    print("--> Verifying resource paths and QSS formatting...")
    from src.app.styles import get_dark_theme_qss
    from src.utils.config import get_resource_path
    qss = get_dark_theme_qss()
    assert get_resource_path("assets", "icon.ico").exists()
    assert 'image: url("' in qss
    assert "ExpansionPreview" in qss
    print("    Resource paths and QSS styles verified cleanly.")

    # Schedule clean exit
    QTimer.singleShot(500, app.quit)
    app.exec()
    window.close()
    print("\n==========================================")
    print("  GUI HEADLESS LAUNCH VERIFIED CLEANLY!   ")
    print("==========================================")


if __name__ == "__main__":
    test_ui()
