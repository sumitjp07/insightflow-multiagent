"""Render a report without interpreting user text as ReportLab markup."""

from io import BytesIO
from xml.sax.saxutils import escape

from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer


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
        story.extend([Paragraph(escape(line.lstrip("# ")), styles[style]), Spacer(1, 6)])
    SimpleDocTemplate(stream, title="InsightFlow analysis").build(story)
    return stream.getvalue()
