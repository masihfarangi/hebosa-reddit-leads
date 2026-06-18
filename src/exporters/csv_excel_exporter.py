"""
CSV and Excel export functionality for Hebosa leads.
"""
from __future__ import annotations

import os
from datetime import datetime
from typing import List

import pandas as pd
from loguru import logger

from src.database.models import Lead
from src.utils.config import config


def leads_to_dataframe(leads: List[Lead]) -> pd.DataFrame:
    """Convert Lead objects to a pandas DataFrame."""
    rows = []
    for lead in leads:
        rows.append({
            "ID": lead.id,
            "Priority": lead.priority_level,
            "Score": lead.total_score,
            "Category": lead.lead_category,
            "Subreddit": f"r/{lead.subreddit}",
            "Username": lead.reddit_username,
            "Post Title": lead.post_title,
            "Problem Summary": lead.problem_summary,
            "Suggested Service": lead.suggested_service,
            "Country": lead.country_mentioned or "",
            "City": lead.city_mentioned or "",
            "Post Date": lead.post_date.strftime("%Y-%m-%d %H:%M") if lead.post_date else "",
            "Discovered": lead.discovered_at.strftime("%Y-%m-%d %H:%M") if lead.discovered_at else "",
            "Intent Score": lead.intent_score,
            "Pain Score": lead.pain_score,
            "Urgency Score": lead.urgency_score,
            "Fit Score": lead.hebosa_fit_score,
            "AI Reasoning": lead.ai_reasoning,
            "Post URL": lead.post_url,
        })
    return pd.DataFrame(rows)


def export_csv(leads: List[Lead], output_dir: str = None) -> str:
    """Export leads to CSV file. Returns file path."""
    output_dir = output_dir or config.export_dir
    os.makedirs(output_dir, exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"hebosa_leads_{timestamp}.csv"
    filepath = os.path.join(output_dir, filename)

    df = leads_to_dataframe(leads)
    df.to_csv(filepath, index=False, encoding="utf-8-sig")

    logger.info(f"CSV exported: {filepath} ({len(leads)} leads)")
    return filepath


def export_excel(leads: List[Lead], output_dir: str = None) -> str:
    """Export leads to Excel file with formatting. Returns file path."""
    output_dir = output_dir or config.export_dir
    os.makedirs(output_dir, exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"hebosa_leads_{timestamp}.xlsx"
    filepath = os.path.join(output_dir, filename)

    df = leads_to_dataframe(leads)

    with pd.ExcelWriter(filepath, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name="Leads")

        workbook = writer.book
        worksheet = writer.sheets["Leads"]

        from openpyxl.styles import PatternFill, Font, Alignment
        from openpyxl.utils import get_column_letter

        # Header styling
        header_fill = PatternFill(start_color="1A3C5E", end_color="1A3C5E", fill_type="solid")
        header_font = Font(color="FFFFFF", bold=True, size=11)

        for cell in worksheet[1]:
            cell.fill = header_fill
            cell.font = header_font
            cell.alignment = Alignment(horizontal="center", vertical="center")

        # Priority color coding
        priority_colors = {
            "Critical": "FF4444",
            "High": "FF8C00",
            "Medium": "FFD700",
            "Low": "90EE90",
        }

        for row in worksheet.iter_rows(min_row=2, max_row=worksheet.max_row):
            priority_cell = row[1]  # Priority column
            priority_val = priority_cell.value
            if priority_val in priority_colors:
                fill = PatternFill(
                    start_color=priority_colors[priority_val],
                    end_color=priority_colors[priority_val],
                    fill_type="solid"
                )
                for cell in row:
                    cell.fill = fill

        # Auto-fit column widths
        for col_idx, column in enumerate(df.columns, 1):
            max_length = max(
                len(str(column)),
                df[column].astype(str).str.len().max() if len(df) > 0 else 0
            )
            worksheet.column_dimensions[get_column_letter(col_idx)].width = min(max_length + 4, 50)

        # Freeze header row
        worksheet.freeze_panes = "A2"

    logger.info(f"Excel exported: {filepath} ({len(leads)} leads)")
    return filepath
