"""PDF certificates of completion (fpdf2)."""
from fpdf import FPDF

INK = (27, 46, 89)
GOLD = (176, 137, 52)


def _latin(text: str) -> str:
    # Core PDF fonts are Latin-1 only; replace anything else rather than crash.
    return str(text).encode("latin-1", "replace").decode("latin-1")


def certificate_pdf(student: str, subject: str, percentage: float, score: int, total: int, date, code: str) -> bytes:
    pdf = FPDF(orientation="L", unit="mm", format="A4")
    pdf.set_auto_page_break(False)
    pdf.add_page()
    w, h = pdf.w, pdf.h

    pdf.set_draw_color(*INK); pdf.set_line_width(2.2); pdf.rect(10, 10, w - 20, h - 20)
    pdf.set_draw_color(*GOLD); pdf.set_line_width(0.6); pdf.rect(15, 15, w - 30, h - 30)

    pdf.set_text_color(*INK)
    pdf.set_font("Helvetica", "B", 13); pdf.set_xy(0, 30); pdf.cell(w, 8, "SRM EXAM PORTAL", align="C")
    pdf.set_font("Times", "B", 38); pdf.set_xy(0, 48); pdf.cell(w, 16, "Certificate of Achievement", align="C")
    pdf.set_font("Helvetica", "", 13); pdf.set_text_color(80, 80, 80)
    pdf.set_xy(0, 78); pdf.cell(w, 8, "This is to certify that", align="C")
    pdf.set_text_color(*INK); pdf.set_font("Times", "BI", 32)
    pdf.set_xy(0, 90); pdf.cell(w, 14, _latin(student), align="C")
    pdf.set_draw_color(*GOLD); pdf.set_line_width(0.4); pdf.line(w / 2 - 70, 107, w / 2 + 70, 107)
    pdf.set_font("Helvetica", "", 13); pdf.set_text_color(80, 80, 80)
    pdf.set_xy(0, 114); pdf.cell(w, 8, "has successfully passed the online examination in", align="C")
    pdf.set_text_color(*INK); pdf.set_font("Helvetica", "B", 20)
    pdf.set_xy(0, 125); pdf.cell(w, 10, _latin(subject), align="C")
    pdf.set_font("Helvetica", "", 13); pdf.set_text_color(80, 80, 80)
    pdf.set_xy(0, 139); pdf.cell(w, 8, f"with a score of {score}/{total} ({percentage:.0f}%)", align="C")

    pdf.set_font("Helvetica", "", 10)
    pdf.set_xy(30, 168); pdf.cell(90, 6, f"Date: {date:%d %B %Y}")
    pdf.set_xy(w - 120, 168); pdf.cell(90, 6, f"Certificate ID: {code}", align="R")
    pdf.set_xy(0, 178); pdf.set_text_color(130, 130, 130)
    pdf.cell(w, 6, "Verify this certificate on the portal's login page using its certificate ID.", align="C")
    return bytes(pdf.output())
