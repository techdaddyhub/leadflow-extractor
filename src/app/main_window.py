"""
LeadFlow Email Extractor & Intelligence Suite - Main Application Window
Full-featured PyQt6 desktop interface with reactive state management,
multithreading, live table rendering, and enterprise export capabilities.
"""

from __future__ import annotations
import os
import sys
import webbrowser
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

from PyQt6.QtCore import Qt, QUrl
from PyQt6.QtGui import QColor, QFont, QIcon, QAction
from PyQt6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QFileDialog,
    QFrame,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMenu,
    QMessageBox,
    QPlainTextEdit,
    QProgressBar,
    QPushButton,
    QRadioButton,
    QScrollArea,
    QSlider,
    QSpinBox,
    QSplitter,
    QStatusBar,
    QTableWidget,
    QTableWidgetItem,
    QTabWidget,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from ..core.exporter import LeadExporter
from ..core.presets import (
    INDUSTRY_PRESETS,
    PRESET_CATEGORIES,
    QueryExpansionEngine,
    compose_preset_selection,
)
from ..utils.config import (
    AppConfig,
    COMMON_COUNTRY_TLDS,
    CrawlConfig,
    CrawlMode,
    DEFAULT_COLUMNS,
    EmailQualityTier,
    EmailTypeFilter,
    ROLE_PATTERNS,
    SearchMode,
    get_resource_path,
)
from .styles import DARK_THEME_QSS
from .workers import CrawlWorker


