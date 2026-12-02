"""Lawyer-ready PDF Report Generator using ReportLab."""

from __future__ import annotations

import io
from datetime import datetime, timezone

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from app.models import CaseRecord


DEEP_GREEN = colors.HexColor("#0B6E4F")
DARK_INK = colors.HexColor("#14201B")
MUTED = colors.HexColor("#4F5D57")
BORDER = colors.HexColor("#D3DDD8")
TINT = colors.HexColor("#F5F8F6")
RED = colors.HexColor("#B42318")
AMBER = colors.HexColor("#B54708")
GREEN = colors.HexColor("#067647")


def _verdict_color(verdict: str | None) -> colors.Color:
    if verdict == "do_not_pay":
        return RED
    if verdict == "proceed_with_conditions":
        return AMBER
    return GREEN


def generate_pdf_report(case: CaseRecord, language: str = "en") -> bytes:
    """Render a clean, structured lawyer-ready PDF report from verified case data."""
    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=A4,
        leftMargin=18 * mm,
        rightMargin=18 * mm,
        topMargin=16 * mm,
        bottomMargin=16 * mm,
        title=f"Zameen-Guard Report - {case.case_id}",
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "ZGTitle",
        parent=styles["Heading1"],
        fontName="Helvetica-Bold",
        fontSize=18,
        textColor=colors.white,
        leading=22,
    )
    subtitle_style = ParagraphStyle(
        "ZGSubtitle",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=9.5,
        textColor=colors.HexColor("#DDF1E9"),
        leading=13,
    )
    h2 = ParagraphStyle(
        "ZGH2",
        parent=styles["Heading2"],
        fontName="Helvetica-Bold",
        fontSize=12.5,
        textColor=DEEP_GREEN,
        spaceBefore=12,
        spaceAfter=6,
    )
    body = ParagraphStyle(
        "ZGBody",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=9.5,
        textColor=DARK_INK,
        leading=13.5,
    )
    small = ParagraphStyle(
        "ZGSmall",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=8.5,
        textColor=MUTED,
        leading=12,
    )

    story = []

    # Header Banner
    banner_data = [
        [
            Paragraph("ZAMEEN-GUARD · Property Verification Report", title_style),
        ],
        [
            Paragraph(
                f"Case ID: {case.case_id}  |  Generated: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}  |  "
                f"Data Mode: SAMPLE (Simulated Land Record)",
                subtitle_style,
            )
        ],
    ]
    banner = Table(banner_data, colWidths=[174 * mm])
    banner.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), DEEP_GREEN),
                ("LEFTPADDING", (0, 0), (-1, -1), 12),
                ("RIGHTPADDING", (0, 0), (-1, -1), 12),
                ("TOPPADDING", (0, 0), (-1, 0), 10),
                ("BOTTOMPADDING", (0, -1), (-1, -1), 10),
            ]
        )
    )
    story.append(banner)
    story.append(Spacer(1, 8))

    # Mandatory Decision Support & SAMPLE Disclaimer Box
    disclaimer_box = Table(
        [
            [
                Paragraph(
                    "<b>IMPORTANT NOTICE (SAMPLE DATA · NOT LEGAL ADVICE):</b> "
                    "This report is automated decision support prepared from uploaded documents and a "
                    "clearly labelled simulated SAMPLE land-record service. It is not legal advice. "
                    "Verify all original documents and official revenue records with a licensed property lawyer before paying bayana.",
                    small,
                )
            ]
        ],
        colWidths=[174 * mm],
    )
    disclaimer_box.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#FFF7ED")),
                ("BOX", (0, 0), (-1, -1), 0.75, AMBER),
                ("LEFTPADDING", (0, 0), (-1, -1), 10),
                ("RIGHTPADDING", (0, 0), (-1, -1), 10),
                ("TOPPADDING", (0, 0), (-1, -1), 7),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
            ]
        )
    )
    story.append(disclaimer_box)
    story.append(Spacer(1, 10))

    # Verdict & Property Overview Table
    score = case.score if case.score is not None else 0
    verdict_label = (
        case.score_breakdown.verdict_label_en
        if case.score_breakdown
        else (case.verdict or "Pending")
    )
    v_color = _verdict_color(case.verdict)

    overview_data = [
        ["Trust Score", f"{score} / 100", "Verdict", verdict_label],
        ["District", case.plot.district, "Mauza", case.plot.mauza],
        ["Khewat No.", case.plot.khewat, "Khasra No.", case.plot.khasra],
        [
            "Requested Language",
            "Urdu + English" if language == "ur" else "English",
            "Land Record Source",
            "Simulated Registry (SAMPLE)",
        ],
    ]
    overview = Table(overview_data, colWidths=[35 * mm, 52 * mm, 35 * mm, 52 * mm])
    overview.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (0, -1), TINT),
                ("BACKGROUND", (2, 0), (2, -1), TINT),
                ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
                ("FONTNAME", (2, 0), (2, -1), "Helvetica-Bold"),
                ("FONTNAME", (1, 0), (1, 0), "Helvetica-Bold"),
                ("FONTNAME", (3, 0), (3, 0), "Helvetica-Bold"),
                ("TEXTCOLOR", (1, 0), (1, 0), v_color),
                ("TEXTCOLOR", (3, 0), (3, 0), v_color),
                ("FONTSIZE", (0, 0), (-1, -1), 9),
                ("GRID", (0, 0), (-1, -1), 0.5, BORDER),
                ("PADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    story.append(overview)
    story.append(Spacer(1, 6))

    # Executive Summary
    if case.summary_en:
        story.append(Paragraph("Executive Summary", h2))
        story.append(Paragraph(case.summary_en, body))

    # Trust Score Formula Breakdown
    if case.score_breakdown:
        sb = case.score_breakdown
        story.append(Paragraph("Trust Score Calculation (Deterministic)", h2))
        formula_data = [
            ["Factor", "Count", "Weight", "Impact"],
            ["Base score", "-", "-", f"{sb.base_score}"],
            ["Critical findings", str(sb.critical_count), f"-{sb.critical_weight}", f"-{sb.critical_penalty}"],
            ["Major findings", str(sb.major_count), f"-{sb.major_weight}", f"-{sb.major_penalty}"],
            ["Minor findings", str(sb.minor_count), f"-{sb.minor_weight}", f"-{sb.minor_penalty}"],
            [
                "Low-confidence fields (<80%)",
                str(sb.low_confidence_count),
                f"-{sb.low_confidence_weight} (cap {sb.low_confidence_cap})",
                f"-{sb.low_confidence_penalty}",
            ],
            ["Final Clamped Score (0-100)", "", "", f"{sb.final_score} / 100"],
        ]
        f_table = Table(formula_data, colWidths=[78 * mm, 24 * mm, 42 * mm, 30 * mm])
        f_table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), DEEP_GREEN),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("FONTNAME", (0, -1), (-1, -1), "Helvetica-Bold"),
                    ("BACKGROUND", (0, -1), (-1, -1), TINT),
                    ("FONTSIZE", (0, 0), (-1, -1), 8.5),
                    ("GRID", (0, 0), (-1, -1), 0.4, BORDER),
                    ("PADDING", (0, 0), (-1, -1), 5),
                ]
            )
        )
        story.append(f_table)

    # Findings Section
    story.append(Paragraph("Rule Findings & Evidence Links", h2))
    if case.findings:
        rows = [["Rule", "Severity", "Finding & Explanation", "Evidence Source"]]
        for f in case.findings:
            ev_text = (
                ", ".join(
                    f"{e.doc_type.upper()} ({e.field}, p.{e.page})"
                    for e in f.evidence[:3]
                )
                or "Record comparison"
            )
            rows.append(
                [
                    f.rule,
                    f.severity.upper(),
                    Paragraph(f"<b>{f.title}</b><br/>{f.message}", small),
                    Paragraph(ev_text, small),
                ]
            )
        ft = Table(rows, colWidths=[16 * mm, 22 * mm, 96 * mm, 40 * mm], repeatRows=1)
        ft.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), DEEP_GREEN),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("FONTSIZE", (0, 0), (-1, -1), 8.5),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("GRID", (0, 0), (-1, -1), 0.4, BORDER),
                    ("PADDING", (0, 0), (-1, -1), 5),
                ]
            )
        )
        story.append(ft)
    else:
        story.append(Paragraph("No rule findings recorded.", body))

    # Skeptical Fraud Review Hypotheses
    if case.fraud_hypotheses:
        story.append(Paragraph("Fraud Review Agent Hypotheses (Skeptical Review)", h2))
        for hyp in case.fraud_hypotheses:
            story.append(
                Paragraph(
                    f"<b>[{hyp.confidence.upper()} CONFIDENCE] {hyp.title}:</b> {hyp.hypothesis} "
                    f"<i>Lawyer check:</i> {hyp.lawyer_check}",
                    body,
                )
            )
            story.append(Spacer(1, 4))

    # Ownership Timeline
    if case.timeline:
        story.append(Paragraph("Reconstructed Ownership Timeline", h2))
        t_rows = [["Date", "Type", "From -> To", "Area", "Status"]]
        for ev in case.timeline:
            status_txt = "CONFLICT" if ev.conflict else "OK"
            t_rows.append(
                [
                    ev.date,
                    ev.event_type,
                    Paragraph(f"{ev.from_party or '-'} -> {ev.to_party or '-'}", small),
                    ev.area_display,
                    status_txt,
                ]
            )
        tt = Table(t_rows, colWidths=[24 * mm, 26 * mm, 76 * mm, 24 * mm, 24 * mm], repeatRows=1)
        tt.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), DEEP_GREEN),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("FONTSIZE", (0, 0), (-1, -1), 8.5),
                    ("GRID", (0, 0), (-1, -1), 0.4, BORDER),
                    ("PADDING", (0, 0), (-1, -1), 5),
                ]
            )
        )
        story.append(tt)

    # Next Steps Checklist for Lawyer
    if case.next_steps_en:
        story.append(Paragraph("Recommended Next Steps for Lawyer Verification", h2))
        for idx, step in enumerate(case.next_steps_en, start=1):
            story.append(Paragraph(f"{idx}. {step}", body))

    doc.build(story)
    return buf.getvalue()
