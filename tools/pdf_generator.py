"""Render a report without interpreting user text as ReportLab markup."""

from io import BytesIO
from pathlib import Path
from uuid import uuid4
from xml.sax.saxutils import escape

from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer

import config


def render_pdf(state):
    stream = BytesIO()
    styles = getSampleStyleSheet()
    story = []
    for line in state["final_report_md"].splitlines():
        style = (
            "Title"
            if line.startswith("# ")
            else "Heading2"
            if line.startswith("## ")
            else "BodyText"
        )
        story.extend(
            [Paragraph(escape(line.lstrip("# ")), styles[style]), Spacer(1, 6)]
        )
    SimpleDocTemplate(stream, title="InsightFlow analysis").build(story)
    return stream.getvalue()


def generate_pdf_report(state, output_path=None):
    path = Path(output_path or config.REPORTS_DIR / f"{uuid4().hex}.pdf")
    try:
        path.write_bytes(render_pdf(state))
    except (ValueError, OSError):
        return {"success": False, "error": "Report unavailable"}
    return {"success": True, "file_name": path.name, "pdf_path": str(path)}
