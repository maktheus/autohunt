"""
PDFExporterService — renders an adapted CV text into a PDF file.
Uses reportlab for zero-dependency PDF generation (no browser needed).
"""
import logging
from datetime import datetime
from pathlib import Path

from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer

from autohunt.config import settings

logger = logging.getLogger(__name__)

STYLES = getSampleStyleSheet()
BODY = ParagraphStyle(
    "body", parent=STYLES["Normal"],
    fontSize=10, leading=14, spaceAfter=6
)
H1 = ParagraphStyle(
    "h1", parent=STYLES["Heading1"],
    fontSize=16, spaceAfter=8, spaceBefore=0
)
H2 = ParagraphStyle(
    "h2", parent=STYLES["Heading2"],
    fontSize=12, spaceAfter=4, spaceBefore=10
)


def _text_to_paragraphs(text: str) -> list:
    """Convert plain text with newlines to reportlab flowables."""
    elements = []
    for line in text.split("\n"):
        stripped = line.strip()
        if not stripped:
            elements.append(Spacer(1, 0.2 * cm))
        elif stripped.startswith("## "):
            elements.append(Paragraph(stripped[3:], H2))
        elif stripped.startswith("# "):
            elements.append(Paragraph(stripped[2:], H1))
        else:
            elements.append(Paragraph(stripped, BODY))
    return elements


class PDFExporterService:
    def export(self, cv_text: str, company: str, candidate_name: str) -> Path:
        """
        Renders cv_text into a PDF and saves it to the configured output dir.
        Returns the Path to the generated file.
        """
        date_str = datetime.utcnow().strftime("%Y%m%d_%H%M")
        safe_company = "".join(c if c.isalnum() else "_" for c in company)
        filename = f"cv_{safe_company}_{date_str}.pdf"
        output_path = settings.cv_output_dir / filename

        doc = SimpleDocTemplate(
            str(output_path),
            pagesize=A4,
            leftMargin=2 * cm, rightMargin=2 * cm,
            topMargin=2 * cm, bottomMargin=2 * cm,
        )

        story = _text_to_paragraphs(cv_text)

        try:
            doc.build(story)
            logger.info("PDF exported: %s", output_path)
        except Exception as e:
            logger.error("PDF export failed: %s", e)
            raise RuntimeError(f"Failed to generate PDF: {e}") from e

        return output_path


pdf_exporter = PDFExporterService()
