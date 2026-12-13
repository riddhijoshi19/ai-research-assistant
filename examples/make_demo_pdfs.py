"""Generate two synthetic PDFs using the app's existing PyMuPDF package."""
from pathlib import Path
import fitz

output = Path(__file__).parent
for filename, sentence in [
    ("booking.pdf", "Booking Service depends on Payment Service."),
    ("payment.pdf", "Payment Service depends on Fraud Checker."),
]:
    with fitz.open() as doc:
        doc.new_page().insert_text((72, 72), sentence)
        doc.save(output / filename)
