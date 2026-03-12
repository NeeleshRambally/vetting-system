"""
PDF Report Generator for Vetting Reports.
Generates professional PDF reports using fpdf2 (pure Python, no system deps).
"""

import io
from datetime import datetime
from fpdf import FPDF


CHECK_LABELS = {
    "company_registration": "Company Registration (CIPC)",
    "directorships": "Directorship Verification (3 Levels)",
    "state_employee": "State Employee Check (AGSA CAAT)",
    "spouse_check": "Spouse State Employment Check",
    "judgments": "Company Judgment Verification",
    "director_judgments": "Director Judgment Verification",
    "blacklist": "NT Restricted Supplier Check",
    "director_blacklist": "Director NT Restricted List Check",
    "property_transfer": "Property Transfer Verification",
}


class VettingReportPDF(FPDF):
    def header(self):
        self.set_font("Helvetica", "B", 16)
        self.set_text_color(0, 51, 102)
        self.cell(0, 8, "SARAH BAARTMAN DISTRICT MUNICIPALITY", new_x="LMARGIN", new_y="NEXT", align="C")
        self.set_font("Helvetica", "", 11)
        self.set_text_color(100, 100, 100)
        self.cell(0, 6, "Conflict of Interest Vetting & Monitoring System", new_x="LMARGIN", new_y="NEXT", align="C")
        self.set_font("Helvetica", "I", 9)
        self.cell(0, 5, "CONFIDENTIAL - VETTING REPORT", new_x="LMARGIN", new_y="NEXT", align="C")
        self.set_draw_color(0, 51, 102)
        self.set_line_width(0.8)
        self.line(10, self.get_y() + 2, 200, self.get_y() + 2)
        self.ln(8)

    def footer(self):
        self.set_y(-20)
        self.set_font("Helvetica", "I", 8)
        self.set_text_color(150, 150, 150)
        self.cell(0, 4, f"Generated: {datetime.utcnow().strftime('%d %B %Y %H:%M:%S')} UTC | SBDM Vetting System v1.0 | Confidential", new_x="LMARGIN", new_y="NEXT", align="C")
        self.cell(0, 4, "Sarah Baartman District Municipality | 32 Govan Mbeki Avenue, Gqeberha, 6001", new_x="LMARGIN", new_y="NEXT", align="C")

    def section_title(self, title):
        self.set_font("Helvetica", "B", 12)
        self.set_text_color(0, 51, 102)
        self.cell(0, 8, title, new_x="LMARGIN", new_y="NEXT")
        self.set_draw_color(0, 51, 102)
        self.set_line_width(0.3)
        self.line(10, self.get_y(), 200, self.get_y())
        self.ln(3)

    def info_row(self, label, value):
        self.set_font("Helvetica", "B", 10)
        self.set_text_color(0, 51, 102)
        self.cell(45, 6, label + ":", new_x="END")
        self.set_font("Helvetica", "", 10)
        self.set_text_color(51, 51, 51)
        self.cell(0, 6, str(value), new_x="LMARGIN", new_y="NEXT")

    def risk_badge(self, level):
        colors = {
            "GREEN": (40, 167, 69),
            "AMBER": (255, 193, 7),
            "RED": (220, 53, 69),
        }
        r, g, b = colors.get(level, (108, 117, 125))
        self.set_fill_color(r, g, b)
        text_color = (255, 255, 255) if level != "AMBER" else (51, 51, 51)
        self.set_text_color(*text_color)
        self.set_font("Helvetica", "B", 11)
        self.cell(30, 8, f" {level} ", new_x="END", fill=True)
        self.set_text_color(0, 0, 0)

    def status_badge(self, status):
        colors = {
            "pass": (40, 167, 69),
            "fail": (220, 53, 69),
            "warning": (255, 193, 7),
        }
        labels = {"pass": "PASS", "fail": "FAIL", "warning": "WARNING"}
        r, g, b = colors.get(status, (108, 117, 125))
        self.set_fill_color(r, g, b)
        text_color = (255, 255, 255) if status != "warning" else (51, 51, 51)
        self.set_text_color(*text_color)
        self.set_font("Helvetica", "B", 9)
        label = labels.get(status, "N/A")
        self.cell(22, 6, label, align="C", fill=True)
        self.set_text_color(0, 0, 0)


