"""
PDF report generator for Hebosa Lead Discovery System.
Generates a professional branded report with charts and tables.
"""
from __future__ import annotations

import os
from collections import Counter
from datetime import datetime
from typing import List

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm, mm
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
    HRFlowable, PageBreak
)
from reportlab.graphics.shapes import Drawing, Rect, String
from reportlab.graphics.charts.barcharts import VerticalBarChart
from reportlab.graphics.charts.piecharts import Pie
from reportlab.graphics import renderPDF
from loguru import logger

from src.database.models import Lead
from src.utils.config import config


# Brand colors
BRAND_DARK = colors.HexColor("#1A3C5E")
BRAND_MID = colors.HexColor("#2E6DA4")
BRAND_ACCENT = colors.HexColor("#E8A020")
BRAND_LIGHT = colors.HexColor("#F0F4F8")
PRIORITY_COLORS = {
    "Critical": colors.HexColor("#FF4444"),
    "High": colors.HexColor("#FF8C00"),
    "Medium": colors.HexColor("#FFD700"),
    "Low": colors.HexColor("#90EE90"),
}


def _make_styles():
    styles = getSampleStyleSheet()
    return {
        "title": ParagraphStyle("title", fontSize=28, textColor=BRAND_DARK,
                                 spaceAfter=6, alignment=TA_CENTER, fontName="Helvetica-Bold"),
        "subtitle": ParagraphStyle("subtitle", fontSize=14, textColor=BRAND_MID,
                                    spaceAfter=4, alignment=TA_CENTER),
        "section": ParagraphStyle("section", fontSize=16, textColor=BRAND_DARK,
                                   spaceBefore=16, spaceAfter=8, fontName="Helvetica-Bold"),
        "body": ParagraphStyle("body", fontSize=10, textColor=colors.black,
                                spaceAfter=6, leading=14),
        "caption": ParagraphStyle("caption", fontSize=9, textColor=colors.gray,
                                   alignment=TA_CENTER),
        "stat_label": ParagraphStyle("stat_label", fontSize=9, textColor=colors.gray,
                                      alignment=TA_CENTER),
        "stat_value": ParagraphStyle("stat_value", fontSize=22, textColor=BRAND_DARK,
                                      alignment=TA_CENTER, fontName="Helvetica-Bold"),
    }


def _make_stat_table(stats: dict) -> Table:
    """Create a row of key statistics."""
    labels = list(stats.keys())
    values = list(stats.values())
    styles_map = _make_styles()

    header_cells = [Paragraph(str(v), styles_map["stat_value"]) for v in values]
    label_cells = [Paragraph(l, styles_map["stat_label"]) for l in labels]

    table = Table([header_cells, label_cells], colWidths=[3.8 * cm] * len(labels))
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), BRAND_LIGHT),
        ("ROWBACKGROUNDS", (0, 0), (-1, -1), [BRAND_LIGHT]),
        ("BOX", (0, 0), (-1, -1), 1, BRAND_MID),
        ("INNERGRID", (0, 0), (-1, -1), 0.5, colors.white),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
    ]))
    return table


def _make_leads_table(leads: List[Lead], styles_map: dict) -> Table:
    """Build the main leads table."""
    headers = ["#", "Priority", "Score", "Category", "Subreddit", "City", "Problem Summary", "Service"]
    col_widths = [0.7*cm, 1.8*cm, 1.3*cm, 3.0*cm, 2.5*cm, 2.0*cm, 5.5*cm, 3.5*cm]

    data = [headers]
    for i, lead in enumerate(leads[:50], 1):
        summary = (lead.problem_summary or "")[:100]
        if len(lead.problem_summary or "") > 100:
            summary += "…"
        data.append([
            str(i),
            lead.priority_level,
            str(lead.total_score),
            lead.lead_category,
            f"r/{lead.subreddit}",
            lead.city_mentioned or "—",
            summary,
            lead.suggested_service or "—",
        ])

    table = Table(data, colWidths=col_widths, repeatRows=1)

    ts = TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), BRAND_DARK),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, 0), 9),
        ("FONTSIZE", (0, 1), (-1, -1), 8),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, BRAND_LIGHT]),
        ("GRID", (0, 0), (-1, -1), 0.3, colors.lightgrey),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("LEFTPADDING", (0, 0), (-1, -1), 4),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4),
    ])

    # Color-code priority column
    for i, lead in enumerate(leads[:50], 1):
        bg = PRIORITY_COLORS.get(lead.priority_level, colors.white)
        ts.add("BACKGROUND", (1, i), (1, i), bg)
        ts.add("FONTNAME", (1, i), (1, i), "Helvetica-Bold")

    table.setStyle(ts)
    return table