class MainWindow(QMainWindow):
    """Primary application window for LeadFlow Suite."""

    def __init__(self):
        super().__init__()
        self.setWindowTitle("LeadFlow Email Extractor & Intelligence Suite")
        self.resize(1280, 840)
        self.setMinimumSize(1040, 680)

        self.config: CrawlConfig = AppConfig.load_config()
        self.worker: Optional[CrawlWorker] = None
        self.leads_data: List[Dict[str, Any]] = []
        self.selected_preset_ids: List[str] = []
        self.preset_buttons: Dict[str, QPushButton] = {}
        self.category_buttons: Dict[str, QPushButton] = {}
        self._active_preset_category: str = "All Verticals"

        # Load Icon if present
        icon_path = get_resource_path("assets", "icon.ico")
        if icon_path.exists():
            self.setWindowIcon(QIcon(str(icon_path)))

        self._init_ui()
        self.setStyleSheet(DARK_THEME_QSS)
        self._log("INFO", "LeadFlow Engine initialized. System ready for extraction.")

    def _init_ui(self) -> None:
        """Constructs layout hierarchy."""
        main_widget = QWidget()
        self.setCentralWidget(main_widget)
        root_layout = QVBoxLayout(main_widget)
        root_layout.setContentsMargins(16, 14, 16, 12)
        root_layout.setSpacing(12)

        # 1. Top Header & Metrics Dashboard
        root_layout.addWidget(self._create_header_section())
        root_layout.addWidget(self._create_metrics_dashboard())

        # 2. Main Tabbed Workspace
        self.tab_widget = QTabWidget()
        self.tab_widget.addTab(self._create_target_tab(), "🎯 Target Discovery & Crawl")
        self.tab_widget.addTab(self._create_grid_tab(), "📋 Live Leads Grid")
        self.tab_widget.addTab(self._create_pipeline_tab(), "⚙️ AI & Smart Filters")
        self.tab_widget.addTab(self._create_export_tab(), "📤 Export & Intelligence")
        self.tab_widget.addTab(self._create_logs_tab(), "💻 Activity Console")
        root_layout.addWidget(self.tab_widget, stretch=1)

        # 3. Global Control Bar & Progress
        root_layout.addWidget(self._create_control_panel())

        # 4. Status Bar
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.status_label = QLabel("Ready")
        self.status_bar.addWidget(self.status_label)
        self.current_url_label = QLabel("")
        self.current_url_label.setStyleSheet("color: #64748b; font-size: 11px;")
        self.status_bar.addPermanentWidget(self.current_url_label)

    # ---------------------------------------------------------
    # UI Component Builders
    # ---------------------------------------------------------
    def _create_header_section(self) -> QWidget:
        container = QWidget()
        layout = QHBoxLayout(container)
        layout.setContentsMargins(0, 0, 0, 0)

        # Title & Subtitle
        v_title = QVBoxLayout()
        v_title.setSpacing(2)
        title = QLabel("LEADFLOW EMAIL EXTRACTOR & INTELLIGENCE SUITE")
        title.setObjectName("AppTitle")
        subtitle = QLabel("High-Throughput Multithreaded Public Contact Extraction • RFC 5322 Engine")
        subtitle.setObjectName("AppSubtitle")
        v_title.addWidget(title)
        v_title.addWidget(subtitle)
        layout.addLayout(v_title)

        layout.addStretch()

        # Engine Badge
        self.engine_status_badge = QLabel("STATUS: IDLE")
        self.engine_status_badge.setStyleSheet(
            "background-color: #1e293b; color: #94a3b8; padding: 6px 14px; border-radius: 6px; font-weight: 700; font-size: 11px;"
        )
        layout.addWidget(self.engine_status_badge)

        return container

    def _create_metrics_dashboard(self) -> QWidget:
        container = QWidget()
        layout = QHBoxLayout(container)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(10)

        # Metric 1: Validated Leads Found
        self.card_leads = self._build_kpi_card("VALIDATED EMAILS", "0", "#10b981")
        # Metric 2: Queries Executed
        self.card_queries = self._build_kpi_card("QUERIES EXECUTED", "0", "#a78bfa")
        # Metric 3: Pages Crawled
        self.card_scanned = self._build_kpi_card("PAGES CRAWLED", "0", "#38bdf8")
        # Metric 4: Corporate vs Free Webmail Ratio
        self.card_corp_ratio = self._build_kpi_card("CORP VS WEBMAIL", "0% Corp (0/0)", "#22d3ee")
        # Metric 5: Extraction Rate
        self.card_rate = self._build_kpi_card("EXTRACTION RATE", "0.0 / min", "#6366f1")
        # Metric 6: Avg Confidence
        self.card_conf = self._build_kpi_card("AVG CONFIDENCE", "0%", "#f59e0b")

        layout.addWidget(self.card_leads)
        layout.addWidget(self.card_queries)
        layout.addWidget(self.card_scanned)
        layout.addWidget(self.card_corp_ratio)
        layout.addWidget(self.card_rate)
        layout.addWidget(self.card_conf)

        return container

    def _build_kpi_card(self, title_text: str, default_val: str, accent_color: str) -> QFrame:
        card = QFrame()
        card.setObjectName("MetricCard")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(14, 10, 14, 10)
        layout.setSpacing(4)

        t_lbl = QLabel(title_text)
        t_lbl.setObjectName("CardTitle")

        v_lbl = QLabel(default_val)
        v_lbl.setObjectName("CardValue")
        v_lbl.setStyleSheet(f"color: {accent_color};")

        layout.addWidget(t_lbl)
        layout.addWidget(v_lbl)
        card.value_label = v_lbl  # Store ref
        return card

    def _create_control_panel(self) -> QWidget:
        container = QFrame()
        container.setObjectName("PanelCard")
        layout = QVBoxLayout(container)
        layout.setContentsMargins(12, 10, 12, 10)
        layout.setSpacing(8)

        # Progress bar
        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        self.progress_bar.setFormat("Progress: 0 / 500 Leads (0%)")
        layout.addWidget(self.progress_bar)

        # Buttons row
        btn_row = QHBoxLayout()
        btn_row.setSpacing(10)

        self.btn_start = QPushButton("▶  Start Extraction")
        self.btn_start.setObjectName("PrimaryBtn")
        self.btn_start.clicked.connect(self._start_crawl)

        self.btn_view_leads = QPushButton("📊  View Live Leads (0)")
        self.btn_view_leads.setObjectName("AccentBtn")
        self.btn_view_leads.clicked.connect(lambda: self.tab_widget.setCurrentIndex(1))

        self.btn_pause = QPushButton("⏸  Pause")
        self.btn_pause.setObjectName("WarningBtn")
        self.btn_pause.setEnabled(False)
        self.btn_pause.clicked.connect(self._toggle_pause)

        self.btn_stop = QPushButton("⏹  Stop")
        self.btn_stop.setObjectName("DangerBtn")
        self.btn_stop.setEnabled(False)
        self.btn_stop.clicked.connect(self._stop_crawl)

        self.btn_clear = QPushButton("🗑  Clear Records")
        self.btn_clear.clicked.connect(self._clear_records)

        btn_row.addWidget(self.btn_start, stretch=2)
        btn_row.addWidget(self.btn_view_leads, stretch=2)
        btn_row.addWidget(self.btn_pause, stretch=1)
        btn_row.addWidget(self.btn_stop, stretch=1)
        btn_row.addWidget(self.btn_clear, stretch=1)

        layout.addLayout(btn_row)
        return container

    # ---------------------------------------------------------
    # TAB 1: Target Discovery & Setup
    # ---------------------------------------------------------
    def _create_target_tab(self) -> QWidget:
        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(14)

        # Mode Selection
        mode_box = QGroupBox("Target Input Mode")
        mode_layout = QHBoxLayout(mode_box)
        self.radio_search = QRadioButton("Keyword & Query Search Engine Discovery (11 B2B Presets)")
        self.radio_domain = QRadioButton("Domain / Website Deep Crawl")
        self.radio_bulk = QRadioButton("Bulk Domain List (File / Text)")
        self.radio_search.setChecked(True)

        self.radio_search.toggled.connect(self._on_mode_changed)
        self.radio_domain.toggled.connect(self._on_mode_changed)
        self.radio_bulk.toggled.connect(self._on_mode_changed)

        mode_layout.addWidget(self.radio_search)
        mode_layout.addWidget(self.radio_domain)
        mode_layout.addWidget(self.radio_bulk)
        layout.addWidget(mode_box)

        # Stacked / Dynamic Input Area
        self.input_card = QFrame()
        self.input_card.setObjectName("PanelCard")
        self.card_layout = QVBoxLayout(self.input_card)

        # --- Sub-panel 1: Domain Crawl ---
        self.panel_domain = QWidget()
        v_dom = QVBoxLayout(self.panel_domain)
        v_dom.setContentsMargins(4, 4, 4, 4)
        v_dom.setSpacing(8)

        # Header & Guidance
        lbl_dom_title = QLabel("🎯 TARGET WEBSITES TO CRAWL & EXTRACT LEADS FROM:")
        lbl_dom_title.setObjectName("TargetSectionHeader")
        lbl_dom_help = QLabel("Enter websites below (one URL per line). Or load a quick B2B sample list:")
        lbl_dom_help.setObjectName("TargetSectionHelp")
        v_dom.addWidget(lbl_dom_title)
        v_dom.addWidget(lbl_dom_help)

        # 1-Click Samples Toolbar
        sample_row = QHBoxLayout()
        sample_row.setSpacing(8)

        btn_sample_logistics = QPushButton("🚢 Sample: Shipping & Logistics")
        btn_sample_logistics.setObjectName("PresetBtn")
        btn_sample_logistics.setToolTip("Load public logistics and freight directory websites")
        btn_sample_logistics.clicked.connect(lambda: self.txt_domain_targets.setPlainText(
            "https://www.freightnet.com\nhttps://www.wcaworld.com\nhttps://www.flexport.com"
        ))

        btn_sample_wine = QPushButton("🍷 Sample: Wineries & Trade")
        btn_sample_wine.setObjectName("PresetBtn")
        btn_sample_wine.setToolTip("Load public wine trade and winery directory websites")
        btn_sample_wine.clicked.connect(lambda: self.txt_domain_targets.setPlainText(
            "https://www.beveragetradenetwork.com\nhttps://www.wineries.com\nhttps://www.decanter.com"
        ))

        btn_sample_agency = QPushButton("📣 Sample: Marketing & VC")
        btn_sample_agency.setObjectName("PresetBtn")
        btn_sample_agency.setToolTip("Load marketing agency and startup investor directories")
        btn_sample_agency.clicked.connect(lambda: self.txt_domain_targets.setPlainText(
            "https://clutch.co\nhttps://agencyanalytics.com\nhttps://www.techstars.com"
        ))

        btn_clear_targets = QPushButton("🧹 Clear Box")
        btn_clear_targets.setObjectName("ClearBtn")
        btn_clear_targets.clicked.connect(lambda: self.txt_domain_targets.clear())

        sample_row.addWidget(btn_sample_logistics)
        sample_row.addWidget(btn_sample_wine)
        sample_row.addWidget(btn_sample_agency)
        sample_row.addWidget(btn_clear_targets)
        sample_row.addStretch()
        v_dom.addLayout(sample_row)

        # Main High-Contrast Visible Input Box
        self.txt_domain_targets = QTextEdit()
        self.txt_domain_targets.setObjectName("TargetInputBox")
        self.txt_domain_targets.setPlaceholderText(
            "Enter target websites (one per line). Examples:\n"
            "https://www.freightnet.com\n"
            "https://clutch.co\n"
            "https://www.beveragetradenetwork.com"
        )
        self.txt_domain_targets.setPlainText(
            "https://www.freightnet.com\nhttps://clutch.co\nhttps://www.beveragetradenetwork.com"
        )
        self.txt_domain_targets.setMinimumHeight(130)
        v_dom.addWidget(self.txt_domain_targets)

        # Crawl Options row
        dom_options = QHBoxLayout()
        dom_options.setSpacing(14)
        dom_options.addWidget(QLabel("Crawl Depth:"))
        self.spin_depth = QSpinBox()
        self.spin_depth.setRange(1, 3)
        self.spin_depth.setValue(2)
        dom_options.addWidget(self.spin_depth)

        self.chk_internal_only = QCheckBox("Restrict boundary to internal domain links only")
        self.chk_internal_only.setChecked(True)
        dom_options.addWidget(self.chk_internal_only)

        dom_options.addStretch()

        btn_jump_leads = QPushButton("📊 View Results Table ➔")
        btn_jump_leads.setObjectName("PresetBtn")
        btn_jump_leads.clicked.connect(lambda: self.tab_widget.setCurrentIndex(1))
        dom_options.addWidget(btn_jump_leads)

        v_dom.addLayout(dom_options)

        # --- Sub-panel 2: Upgraded Keyword Search Engine & 11-Vertical Preset Library ---
        self.panel_search = QWidget()
        v_search_root = QVBoxLayout(self.panel_search)
        v_search_root.setContentsMargins(6, 6, 6, 6)
        v_search_root.setSpacing(12)

        # Header + Search Mode + Email Type bar
        header_row = QHBoxLayout()
        header_row.setSpacing(10)
        lbl_s_title = QLabel("🔍 B2B KEYWORD SEARCH ENGINE & 11-VERTICAL 1-CLICK PRESETS")
        lbl_s_title.setObjectName("TargetSectionHeader")
        header_row.addWidget(lbl_s_title)
        header_row.addStretch()

        self.lbl_preset_selection = QLabel("0 presets selected (click cards to multi-select)")
        self.lbl_preset_selection.setStyleSheet("color: #38bdf8; font-weight: 600; font-size: 12px;")
        header_row.addWidget(self.lbl_preset_selection)
        v_search_root.addLayout(header_row)

        # Preset Category Tabs + Preset Search + Clear
        cat_toolbar = QHBoxLayout()
        cat_toolbar.setSpacing(8)
        for cat in PRESET_CATEGORIES:
            btn_cat = QPushButton(cat)
            btn_cat.setObjectName("CategoryTabBtn")
            btn_cat.setCheckable(True)
            btn_cat.setChecked(cat == "All Verticals")
            btn_cat.clicked.connect(lambda checked, c=cat: self._select_preset_category(c))
            self.category_buttons[cat] = btn_cat
            cat_toolbar.addWidget(btn_cat)

        cat_toolbar.addStretch()

        self.edit_preset_search = QLineEdit()
        self.edit_preset_search.setPlaceholderText("Filter 11 verticals...")
        self.edit_preset_search.setMaximumWidth(210)
        self.edit_preset_search.setMinimumHeight(30)
        self.edit_preset_search.textChanged.connect(self._filter_preset_cards)
        cat_toolbar.addWidget(self.edit_preset_search)

        btn_clear_presets = QPushButton("Clear Selection")
        btn_clear_presets.setObjectName("ClearBtn")
        btn_clear_presets.clicked.connect(self._clear_preset_selection)
        cat_toolbar.addWidget(btn_clear_presets)
        v_search_root.addLayout(cat_toolbar)

        # 11-Vertical Multi-Select Preset Grid
        self.preset_grid_widget = QWidget()
        self.preset_grid_layout = QGridLayout(self.preset_grid_widget)
        self.preset_grid_layout.setContentsMargins(0, 2, 0, 2)
        self.preset_grid_layout.setSpacing(8)

        for idx, preset in enumerate(INDUSTRY_PRESETS):
            btn = QPushButton(f"{preset.icon}  {preset.name}\n     {preset.yield_badge}")
            btn.setObjectName("VerticalPresetCard")
            btn.setCheckable(True)
            btn.setToolTip(
                f"{preset.name} ({preset.category})\n"
                f"Sub-niches: {preset.description}\n"
                f"Target roles: {', '.join(preset.role_keywords[:6])}\n"
                f"Footprints: {', '.join(preset.domain_footprints[:4])}"
            )
            btn.clicked.connect(lambda checked, pid=preset.id: self._on_preset_card_toggled(pid, checked))
            self.preset_buttons[preset.id] = btn
            self.preset_grid_layout.addWidget(btn, idx // 3, idx % 3)

        v_search_root.addWidget(self.preset_grid_widget)

        # Search Matrix & Targeting Grid
        v_search = QGridLayout()
        v_search.setVerticalSpacing(10)
        v_search.setHorizontalSpacing(14)

        lbl_mode = QLabel("Search Mode:")
        lbl_mode.setStyleSheet("font-weight: 600; color: #cbd5e1;")
        v_search.addWidget(lbl_mode, 0, 0)
        self.combo_search_mode = QComboBox()
        self.combo_search_mode.setMinimumHeight(34)
        self.combo_search_mode.addItem("⚡ Deep Boolean Dork Expansion (Recommended)", SearchMode.DEEP_BOOLEAN)
        self.combo_search_mode.addItem("🔎 Simple Keyword Search (Fast Broad Scan)", SearchMode.SIMPLE)
        self.combo_search_mode.currentIndexChanged.connect(self._refresh_query_expansion_preview)
        v_search.addWidget(self.combo_search_mode, 0, 1)

        lbl_etype = QLabel("Email Type Filter:")
        lbl_etype.setStyleSheet("font-weight: 600; color: #cbd5e1;")
        v_search.addWidget(lbl_etype, 0, 2)
        self.combo_email_type = QComboBox()
        self.combo_email_type.setMinimumHeight(34)
        self.combo_email_type.addItem("🏢 Corporate Domains Only (Tier 1 & 2)", EmailTypeFilter.CORPORATE_ONLY)
        self.combo_email_type.addItem("🌐 All Emails (Corporate + Free Webmail)", EmailTypeFilter.ALL)
        self.combo_email_type.setCurrentIndex(1)
        self.combo_email_type.currentIndexChanged.connect(self._refresh_query_expansion_preview)
        v_search.addWidget(self.combo_email_type, 0, 3)

        lbl_kw = QLabel("Boolean Matrix / Keywords:")
        lbl_kw.setStyleSheet("font-weight: 600; color: #cbd5e1;")
        v_search.addWidget(lbl_kw, 1, 0)
        self.edit_keywords = QTextEdit()
        self.edit_keywords.setObjectName("TargetInputBox")
        self.edit_keywords.setPlaceholderText(
            'Click any vertical preset above or enter custom keywords / boolean operators, e.g. ("freight forwarding" OR "3PL")'
        )
        self.edit_keywords.setFixedHeight(64)
        self.edit_keywords.textChanged.connect(self._refresh_query_expansion_preview)
        v_search.addWidget(self.edit_keywords, 1, 1, 1, 3)

        lbl_ind = QLabel("Industry / Niche:")
        lbl_ind.setStyleSheet("font-weight: 600; color: #cbd5e1;")
        v_search.addWidget(lbl_ind, 2, 0)
        self.edit_industry = QLineEdit()
        self.edit_industry.setObjectName("TargetInputBox")
        self.edit_industry.setPlaceholderText("e.g. Shipping & Logistics, Wine Import, Venture Capital")
        self.edit_industry.setMinimumHeight(34)
        self.edit_industry.textChanged.connect(self._refresh_query_expansion_preview)
        v_search.addWidget(self.edit_industry, 2, 1)

        lbl_role = QLabel("Target Role Keywords:")
        lbl_role.setStyleSheet("font-weight: 600; color: #cbd5e1;")
        v_search.addWidget(lbl_role, 2, 2)
        self.edit_role_query = QLineEdit()
        self.edit_role_query.setObjectName("TargetInputBox")
        self.edit_role_query.setPlaceholderText("e.g. sales@, procurement@, partnerships@, founder, director")
        self.edit_role_query.setMinimumHeight(34)
        self.edit_role_query.textChanged.connect(self._refresh_query_expansion_preview)
        v_search.addWidget(self.edit_role_query, 2, 3)

        lbl_ctry = QLabel("Country / TLD Filter:")
        lbl_ctry.setStyleSheet("font-weight: 600; color: #cbd5e1;")
        v_search.addWidget(lbl_ctry, 3, 0)
        self.combo_country = QComboBox()
        self.combo_country.setMinimumHeight(34)
        for label, val in COMMON_COUNTRY_TLDS.items():
            self.combo_country.addItem(label, val)
        self.combo_country.currentIndexChanged.connect(self._refresh_query_expansion_preview)
        v_search.addWidget(self.combo_country, 3, 1)

        lbl_city = QLabel("Target City / Region:")
        lbl_city.setStyleSheet("font-weight: 600; color: #cbd5e1;")
        v_search.addWidget(lbl_city, 3, 2)
        self.edit_city = QLineEdit()
        self.edit_city.setObjectName("TargetInputBox")
        self.edit_city.setPlaceholderText("Optional: e.g. London, Lagos, Bordeaux, Napa, New York")
        self.edit_city.setMinimumHeight(34)
        self.edit_city.textChanged.connect(self._refresh_query_expansion_preview)
        v_search.addWidget(self.edit_city, 3, 3)

        v_search_root.addLayout(v_search)

        # Live Query Expansion Preview Banner
        self.lbl_query_preview = QLabel("⚡ Select a preset or enter keywords to preview expanded boolean queries...")
        self.lbl_query_preview.setObjectName("ExpansionPreview")
        self.lbl_query_preview.setWordWrap(True)
        v_search_root.addWidget(self.lbl_query_preview)

        # --- Sub-panel 3: Bulk Domain List ---
        self.panel_bulk = QWidget()
        v_bulk = QVBoxLayout(self.panel_bulk)
        v_bulk.setContentsMargins(4, 4, 4, 4)
        v_bulk.setSpacing(8)

        lbl_b_title = QLabel("📁 BULK DOMAIN LIST IMPORT & CRAWL:")
        lbl_b_title.setObjectName("TargetSectionHeader")
        v_bulk.addWidget(lbl_b_title)

        bulk_btn_row = QHBoxLayout()
        self.btn_import_file = QPushButton("📁 Import Domain TXT / CSV File...")
        self.btn_import_file.clicked.connect(self._import_bulk_file)
        self.lbl_bulk_count = QLabel("0 domains loaded")
        self.lbl_bulk_count.setStyleSheet("color: #818cf8; font-weight: 600;")
        bulk_btn_row.addWidget(self.btn_import_file)
        bulk_btn_row.addWidget(self.lbl_bulk_count)
        bulk_btn_row.addStretch()
        v_bulk.addLayout(bulk_btn_row)

        self.txt_bulk_domains = QTextEdit()
        self.txt_bulk_domains.setObjectName("TargetInputBox")
        self.txt_bulk_domains.setPlaceholderText("Paste domain list here or use import button above...\nfreightnet.com\nbeveragetradenetwork.com\nclutch.co")
        self.txt_bulk_domains.setMinimumHeight(130)
        v_bulk.addWidget(self.txt_bulk_domains)

        self.card_layout.addWidget(self.panel_search)
        self.card_layout.addWidget(self.panel_domain)
        self.card_layout.addWidget(self.panel_bulk)
        self.panel_domain.setVisible(False)
        self.panel_bulk.setVisible(False)

        # Pre-select the first B2B vertical so boolean matrix and preview are immediately actionable
        self._toggle_preset("shipping_logistics", True)

        layout.addWidget(self.input_card)

        # Extraction Capacity & Limits
        limits_box = QGroupBox("Extraction Capacity & Batch Stops")
        limits_layout = QHBoxLayout(limits_box)

        limits_layout.addWidget(QLabel("Target Batch Limit:"))
        self.spin_batch_target = QSpinBox()
        self.spin_batch_target.setRange(10, 5000)
        self.spin_batch_target.setValue(500)
        self.spin_batch_target.setSingleStep(100)
        self.spin_batch_target.setMinimumHeight(36)
        self.spin_batch_target.setMinimumWidth(110)
        limits_layout.addWidget(self.spin_batch_target)

        limits_layout.addSpacing(20)

        limits_layout.addWidget(QLabel("Hard Stop Ceiling (Max 5,000):"))
        self.spin_ceiling = QSpinBox()
        self.spin_ceiling.setRange(50, 5000)
        self.spin_ceiling.setValue(5000)
        self.spin_ceiling.setSingleStep(500)
        self.spin_ceiling.setMinimumHeight(36)
        self.spin_ceiling.setMinimumWidth(110)
        limits_layout.addWidget(self.spin_ceiling)

        limits_layout.addStretch()
        layout.addWidget(limits_box)

        layout.addStretch()

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setWidget(tab)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setStyleSheet("QScrollArea { background: transparent; border: none; }")
        return scroll

    def _on_mode_changed(self) -> None:
        self.panel_domain.setVisible(self.radio_domain.isChecked())
        self.panel_search.setVisible(self.radio_search.isChecked())
        self.panel_bulk.setVisible(self.radio_bulk.isChecked())

    def _import_bulk_file(self) -> None:
        file_path, _ = QFileDialog.getOpenFileName(
            self, "Import Domain List", "", "Text & CSV Files (*.txt *.csv);;All Files (*.*)"
        )
        if not file_path:
            return

        try:
            domains: List[str] = []
            with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                for line in f:
                    entry = line.strip().strip(",")
                    if entry and not entry.startswith("#") and "." in entry:
                        domains.append(entry)

            self.txt_bulk_domains.setPlainText("\n".join(domains))
            self.lbl_bulk_count.setText(f"{len(domains)} domains loaded from file")
            self._log("SUCCESS", f"Loaded {len(domains)} domains from {os.path.basename(file_path)}")
        except Exception as e:
            QMessageBox.critical(self, "Import Error", f"Failed to read file: {e}")

    # ---------------------------------------------------------
    # TAB 2: Live Leads Grid
    # ---------------------------------------------------------
    def _create_grid_tab(self) -> QWidget:
        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(10)

        # Navigation & Quick Filter Bar
        filter_bar = QHBoxLayout()
        filter_bar.setSpacing(10)

        btn_back_setup = QPushButton("◀ Back to Target Setup")
        btn_back_setup.setObjectName("PresetBtn")
        btn_back_setup.clicked.connect(lambda: self.tab_widget.setCurrentIndex(0))
        filter_bar.addWidget(btn_back_setup)

        filter_bar.addSpacing(10)
        filter_bar.addWidget(QLabel("🔍 Filter Results:"))
        self.edit_table_filter = QLineEdit()
        self.edit_table_filter.setObjectName("TargetInputBox")
        self.edit_table_filter.setPlaceholderText("Filter by email, tier, domain, role, or country...")
        self.edit_table_filter.textChanged.connect(lambda _: self._apply_table_filter())
        filter_bar.addWidget(self.edit_table_filter, stretch=2)

        self.combo_tier_filter = QComboBox()
        self.combo_tier_filter.setMinimumHeight(34)
        self.combo_tier_filter.addItem("All Quality Tiers", "ALL")
        self.combo_tier_filter.addItem("Tier 1 (High Value Only)", EmailQualityTier.TIER_1.value)
        self.combo_tier_filter.addItem("Corporate Only (Tier 1 & 2)", "CORPORATE")
        self.combo_tier_filter.addItem("Tier 2 (General Business)", EmailQualityTier.TIER_2.value)
        self.combo_tier_filter.addItem("Tier 3 (Webmail)", EmailQualityTier.TIER_3.value)
        self.combo_tier_filter.currentIndexChanged.connect(lambda _: self._apply_table_filter())
        filter_bar.addWidget(self.combo_tier_filter)

        self.lbl_record_count = QLabel("Showing 0 leads")
        self.lbl_record_count.setStyleSheet("color: #38bdf8; font-weight: 700; font-size: 13px;")
        filter_bar.addWidget(self.lbl_record_count)

        btn_quick_csv = QPushButton("📄 Quick CSV Export")
        btn_quick_csv.setObjectName("AccentBtn")
        btn_quick_csv.clicked.connect(self._export_csv)
        filter_bar.addWidget(btn_quick_csv)

        layout.addLayout(filter_bar)

        # Table Widget
        self.table = QTableWidget()
        self.table.setColumnCount(len(DEFAULT_COLUMNS))
        self.table.setHorizontalHeaderLabels(DEFAULT_COLUMNS)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.setAlternatingRowColors(True)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.table.customContextMenuRequested.connect(self._show_table_context_menu)
        self.table.doubleClicked.connect(self._on_table_double_click)

        # Set specific default widths (11 columns)
        self.table.setColumnWidth(0, 210)  # Email
        self.table.setColumnWidth(1, 165)  # Quality Tier
        self.table.setColumnWidth(2, 130)  # Extracted Name
        self.table.setColumnWidth(3, 140)  # Domain
        self.table.setColumnWidth(4, 135)  # Role
        self.table.setColumnWidth(5, 115)  # Country/TLD
        self.table.setColumnWidth(6, 90)   # MX Status
        self.table.setColumnWidth(7, 95)   # Confidence
        self.table.setColumnWidth(8, 190)  # Source URL
        self.table.setColumnWidth(9, 80)   # HTTP Status
        self.table.setColumnWidth(10, 135) # Timestamp

        layout.addWidget(self.table)
        return tab

    def _show_table_context_menu(self, pos) -> None:
        menu = QMenu(self)
        action_copy_email = QAction("📋 Copy Email Address", self)
        action_copy_row = QAction("📄 Copy Full Record", self)
        action_open_url = QAction("🌐 Open Source URL in Browser", self)
        action_delete = QAction("🗑 Delete Selected Row", self)

        row = self.table.currentRow()
        if row < 0:
            return

        action_copy_email.triggered.connect(lambda: self._copy_table_cell(row, 0))
        action_copy_row.triggered.connect(lambda: self._copy_table_row(row))
        action_open_url.triggered.connect(lambda: self._open_source_url(row))
        action_delete.triggered.connect(lambda: self._delete_table_row(row))

        menu.addAction(action_copy_email)
        menu.addAction(action_copy_row)
        menu.addAction(action_open_url)
        menu.addSeparator()
        menu.addAction(action_delete)
        menu.exec(self.table.viewport().mapToGlobal(pos))

    def _copy_table_cell(self, row: int, col: int) -> None:
        item = self.table.item(row, col)
        if item:
            QApplication.clipboard().setText(item.text())
            self._log("INFO", f"Copied to clipboard: {item.text()}")

    def _copy_table_row(self, row: int) -> None:
        vals = [self.table.item(row, c).text() if self.table.item(row, c) else "" for c in range(self.table.columnCount())]
        QApplication.clipboard().setText("\t".join(vals))
        self._log("INFO", "Copied full row to clipboard.")

    def _open_source_url(self, row: int) -> None:
        item = self.table.item(row, 8)
        if item and item.text().startswith("http"):
            webbrowser.open(item.text())

    def _delete_table_row(self, row: int) -> None:
        if 0 <= row < len(self.leads_data):
            self.leads_data.pop(row)
        self.table.removeRow(row)
        self._update_record_count_label()

    def _on_table_double_click(self, index) -> None:
        self._copy_table_cell(index.row(), 0)

    def _apply_table_filter(self, text: Optional[str] = None) -> None:
        query = (text if text is not None else self.edit_table_filter.text()).strip().lower()
        tier_filter = self.combo_tier_filter.currentData() if hasattr(self, "combo_tier_filter") else "ALL"
        visible_count = 0

        for r in range(self.table.rowCount()):
            tier_item = self.table.item(r, 1)
            tier_text = tier_item.text() if tier_item else ""

            tier_match = True
            if tier_filter == "CORPORATE":
                tier_match = tier_text in (EmailQualityTier.TIER_1.value, EmailQualityTier.TIER_2.value)
            elif tier_filter and tier_filter != "ALL":
                tier_match = tier_text == tier_filter

            text_match = True
            if query:
                text_match = False
                for c in range(self.table.columnCount()):
                    item = self.table.item(r, c)
                    if item and query in item.text().lower():
                        text_match = True
                        break

            match = tier_match and text_match
            self.table.setRowHidden(r, not match)
            if match:
                visible_count += 1
        self.lbl_record_count.setText(f"Showing {visible_count} of {self.table.rowCount()} leads")

    def _update_record_count_label(self) -> None:
        self.lbl_record_count.setText(f"Showing {self.table.rowCount()} leads")

    # ---------------------------------------------------------
    # TAB 3: AI & Smart Filters
    # ---------------------------------------------------------
    def _create_pipeline_tab(self) -> QWidget:
        content = QWidget()
        layout = QVBoxLayout(content)
        layout.setContentsMargins(18, 18, 18, 18)
        layout.setSpacing(16)

        # Smart Extraction Filters
        filter_box = QGroupBox("Extraction & Cleaning Filters")
        v_filter = QVBoxLayout(filter_box)
        v_filter.setContentsMargins(14, 18, 14, 14)
        v_filter.setSpacing(12)

        self.chk_dedup = QCheckBox("In-Memory Deduplication: Prevent duplicate emails during crawl")
        self.chk_dedup.setChecked(True)
        self.chk_dedup.setMinimumHeight(28)
        v_filter.addWidget(self.chk_dedup)

        self.chk_garbage = QCheckBox("Garbage & Honeypot Filtering: Strip media assets (.png, .webp), dummy emails, and honeypots")
        self.chk_garbage.setChecked(True)
        self.chk_garbage.setMinimumHeight(28)
        v_filter.addWidget(self.chk_garbage)

        self.chk_obfuscation = QCheckBox("Obfuscation Unmasking: Decode patterns like 'user [at] domain [dot] com' and entities")
        self.chk_obfuscation.setChecked(True)
        self.chk_obfuscation.setMinimumHeight(28)
        v_filter.addWidget(self.chk_obfuscation)

        self.chk_mx = QCheckBox("Async Domain MX Record Validation: Non-blocking DNS lookup to filter dead domains before export")
        self.chk_mx.setChecked(False)
        self.chk_mx.setMinimumHeight(28)
        v_filter.addWidget(self.chk_mx)

        layout.addWidget(filter_box)

        # Role Matcher Preferences
        roles_box = QGroupBox("Executive & Corporate Role Matcher")
        v_roles = QGridLayout(roles_box)
        v_roles.setContentsMargins(14, 18, 14, 14)
        v_roles.setVerticalSpacing(10)
        v_roles.setHorizontalSpacing(16)
        self.role_checkboxes: Dict[str, QCheckBox] = {}
        row, col = 0, 0
        for role_name in ROLE_PATTERNS.keys():
            cb = QCheckBox(f"{role_name}")
            cb.setChecked(True)
            cb.setMinimumHeight(28)
            self.role_checkboxes[role_name] = cb
            v_roles.addWidget(cb, row, col)
            col += 1
            if col > 1:
                col = 0
                row += 1

        layout.addWidget(roles_box)

        # Ethical & Operational Safeguards
        safe_box = QGroupBox("Ethical & Operational Safeguards")
        v_safe = QGridLayout(safe_box)
        v_safe.setContentsMargins(14, 18, 14, 14)
        v_safe.setVerticalSpacing(14)
        v_safe.setHorizontalSpacing(16)

        self.chk_robots = QCheckBox("Respect robots.txt: Comply with site crawl restrictions (Uncheck to bypass site crawl blocks)")
        self.chk_robots.setChecked(False)
        self.chk_robots.setMinimumHeight(28)
        v_safe.addWidget(self.chk_robots, 0, 0, 1, 2)

        lbl_delay = QLabel("Request Delay Jitter (ms):")
        lbl_delay.setStyleSheet("font-weight: 600; color: #cbd5e1;")
        v_safe.addWidget(lbl_delay, 1, 0)

        delay_layout = QHBoxLayout()
        delay_layout.setSpacing(10)
        self.spin_delay = QSpinBox()
        self.spin_delay.setRange(100, 3000)
        self.spin_delay.setValue(400)
        self.spin_delay.setSingleStep(50)
        self.spin_delay.setMinimumHeight(36)
        self.spin_delay.setMinimumWidth(110)
        delay_layout.addWidget(self.spin_delay)
        delay_layout.addWidget(QLabel("ms base  +"))

        self.spin_jitter = QSpinBox()
        self.spin_jitter.setRange(0, 1000)
        self.spin_jitter.setValue(200)
        self.spin_jitter.setSingleStep(50)
        self.spin_jitter.setMinimumHeight(36)
        self.spin_jitter.setMinimumWidth(110)
        delay_layout.addWidget(self.spin_jitter)
        delay_layout.addWidget(QLabel("ms random jitter"))
        delay_layout.addStretch()
        v_safe.addLayout(delay_layout, 1, 1)

        lbl_ua = QLabel("User-Agent Rotation:")
        lbl_ua.setStyleSheet("font-weight: 600; color: #cbd5e1;")
        v_safe.addWidget(lbl_ua, 2, 0)
        self.combo_ua = QComboBox()
        self.combo_ua.setMinimumHeight(36)
        self.combo_ua.addItems([
            "Rotating (Modern Browsers)",
            "Chrome Only (Windows/Mac)",
            "Firefox Only",
            "Edge Only",
        ])
        v_safe.addWidget(self.combo_ua, 2, 1)

        lbl_conc = QLabel("Worker Concurrency Limit:")
        lbl_conc.setStyleSheet("font-weight: 600; color: #cbd5e1;")
        v_safe.addWidget(lbl_conc, 3, 0)
        self.spin_concurrency = QSpinBox()
        self.spin_concurrency.setRange(1, 20)
        self.spin_concurrency.setValue(8)
        self.spin_concurrency.setMinimumHeight(36)
        self.spin_concurrency.setMinimumWidth(110)
        v_safe.addWidget(self.spin_concurrency, 3, 1)

        layout.addWidget(safe_box)
        layout.addStretch()

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setWidget(content)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setStyleSheet("QScrollArea { background: transparent; border: none; }")
        return scroll

    # ---------------------------------------------------------
    # TAB 4: Export & Intelligence
    # ---------------------------------------------------------
    def _create_export_tab(self) -> QWidget:
        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(14)

        export_box = QGroupBox("One-Click Data Export")
        v_exp = QVBoxLayout(export_box)
        v_exp.setSpacing(12)

        btn_row = QHBoxLayout()
        btn_row.setSpacing(12)

        btn_csv = QPushButton("📄 Export to CSV (.csv)")
        btn_csv.setObjectName("AccentBtn")
        btn_csv.clicked.connect(self._export_csv)

        btn_xlsx = QPushButton("📊 Export to Excel (.xlsx)")
        btn_xlsx.setObjectName("PrimaryBtn")
        btn_xlsx.clicked.connect(self._export_excel)

        btn_json = QPushButton("⚙️ Export to JSON (.json)")
        btn_json.clicked.connect(self._export_json)

        btn_copy_all = QPushButton("📋 Copy All Emails to Clipboard")
        btn_copy_all.clicked.connect(self._copy_all_emails)

        btn_row.addWidget(btn_csv)
        btn_row.addWidget(btn_xlsx)
        btn_row.addWidget(btn_json)
        btn_row.addWidget(btn_copy_all)

        v_exp.addLayout(btn_row)
        layout.addWidget(export_box)

        # Intelligence Summary Card
        summary_box = QGroupBox("Harvested Intelligence Summary")
        v_sum = QVBoxLayout(summary_box)
        self.txt_summary = QTextEdit()
        self.txt_summary.setReadOnly(True)
        self.txt_summary.setPlaceholderText("Extraction statistics and role distribution will populate here after crawling...")
        v_sum.addWidget(self.txt_summary)

        layout.addWidget(summary_box)
        return tab

    def _export_csv(self) -> None:
        if not self.leads_data:
            QMessageBox.information(self, "No Data", "No leads to export.")
            return

        file_path, _ = QFileDialog.getSaveFileName(
            self, "Save Leads as CSV", f"LeadFlow_Export_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv", "CSV Files (*.csv)"
        )
        if file_path:
            try:
                res = LeadExporter.to_csv(self.leads_data, file_path)
                self._log("SUCCESS", f"Exported {len(self.leads_data)} records to CSV: {res}")
                QMessageBox.information(self, "Export Complete", f"Successfully exported {len(self.leads_data)} records to CSV!\n\n{res}")
            except Exception as e:
                QMessageBox.critical(self, "Export Failed", f"Error exporting CSV: {e}")

    def _export_excel(self) -> None:
        if not self.leads_data:
            QMessageBox.information(self, "No Data", "No leads to export.")
            return

        file_path, _ = QFileDialog.getSaveFileName(
            self, "Save Leads as Excel Workbook", f"LeadFlow_Export_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx", "Excel Files (*.xlsx)"
        )
        if file_path:
            try:
                res = LeadExporter.to_excel(self.leads_data, file_path)
                self._log("SUCCESS", f"Exported {len(self.leads_data)} records to Excel: {res}")
                QMessageBox.information(self, "Export Complete", f"Successfully exported {len(self.leads_data)} records to Excel!\n\n{res}")
            except Exception as e:
                QMessageBox.critical(self, "Export Failed", f"Error exporting Excel: {e}")

    def _export_json(self) -> None:
        if not self.leads_data:
            QMessageBox.information(self, "No Data", "No leads to export.")
            return

        file_path, _ = QFileDialog.getSaveFileName(
            self, "Save Leads as JSON", f"LeadFlow_Export_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json", "JSON Files (*.json)"
        )
        if file_path:
            try:
                res = LeadExporter.to_json(self.leads_data, file_path)
                self._log("SUCCESS", f"Exported {len(self.leads_data)} records to JSON: {res}")
                QMessageBox.information(self, "Export Complete", f"Successfully exported {len(self.leads_data)} records to JSON!\n\n{res}")
            except Exception as e:
                QMessageBox.critical(self, "Export Failed", f"Error exporting JSON: {e}")

    def _copy_all_emails(self) -> None:
        if not self.leads_data:
            QMessageBox.information(self, "No Data", "No leads available.")
            return

        emails = [r["email"] for r in self.leads_data if "email" in r]
        unique_emails = list(dict.fromkeys(emails))
        QApplication.clipboard().setText("\n".join(unique_emails))
        self._log("SUCCESS", f"Copied {len(unique_emails)} unique email addresses to clipboard.")
        QMessageBox.information(self, "Clipboard", f"Copied {len(unique_emails)} email addresses to clipboard!")

    def _update_intelligence_summary(self) -> None:
        total = len(self.leads_data)
        if total == 0:
            self.txt_summary.setPlainText("No data available.")
            return

        roles: Dict[str, int] = {}
        countries: Dict[str, int] = {}
        domains: Dict[str, int] = {}
        tiers: Dict[str, int] = {}
        corp_count = 0
        webmail_count = 0
        mx_valid_count = 0

        for lead in self.leads_data:
            r = lead.get("role", "Unknown")
            roles[r] = roles.get(r, 0) + 1

            c = lead.get("country_tld", "Unknown")
            countries[c] = countries.get(c, 0) + 1

            d = lead.get("domain", "Unknown")
            domains[d] = domains.get(d, 0) + 1

            t = lead.get("quality_tier", EmailQualityTier.TIER_2.value)
            tiers[t] = tiers.get(t, 0) + 1

            if lead.get("is_corporate", t != EmailQualityTier.TIER_3.value):
                corp_count += 1
            else:
                webmail_count += 1

            if lead.get("mx_verified") == "Valid":
                mx_valid_count += 1

        corp_pct = (corp_count / total) * 100
        lines = [
            "=== LEADFLOW HARVEST INTELLIGENCE REPORT ===",
            f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
            f"Total Validated Leads: {total}",
            f"Unique Domains Harvested: {len(domains)}",
            f"Corporate vs. Free Webmail: {corp_count} Corporate ({corp_pct:.1f}%) / {webmail_count} Webmail ({100 - corp_pct:.1f}%)",
            f"MX DNS Verified Leads: {mx_valid_count} / {total}",
            "",
            "--- EMAIL QUALITY TIER DISTRIBUTION ---",
        ]
        for tier_label, count in sorted(tiers.items(), key=lambda x: x[0]):
            pct = (count / total) * 100
            lines.append(f"  • {tier_label}: {count} ({pct:.1f}%)")

        lines.append("")
        lines.append("--- ROLE DISTRIBUTION ---")
        for role, count in sorted(roles.items(), key=lambda x: x[1], reverse=True):
            pct = (count / total) * 100
            lines.append(f"  • {role}: {count} ({pct:.1f}%)")

        lines.append("")
        lines.append("--- TOP DOMAIN SOURCES ---")
        for dom, count in sorted(domains.items(), key=lambda x: x[1], reverse=True)[:10]:
            lines.append(f"  • {dom}: {count} leads")

        lines.append("")
        lines.append("--- GEOGRAPHIC / TLD DISTRIBUTION ---")
        for ctry, count in sorted(countries.items(), key=lambda x: x[1], reverse=True)[:8]:
            pct = (count / total) * 100
            lines.append(f"  • {ctry}: {count} ({pct:.1f}%)")

        self.txt_summary.setPlainText("\n".join(lines))

    # ---------------------------------------------------------
    # TAB 5: Activity Console
    # ---------------------------------------------------------
    def _create_logs_tab(self) -> QWidget:
        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(8)

        top_row = QHBoxLayout()
        top_row.addWidget(QLabel("Live System Output & Diagnostics:"))
        top_row.addStretch()

        btn_clear_log = QPushButton("Clear Console")
        btn_clear_log.clicked.connect(lambda: self.console.clear())
        top_row.addWidget(btn_clear_log)

        layout.addLayout(top_row)

        self.console = QPlainTextEdit()
        self.console.setObjectName("LogConsole")
        self.console.setReadOnly(True)
        layout.addWidget(self.console)

        return tab

    def _log(self, level: str, message: str) -> None:
        now = datetime.now().strftime("%H:%M:%S")
        prefix = f"[{now}] [{level}]"
        self.console.appendPlainText(f"{prefix} {message}")
        # Scroll to bottom
        self.console.verticalScrollBar().setValue(self.console.verticalScrollBar().maximum())

    # ---------------------------------------------------------
    # 11-Vertical Preset Library Handlers
    # ---------------------------------------------------------
    def _select_preset_category(self, category: str) -> None:
        self._active_preset_category = category
        for cat_name, btn in self.category_buttons.items():
            btn.setChecked(cat_name == category)
        self._filter_preset_cards()

    def _filter_preset_cards(self) -> None:
        search_txt = self.edit_preset_search.text().strip().lower()
        for preset in INDUSTRY_PRESETS:
            btn = self.preset_buttons.get(preset.id)
            if not btn:
                continue
            cat_match = self._active_preset_category == "All Verticals" or preset.category == self._active_preset_category
            text_match = (
                not search_txt
                or search_txt in preset.name.lower()
                or search_txt in preset.description.lower()
                or search_txt in preset.category.lower()
            )
            btn.setVisible(cat_match and text_match)

    def _toggle_preset(self, preset_id: str, checked: bool) -> None:
        btn = self.preset_buttons.get(preset_id)
        if btn and btn.isChecked() != checked:
            btn.setChecked(checked)
        self._on_preset_card_toggled(preset_id, checked)

    def _on_preset_card_toggled(self, preset_id: str, checked: bool) -> None:
        if checked:
            if preset_id not in self.selected_preset_ids:
                self.selected_preset_ids.append(preset_id)
        else:
            if preset_id in self.selected_preset_ids:
                self.selected_preset_ids.remove(preset_id)

        composed = compose_preset_selection(self.selected_preset_ids)
        self.edit_keywords.blockSignals(True)
        self.edit_industry.blockSignals(True)
        self.edit_role_query.blockSignals(True)
        self.edit_keywords.setPlainText(str(composed["keywords"]))
        self.edit_industry.setText(str(composed["industry"]))
        self.edit_role_query.setText(str(composed["roles"]))
        self.edit_keywords.blockSignals(False)
        self.edit_industry.blockSignals(False)
        self.edit_role_query.blockSignals(False)

        count = len(self.selected_preset_ids)
        if count == 0:
            self.lbl_preset_selection.setText("0 presets selected (click cards to multi-select)")
        else:
            names = ", ".join(composed["names"][:3])
            if count > 3:
                names += f" +{count - 3} more"
            self.lbl_preset_selection.setText(f"{count} vertical(s) active: {names}")

        self._refresh_query_expansion_preview()
        if hasattr(self, "console") and count > 0:
            self._log("INFO", f"Updated preset matrix ({count} active): {', '.join(composed['names'])}")

    def _clear_preset_selection(self) -> None:
        self.selected_preset_ids.clear()
        for btn in self.preset_buttons.values():
            btn.setChecked(False)
        self.edit_keywords.clear()
        self.edit_industry.clear()
        self.edit_role_query.clear()
        self.lbl_preset_selection.setText("0 presets selected (click cards to multi-select)")
        self._refresh_query_expansion_preview()

    def _refresh_query_expansion_preview(self) -> None:
        if not hasattr(self, "lbl_query_preview"):
            return
        search_mode = self.combo_search_mode.currentData() or SearchMode.DEEP_BOOLEAN
        email_type = self.combo_email_type.currentData() or EmailTypeFilter.ALL
        queries = QueryExpansionEngine.build_queries(
            search_query=self.edit_keywords.toPlainText().strip(),
            industry_niche=self.edit_industry.text().strip(),
            role_query=self.edit_role_query.text().strip(),
            country_tld=self.combo_country.currentData() or "",
            target_city=self.edit_city.text().strip(),
            selected_presets=self.selected_preset_ids,
            search_mode=search_mode,
            email_type_filter=email_type,
        )
        if not queries:
            self.lbl_query_preview.setText("⚡ Select one or more vertical presets or enter keywords to build boolean queries.")
            return
        sample = queries[0].query
        if len(sample) > 115:
            sample = sample[:112] + "..."
        self.lbl_query_preview.setText(
            f"⚡ {search_mode.value}: {len(queries)} expanded queries ready | "
            f"{email_type.value}\n   Sample Query 1: {sample}"
        )

    # ---------------------------------------------------------
    # Crawl Execution & Reactive State Handlers
    # ---------------------------------------------------------
    def _compile_current_config(self) -> CrawlConfig:
        config = CrawlConfig()

        if self.radio_search.isChecked():
            config.mode = CrawlMode.KEYWORD_SEARCH
            config.search_query = self.edit_keywords.toPlainText().strip()
            config.industry_niche = self.edit_industry.text().strip()
            config.role_query = self.edit_role_query.text().strip()
            config.country_tld = self.combo_country.currentData() or ""
            config.target_city = self.edit_city.text().strip()
            config.selected_presets = list(self.selected_preset_ids)
            config.search_mode = self.combo_search_mode.currentData() or SearchMode.DEEP_BOOLEAN
            config.email_type_filter = self.combo_email_type.currentData() or EmailTypeFilter.ALL
        elif self.radio_bulk.isChecked():
            config.mode = CrawlMode.BULK_LIST
            raw = self.txt_bulk_domains.toPlainText()
            config.target_urls = [line.strip() for line in raw.splitlines() if line.strip()]
            config.email_type_filter = self.combo_email_type.currentData() or EmailTypeFilter.ALL
        else:
            config.mode = CrawlMode.DOMAIN_CRAWL
            raw = self.txt_domain_targets.toPlainText()
            config.target_urls = [u.strip() for u in raw.splitlines() if u.strip()]
            config.email_type_filter = self.combo_email_type.currentData() or EmailTypeFilter.ALL

        config.max_depth = self.spin_depth.value()
        config.batch_target = self.spin_batch_target.value()
        config.hard_stop_ceiling = self.spin_ceiling.value()

        config.follow_internal_only = self.chk_internal_only.isChecked()
        config.enable_deduplication = self.chk_dedup.isChecked()
        config.enable_garbage_filtering = self.chk_garbage.isChecked()
        config.enable_obfuscation_decoding = self.chk_obfuscation.isChecked()
        config.enable_mx_validation = self.chk_mx.isChecked()

        config.respect_robots_txt = self.chk_robots.isChecked()
        config.request_delay_ms = self.spin_delay.value()
        config.jitter_ms = self.spin_jitter.value()
        config.concurrency_limit = self.spin_concurrency.value()
        config.user_agent_mode = self.combo_ua.currentText()

        selected_roles = [k for k, cb in self.role_checkboxes.items() if cb.isChecked()]
        config.selected_roles = selected_roles

        return config

    def _start_crawl(self) -> None:
        cfg = self._compile_current_config()

        # Sanity check targets
        if cfg.mode == CrawlMode.DOMAIN_CRAWL:
            if not cfg.target_urls:
                QMessageBox.warning(self, "Missing Target", "Please specify at least one target website URL.")
                return
            if all("example.com" in u.lower() for u in cfg.target_urls):
                QMessageBox.information(
                    self,
                    "Placeholder Domain Notice",
                    "'example.com' is an empty reserved domain with no contact information.\n\n"
                    "Please enter real business or directory URLs to extract leads."
                )
                return

        if cfg.mode == CrawlMode.KEYWORD_SEARCH and not cfg.search_query and not cfg.selected_presets:
            QMessageBox.warning(self, "Missing Query", "Please select at least one vertical preset or enter search keywords.")
            return
        if cfg.mode == CrawlMode.BULK_LIST and not cfg.target_urls:
            QMessageBox.warning(self, "Missing Domain List", "Please load or enter at least one target domain.")
            return

        self.btn_start.setEnabled(False)
        self.btn_pause.setEnabled(True)
        self.btn_pause.setText("⏸  Pause")
        self.btn_stop.setEnabled(True)

        self.worker = CrawlWorker(cfg, self)
        self.worker.lead_found.connect(self._handle_lead_found)
        self.worker.progress_updated.connect(self._handle_progress_update)
        self.worker.log_message.connect(self._log)
        self.worker.status_changed.connect(self._handle_status_change)
        self.worker.finished_crawl.connect(self._handle_crawl_finished)
        self.worker.error_occurred.connect(self._handle_worker_error)

        self.worker.start()
        self._log("INFO", f"Extraction initiated. Mode: {cfg.mode.value} | Batch Target: {cfg.batch_target}")

        self.tab_widget.setCurrentIndex(1)

    def _toggle_pause(self) -> None:
        if not self.worker:
            return
        if self.worker.is_paused:
            self.worker.resume()
            self.btn_pause.setText("⏸  Pause")
        else:
            self.worker.pause()
            self.btn_pause.setText("▶  Resume")

    def _stop_crawl(self) -> None:
        if self.worker:
            self.worker.stop()
            self.btn_stop.setEnabled(False)

    def _clear_records(self) -> None:
        if self.leads_data:
            confirm = QMessageBox.question(
                self, "Confirm Clear", "Clear all scraped leads from the session data grid?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
            )
            if confirm != QMessageBox.StandardButton.Yes:
                return

        self.leads_data.clear()
        self.table.setRowCount(0)
        self._update_record_count_label()
        self.card_leads.value_label.setText("0")
        self.card_queries.value_label.setText("0")
        self.card_scanned.value_label.setText("0")
        self.card_corp_ratio.value_label.setText("0% Corp (0/0)")
        self.card_rate.value_label.setText("0.0 / min")
        self.card_conf.value_label.setText("0%")
        self.txt_summary.clear()
        self.progress_bar.setValue(0)
        self.tab_widget.setTabText(1, "📋 Live Leads Grid")
        if hasattr(self, "btn_view_leads"):
            self.btn_view_leads.setText("📊  View Live Leads (0)")
        self._log("INFO", "Data grid reset.")

    def _handle_lead_found(self, lead_dict: Dict[str, Any]) -> None:
        """Appends new quality-tiered lead row to table grid reactively."""
        self.leads_data.append(lead_dict)

        row_idx = self.table.rowCount()
        self.table.insertRow(row_idx)

        quality_tier = lead_dict.get("quality_tier", EmailQualityTier.TIER_2.value)
        mx_status = lead_dict.get("mx_verified", "Unchecked")

        # 11 Columns: Email, Quality Tier, Name, Domain, Role, Country/TLD, MX Status, Confidence, Source URL, Status, Timestamp
        items = [
            lead_dict.get("email", ""),
            quality_tier,
            lead_dict.get("extracted_name", ""),
            lead_dict.get("domain", ""),
            lead_dict.get("role", ""),
            lead_dict.get("country_tld", ""),
            mx_status,
            f"{lead_dict.get('confidence_score', 0)}%",
            lead_dict.get("source_url", ""),
            str(lead_dict.get("http_status", "")),
            lead_dict.get("timestamp", ""),
        ]

        for col_idx, text in enumerate(items):
            item = QTableWidgetItem(text)
            if col_idx in (1, 4, 5, 6, 7, 9):
                item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            if col_idx == 0:
                item.setForeground(QColor("#818cf8"))
                item.setFont(QFont("Segoe UI", 9, QFont.Weight.DemiBold))
            elif col_idx == 1:
                item.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
                if quality_tier == EmailQualityTier.TIER_1.value:
                    item.setForeground(QColor("#10b981"))
                elif quality_tier == EmailQualityTier.TIER_2.value:
                    item.setForeground(QColor("#38bdf8"))
                else:
                    item.setForeground(QColor("#f59e0b"))
            elif col_idx == 6:
                if mx_status == "Valid":
                    item.setForeground(QColor("#10b981"))
                elif mx_status == "Invalid":
                    item.setForeground(QColor("#ef4444"))
                else:
                    item.setForeground(QColor("#94a3b8"))
            elif col_idx == 7:
                score = lead_dict.get("confidence_score", 0)
                if score >= 85:
                    item.setForeground(QColor("#10b981"))
                elif score >= 70:
                    item.setForeground(QColor("#38bdf8"))
                else:
                    item.setForeground(QColor("#f59e0b"))

            self.table.setItem(row_idx, col_idx, item)

        self._apply_table_filter()

        total_leads = len(self.leads_data)
        self.tab_widget.setTabText(1, f"📋 Live Leads Grid ({total_leads})")
        if hasattr(self, "btn_view_leads"):
            self.btn_view_leads.setText(f"📊  View Live Leads ({total_leads})")

        # Update average confidence & corporate ratio KPIs immediately
        conf_scores = [d.get("confidence_score", 0) for d in self.leads_data]
        if conf_scores:
            avg_conf = sum(conf_scores) / len(conf_scores)
            self.card_conf.value_label.setText(f"{avg_conf:.0f}%")

        corp = sum(1 for d in self.leads_data if d.get("is_corporate", d.get("quality_tier") != EmailQualityTier.TIER_3.value))
        webmail = total_leads - corp
        corp_pct = int(round((corp / max(1, total_leads)) * 100))
        self.card_corp_ratio.value_label.setText(f"{corp_pct}% ({corp}/{webmail})")

    def _handle_progress_update(self, stats: Dict[str, Any]) -> None:
        leads_count = stats.get("leads_count", 0)
        scanned_count = stats.get("scanned_count", 0)
        queries_exec = stats.get("queries_executed", 0)
        queries_total = stats.get("queries_total", 0)
        corp_count = stats.get("corporate_count")
        webmail_count = stats.get("webmail_count")
        rate = stats.get("rate", 0.0)
        current_url = stats.get("current_url", "")

        # Update KPI cards
        self.card_leads.value_label.setText(str(leads_count))
        if queries_total > 0:
            self.card_queries.value_label.setText(f"{queries_exec} / {queries_total}")
        else:
            self.card_queries.value_label.setText(str(queries_exec))
        self.card_scanned.value_label.setText(str(scanned_count))
        self.card_rate.value_label.setText(f"{rate:.1f} / min")

        if corp_count is not None and webmail_count is not None:
            total_classified = corp_count + webmail_count
            corp_pct = int(round((corp_count / max(1, total_classified)) * 100)) if total_classified else 0
            self.card_corp_ratio.value_label.setText(f"{corp_pct}% ({corp_count}/{webmail_count})")

        # Update Progress Bar
        batch_target = self.spin_batch_target.value()
        pct = min(100, int((leads_count / max(1, batch_target)) * 100))
        self.progress_bar.setValue(pct)
        self.progress_bar.setFormat(f"Batch Progress: {leads_count} / {batch_target} Leads ({pct}%)")

        # Status label
        self.current_url_label.setText(f"Crawling: {current_url[:75]}..." if len(current_url) > 75 else f"Crawling: {current_url}")

    def _handle_status_change(self, status_text: str) -> None:
        self.status_label.setText(f"Worker: {status_text}")
        if status_text == "Running":
            self.engine_status_badge.setText("STATUS: ACTIVE")
            self.engine_status_badge.setStyleSheet(
                "background-color: #064e3b; color: #34d399; padding: 6px 14px; border-radius: 6px; font-weight: 700; font-size: 11px;"
            )
        elif status_text == "Paused":
            self.engine_status_badge.setText("STATUS: PAUSED")
            self.engine_status_badge.setStyleSheet(
                "background-color: #78350f; color: #fbbf24; padding: 6px 14px; border-radius: 6px; font-weight: 700; font-size: 11px;"
            )
        else:
            self.engine_status_badge.setText(f"STATUS: {status_text.upper()}")
            self.engine_status_badge.setStyleSheet(
                "background-color: #1e293b; color: #94a3b8; padding: 6px 14px; border-radius: 6px; font-weight: 700; font-size: 11px;"
            )

    def _handle_crawl_finished(self) -> None:
        self.btn_start.setEnabled(True)
        self.btn_pause.setEnabled(False)
        self.btn_stop.setEnabled(False)
        self.current_url_label.setText("")
        self._update_intelligence_summary()
        self._log("INFO", "Crawl worker finished.")
        total_leads = len(self.leads_data)
        if total_leads > 0:
            self._log("SUCCESS", f"Extraction completed! Total harvested leads: {total_leads}. Ready for export.")
        else:
            self._log("WARN", "Session finished with 0 leads collected.")
            QMessageBox.information(
                self,
                "Extraction Finished - 0 Leads",
                "No email addresses were found on the targeted sites.\n\n"
                "Helpful hints:\n"
                "• Protected sites (Facebook, Jumia, Amazon) block automated HTTP crawlers.\n"
                "• Select one or more of the 11 B2B Vertical Presets in Keyword Search Discovery and click Start.\n"
                "• Or switch to Domain Deep Crawl and enter any organization website with public /contact, /team, or /about pages."
            )

    def _handle_worker_error(self, error_msg: str) -> None:
        self._log("ERROR", f"Worker error: {error_msg}")
        QMessageBox.warning(self, "Worker Notice", f"An error occurred during extraction:\n{error_msg}")

    def closeEvent(self, event) -> None:
        """Gracefully stops background worker and persists settings before exit."""
        try:
            AppConfig.save_config(self._compile_current_config())
        except Exception:
            pass

        if self.worker is not None and self.worker.isRunning():
            self.worker.stop()
            self.worker.wait(3000)
            if self.worker.isRunning():
                self.worker.terminate()
                self.worker.wait(1000)

        super().closeEvent(event)