def generate_vetting_report_pdf(vetting, results, entity_name: str) -> bytes:
    """Generate a PDF vetting report."""
    pdf = VettingReportPDF()
    pdf.add_page()
    pdf.set_auto_page_break(auto=True, margin=25)

    # Report Summary
    pdf.section_title("Report Summary")

    pdf.info_row("Report ID", f"VET-{vetting.id:04d}")
    completed = vetting.completed_at.strftime('%d %B %Y %H:%M') if vetting.completed_at else 'N/A'
    pdf.info_row("Date", completed)
    pdf.info_row("Entity", entity_name)
    pdf.info_row("Type", f"{vetting.request_type.title()} Vetting")
    pdf.info_row("CAAT Score", f"{vetting.caat_score}/100")
    requestor_name = vetting.requestor.full_name if vetting.requestor else 'N/A'
    pdf.info_row("Requested By", requestor_name)

    pdf.ln(3)
    pdf.set_font("Helvetica", "B", 10)
    pdf.set_text_color(0, 51, 102)
    pdf.cell(45, 8, "Risk Level:", new_x="END")
    pdf.risk_badge(vetting.risk_level or "GREEN")
    pdf.ln(10)

    pdf.set_font("Helvetica", "B", 10)
    pdf.set_text_color(0, 51, 102)
    pdf.cell(45, 6, "Summary:", new_x="END")
    pdf.set_font("Helvetica", "", 10)
    pdf.set_text_color(51, 51, 51)
    pdf.multi_cell(0, 6, vetting.summary or "No issues detected")
    pdf.ln(5)

    # Verification Results Table
    pdf.section_title("Verification Results")

    # Table header
    pdf.set_font("Helvetica", "B", 9)
    pdf.set_fill_color(0, 51, 102)
    pdf.set_text_color(255, 255, 255)
    pdf.cell(70, 8, "  Check Type", fill=True, new_x="END")
    pdf.cell(25, 8, "Status", fill=True, align="C", new_x="END")
    pdf.cell(95, 8, "  Details", fill=True, new_x="LMARGIN", new_y="NEXT")

    # Table rows
    pdf.set_text_color(51, 51, 51)
    for i, r in enumerate(results):
        bg = (248, 249, 250) if i % 2 == 0 else (255, 255, 255)
        pdf.set_fill_color(*bg)

        check_label = CHECK_LABELS.get(r.check_type, r.check_type)
        details = r.details or "N/A"
        if len(details) > 65:
            details = details[:62] + "..."

        y_before = pdf.get_y()
        pdf.set_font("Helvetica", "", 9)
        pdf.cell(70, 7, f"  {check_label}", fill=True, new_x="END")

        x_status = pdf.get_x()
        pdf.status_badge(r.check_status)
        pdf.set_x(x_status + 25)

        pdf.set_font("Helvetica", "", 8)
        pdf.set_fill_color(*bg)
        pdf.cell(95, 7, f"  {details}", fill=True, new_x="LMARGIN", new_y="NEXT")

    pdf.ln(10)

    # Disclaimer
    pdf.set_fill_color(248, 249, 250)
    pdf.set_draw_color(0, 51, 102)
    pdf.set_line_width(0.5)

    x = pdf.get_x()
    y = pdf.get_y()
    pdf.rect(x, y, 190, 28, style="DF")
    pdf.set_xy(x + 3, y + 2)
    pdf.set_font("Helvetica", "B", 8)
    pdf.set_text_color(0, 51, 102)
    pdf.cell(0, 4, "Disclaimer:", new_x="LMARGIN", new_y="NEXT")
    pdf.set_x(x + 3)
    pdf.set_font("Helvetica", "", 7)
    pdf.set_text_color(100, 100, 100)
    pdf.multi_cell(184, 3.5,
        "This report is generated by the SBDM Conflict of Interest Vetting & Monitoring System. "
        "The information is based on data from government databases and public records. "
        "This report is for authorized SCM officials of Sarah Baartman District Municipality only. "
        "Results should be verified before procurement decisions. Aligns with AGSA CAAT methodology "
        "and National Treasury Instruction Note 9 of 2009/2010."
    )

    # Output to bytes (fpdf2 returns bytearray; cast to bytes for FastAPI Response)
    return bytes(pdf.output())