def export_pdf(leads: List[Lead], output_dir: str = None) -> str:
    """Generate a professional PDF report. Returns file path."""
    output_dir = output_dir or config.export_dir
    os.makedirs(output_dir, exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"hebosa_report_{timestamp}.pdf"
    filepath = os.path.join(output_dir, filename)

    doc = SimpleDocTemplate(
        filepath,
        pagesize=A4,
        topMargin=2*cm,
        bottomMargin=2*cm,
        leftMargin=2*cm,
        rightMargin=2*cm,
    )

    s = _make_styles()
    story = []

    # ── Cover ──────────────────────────────────────────────────────────────
    story.append(Spacer(1, 2*cm))
    story.append(Paragraph(config.company_name, s["title"]))
    story.append(Paragraph(config.company_tagline, s["subtitle"]))
    story.append(HRFlowable(width="100%", thickness=2, color=BRAND_ACCENT, spaceAfter=8))
    story.append(Paragraph("Reddit Lead Discovery Report", s["section"]))
    story.append(Paragraph(
        f"Generated on {datetime.now().strftime('%B %d, %Y at %H:%M UTC')}",
        s["caption"]
    ))
    story.append(Spacer(1, 1*cm))

    # ── Executive Summary ──────────────────────────────────────────────────
    story.append(Paragraph("Executive Summary", s["section"]))

    total = len(leads)
    avg_score = round(sum(l.total_score for l in leads) / total, 1) if total else 0
    critical = sum(1 for l in leads if l.priority_level == "Critical")
    high = sum(1 for l in leads if l.priority_level == "High")

    stats = {
        "Total Leads": total,
        "Avg Score": avg_score,
        "Critical": critical,
        "High Priority": high,
    }
    story.append(_make_stat_table(stats))
    story.append(Spacer(1, 0.5*cm))

    # Top categories
    cat_counts = Counter(l.lead_category for l in leads)
    top_cats = cat_counts.most_common(3)
    top_cities = Counter(l.city_mentioned for l in leads if l.city_mentioned).most_common(3)
    top_countries = Counter(l.country_mentioned for l in leads if l.country_mentioned).most_common(3)

    summary_text = (
        f"This report covers <b>{total}</b> qualified leads discovered from Reddit monitoring. "
        f"The average lead quality score is <b>{avg_score}/100</b>. "
        f"Top categories: {', '.join(f'{cat} ({n})' for cat, n in top_cats)}. "
        f"Top cities: {', '.join(f'{c} ({n})' for c, n in top_cities) if top_cities else 'N/A'}. "
        f"Top countries: {', '.join(f'{c} ({n})' for c, n in top_countries) if top_countries else 'N/A'}."
    )
    story.append(Paragraph(summary_text, s["body"]))
    story.append(Spacer(1, 0.8*cm))

    # ── Top 20 Leads Table ─────────────────────────────────────────────────
    story.append(Paragraph("Top Leads", s["section"]))
    story.append(_make_leads_table(leads[:20], s))
    story.append(Spacer(1, 1*cm))

    # ── Leads by Category ──────────────────────────────────────────────────
    if cat_counts:
        story.append(Paragraph("Leads by Category", s["section"]))
        cat_data = [["Category", "Count", "% of Total"]]
        for cat, count in cat_counts.most_common():
            pct = f"{100 * count / total:.1f}%" if total else "0%"
            cat_data.append([cat, str(count), pct])

        cat_table = Table(cat_data, colWidths=[8*cm, 3*cm, 3*cm])
        cat_table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), BRAND_DARK),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 9),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, BRAND_LIGHT]),
            ("GRID", (0, 0), (-1, -1), 0.3, colors.lightgrey),
            ("TOPPADDING", (0, 0), (-1, -1), 5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ]))
        story.append(cat_table)

    # ── Footer note ────────────────────────────────────────────────────────
    story.append(Spacer(1, 1*cm))
    story.append(HRFlowable(width="100%", thickness=1, color=BRAND_ACCENT))
    story.append(Paragraph(
        f"Confidential — {config.company_name} Internal Report | "
        f"Generated {datetime.now().strftime('%Y-%m-%d')}",
        s["caption"]
    ))

    doc.build(story)
    logger.info(f"PDF report exported: {filepath} ({len(leads)} leads)")
    return filepath
