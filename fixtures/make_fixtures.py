"""Regenerate the tiny real PDF/DOCX/Markdown fixtures used by tests.

Run from the repository root: python fixtures/make_fixtures.py
PDF generation uses only the standard library. DOCX requires python-docx.
"""
from pathlib import Path

HERE = Path(__file__).resolve().parent

PDF_LINES = [
    "# Event Loop",
    "ELI5: The event loop lets other work happen while I/O waits.",
    "Analogy: Like a waiter handing an order to the kitchen.",
    "Under the hood: Async work is delegated and resumed when ready.",
    "Where it breaks: Blocking code stops the loop from making progress.",
    "Teach back: Delegated I/O keeps the event loop moving.",
    "Question 1: What stops event-loop progress?",
    "A) Delegated I/O",
    "B) Blocking code",
    "Answer: B",
]


def pdf_escape(text):
    return text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def make_pdf(path):
    commands = ["BT", "/F1 11 Tf", "14 TL", "72 740 Td"]
    for line in PDF_LINES:
        commands.append(f"({pdf_escape(line)}) Tj")
        commands.append("T*")
    commands.append("ET")
    stream = "\n".join(commands).encode("latin-1")
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
        b"<< /Length " + str(len(stream)).encode("ascii") + b" >>\nstream\n" + stream + b"\nendstream",
    ]
    data = bytearray(b"%PDF-1.4\n")
    offsets = [0]
    for index, obj in enumerate(objects, 1):
        offsets.append(len(data))
        data.extend(f"{index} 0 obj\n".encode("ascii"))
        data.extend(obj)
        data.extend(b"\nendobj\n")
    xref = len(data)
    data.extend(f"xref\n0 {len(objects) + 1}\n".encode("ascii"))
    data.extend(b"0000000000 65535 f \n")
    for offset in offsets[1:]:
        data.extend(f"{offset:010d} 00000 n \n".encode("ascii"))
    data.extend(f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode("ascii"))
    path.write_bytes(data)


def make_docx(path):
    import docx
    document = docx.Document()
    document.add_heading("# Middleware", level=1)
    document.add_paragraph("ELI5: Middleware runs between request and response.")
    document.add_paragraph("Analogy: Like security checkpoints at an airport.")
    document.add_paragraph("Under the hood: Each middleware receives req, res, next.")
    document.add_paragraph("Where it breaks: Forgetting next() hangs the request.")
    document.add_paragraph("Teach back: Requests flow through middleware checkpoints.")
    document.add_paragraph("Question 1: What passes control onward?")
    document.add_paragraph("A) next()")
    document.add_paragraph("B) send()")
    document.add_paragraph("Answer: A")
    table = document.add_table(rows=2, cols=2)
    table.cell(0, 0).text = "Term"
    table.cell(0, 1).text = "Meaning"
    table.cell(1, 0).text = "next"
    table.cell(1, 1).text = "Continue the chain"
    document.save(path)


INTERACTIVE = """# Event Loop

ELI5: The event loop delegates I/O and resumes work when ready.

Analogy: Like a restaurant waiter sending orders to the kitchen before serving tables.

Under the hood: The event loop suspends async functions, waits for I/O completion, then resumes them.

Where it breaks: Blocking code stops progress.

Teach back: Delegated I/O keeps the loop moving.

# Middleware

ELI5: Middleware runs between request and response.

Analogy: Like airport checkpoints for identification, bags, and boarding.

Under the hood: Each middleware receives req, res, next.

Where it breaks: Forgetting next() hangs the request.

Teach back: Requests flow through checkpoints.

Question 1: What stops event-loop progress?
A) Delegated I/O
B) Blocking code
Answer: B
Why: Blocking code prevents the loop from advancing.
Level: 1

Question 2: Which middleware approach do you prefer?
A) One large function
B) Small composed functions
"""

if __name__ == "__main__":
    make_pdf(HERE / "sample.pdf")
    make_docx(HERE / "sample.docx")
    (HERE / "interactive.md").write_text(INTERACTIVE, encoding="utf-8")
    print("Fixtures written to", HERE)
