"""ReportLab PDF report generation."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from modules.utils import REPORTS_DIR, average_scores, collect_strengths_weak_areas


def _bullet_list(items: list[str], style: ParagraphStyle) -> list:
    flowables = []
    for item in items:
        flowables.append(Paragraph(f"• {item}", style))
    return flowables


def generate_pdf_report(
    candidate_name: str,
    company: str,
    role: str,
    difficulty: str,
    interview_mode: str,
    question_history: list[dict[str, Any]],
    evaluations: list[dict[str, Any]],
    summary_data: dict[str, Any],
    roadmap_data: dict[str, Any],
    hr_notes: list[dict[str, Any]] = None,
) -> str:
    """Generate a PDF interview report and return file path."""
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    safe_name = candidate_name.replace(" ", "_") or "candidate"
    output_path = REPORTS_DIR / f"HireSense_Report_{safe_name}_{timestamp}.pdf"

    doc = SimpleDocTemplate(
        str(output_path),
        pagesize=letter,
        rightMargin=48,
        leftMargin=48,
        topMargin=48,
        bottomMargin=48,
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "Title",
        parent=styles["Heading1"],
        textColor=colors.HexColor("#059669"),
        spaceAfter=12,
    )
    heading_style = ParagraphStyle(
        "Heading",
        parent=styles["Heading2"],
        textColor=colors.HexColor("#0f172a"),
        spaceBefore=12,
        spaceAfter=8,
    )
    subheading_style = ParagraphStyle(
        "Subheading",
        parent=styles["Heading3"],
        textColor=colors.HexColor("#334155"),
        spaceBefore=8,
        spaceAfter=4,
    )
    body_style = styles["BodyText"]
    alert_style = ParagraphStyle(
        "Alert",
        parent=styles["BodyText"],
        textColor=colors.HexColor("#ef4444"),
        fontName="Helvetica-Bold",
    )

    scores = average_scores(evaluations)
    strengths, weak_areas = collect_strengths_weak_areas(evaluations)
    hr_notes = hr_notes or []

    story = [
        Paragraph("HireSense AI — Recruiter Dossier", title_style),
        Paragraph(f"Candidate Details: <b>{candidate_name}</b>", body_style),
        Paragraph(f"Company: {company} | Role: {role}", body_style),
        Paragraph(f"Difficulty: {difficulty} | Mode: {interview_mode}", body_style),
        Paragraph(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}", body_style),
        Spacer(1, 0.2 * inch),
    ]

    story.append(Paragraph("Behaviour Assessment", heading_style))
    classification = summary_data.get("malpractice_classification", "No Suspicious Behaviour")
    story.append(Paragraph(f"Classification: <b>{classification}</b>", alert_style if "Concern" in classification or "Assistance" in classification else body_style))
    story.append(Paragraph(f"Justification: {summary_data.get('malpractice_justification', 'No irregularities detected.')}", body_style))
    
    if hr_notes:
        story.append(Paragraph("Interview Timeline", heading_style))
        timeline_items = []
        for note in hr_notes:
            if isinstance(note, dict):
                timeline_items.append(f"<b>Q:</b> {note.get('question', '')} - {note.get('notes', '')}")
            else:
                timeline_items.append(str(note))
        story.extend(_bullet_list(timeline_items, body_style))

    story.append(Spacer(1, 0.2 * inch))
    story.append(Paragraph("Executive Summary & Recommendation", heading_style))
    
    overall = scores.get('overall', 0)
    story.append(Paragraph(f"Overall Score: <b>{overall:.1f}%</b>", body_style))
    rec = summary_data.get('hiring_recommendation', 'Maybe')
    story.append(Paragraph(f"Hiring Recommendation: <b>{rec}</b>", body_style))
    story.append(Paragraph(f"Justification: {summary_data.get('hiring_justification', 'N/A')}", body_style))
    story.append(Paragraph(summary_data.get("executive_summary", ""), body_style))

    story.append(Paragraph("HR Observations", heading_style))
    story.append(Paragraph(summary_data.get("hr_observations", "No observations."), body_style))

    story.append(Paragraph("Skill Breakdown", heading_style))
    score_table = Table(
        [
            ["Metric", "Score"],
            ["Communication Score", f"{scores.get('communication', 0):.1f}%"],
            ["Technical Score", f"{scores.get('understanding', 0):.1f}%"],
            ["Confidence Score", f"{scores.get('confidence', 0):.1f}%"],
            ["Problem Solving Score", f"{scores.get('problem_solving', 0):.1f}%"],
            ["Learning Potential", f"{scores.get('ownership', 0):.1f}%"],
        ],
        colWidths=[3 * inch, 2 * inch],
    )
    score_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#f8fafc")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.HexColor("#334155")),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
    ]))
    story.append(score_table)
    
    story.append(Paragraph("Strengths", heading_style))
    story.extend(_bullet_list(strengths or ["None recorded"], body_style))
    story.append(Paragraph("Weaknesses", heading_style))
    story.extend(_bullet_list(weak_areas or ["None recorded"], body_style))

    story.append(Paragraph("Detailed Question Breakdown", heading_style))
    for index, item in enumerate(question_history, start=1):
        story.append(Paragraph(f"<b>Q{index}:</b> {item.get('question', '')}", subheading_style))
        story.append(Paragraph(f"<b>Candidate Answer:</b> {item.get('transcript', item.get('answer', ''))}", body_style))
        evaluation = item.get("evaluation", {})
        if evaluation:
            story.append(Paragraph(f"<b>Evaluation Score:</b> {evaluation.get('overall', 0):.1f}%", body_style))
            story.append(Paragraph(f"<b>Reason:</b> {evaluation.get('why_score', '')}", body_style))
        story.append(Spacer(1, 0.1 * inch))

    doc.build(story)
    return str(output_path)
