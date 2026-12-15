"""
LeadFlow Intelligence Suite - Multi-Format Exporter
Supports high-performance export to CSV (UTF-8 BOM), Excel (XLSX via pure-Python openpyxl), and JSON.
"""

from __future__ import annotations
import csv
import json
from pathlib import Path
from typing import Any, Dict, List, Union

from .extractor import ExtractedLead
from ..utils.config import DEFAULT_COLUMNS

try:
    import openpyxl
    from openpyxl.styles import Alignment, Font, PatternFill
except ImportError:
    openpyxl = None


EXPORT_FIELD_KEYS = [
    "email",
    "quality_tier",
    "extracted_name",
    "domain",
    "role",
    "country_tld",
    "mx_verified",
    "confidence_score",
    "source_url",
    "http_status",
    "timestamp",
]


class LeadExporter:
    """Exports lead collections to diverse formats."""

    @staticmethod
    def to_csv(leads: List[Union[ExtractedLead, Dict[str, Any]]], filepath: Union[str, Path]) -> str:
        """Exports leads to CSV with utf-8-sig encoding for native Excel compatibility."""
        path = Path(filepath)
        path.parent.mkdir(parents=True, exist_ok=True)

        rows = [lead.to_dict() if isinstance(lead, ExtractedLead) else lead for lead in leads]
        if not rows:
            with open(path, "w", encoding="utf-8-sig", newline="") as f:
                writer = csv.writer(f)
                writer.writerow(DEFAULT_COLUMNS)
            return str(path)

        with open(path, "w", encoding="utf-8-sig", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=EXPORT_FIELD_KEYS, extrasaction="ignore")
            f.write(",".join(f'"{col}"' for col in DEFAULT_COLUMNS) + "\n")
            for r in rows:
                writer.writerow(r)

        return str(path)

    @staticmethod
    def to_excel(leads: List[Union[ExtractedLead, Dict[str, Any]]], filepath: Union[str, Path]) -> str:
        """Exports leads to Microsoft Excel .xlsx workbook using pure-Python openpyxl."""
        path = Path(filepath)
        path.parent.mkdir(parents=True, exist_ok=True)

        rows = [lead.to_dict() if isinstance(lead, ExtractedLead) else lead for lead in leads]

        if openpyxl is not None:
            wb = openpyxl.Workbook()
            ws = wb.active
            ws.title = "LeadFlow Leads"

            header_font = Font(bold=True, color="FFFFFF")
            header_fill = PatternFill(start_color="4F46E5", end_color="4F46E5", fill_type="solid")
            header_align = Alignment(horizontal="center", vertical="center")

            ws.append(DEFAULT_COLUMNS)
            for col_idx in range(1, len(DEFAULT_COLUMNS) + 1):
                cell = ws.cell(row=1, column=col_idx)
                cell.font = header_font
                cell.fill = header_fill
                cell.alignment = header_align

            col_widths = [len(col) + 4 for col in DEFAULT_COLUMNS]

            for r in rows:
                row_values = [r.get(key, "") for key in EXPORT_FIELD_KEYS]
                ws.append(row_values)
                for idx, val in enumerate(row_values):
                    val_len = len(str(val)) + 3
                    if val_len > col_widths[idx]:
                        col_widths[idx] = min(val_len, 60)

            for idx, width in enumerate(col_widths, start=1):
                col_letter = openpyxl.utils.get_column_letter(idx)
                ws.column_dimensions[col_letter].width = width

            ws.freeze_panes = "A2"
            wb.save(path)
            return str(path)

        # Fallback to pure CSV if openpyxl is unavailable
        csv_fallback = path.with_suffix(".csv")
        return LeadExporter.to_csv(leads, csv_fallback)

    @staticmethod
    def to_json(leads: List[Union[ExtractedLead, Dict[str, Any]]], filepath: Union[str, Path], pretty: bool = True) -> str:
        """Exports leads to JSON."""
        path = Path(filepath)
        path.parent.mkdir(parents=True, exist_ok=True)

        rows = [lead.to_dict() if isinstance(lead, ExtractedLead) else lead for lead in leads]
        with open(path, "w", encoding="utf-8") as f:
            if pretty:
                json.dump(rows, f, indent=2, ensure_ascii=False)
            else:
                json.dump(rows, f, ensure_ascii=False)

        return str(path)
