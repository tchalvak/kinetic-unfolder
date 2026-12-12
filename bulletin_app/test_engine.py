from io import BytesIO
from docx import Document
from pptx import Presentation
from engine import parse, generate

def test_pipeline():
    doc = Document()
    doc.add_heading("Welcome", 1)
    doc.add_paragraph("Welcome everyone")
    doc.add_heading("Scripture", 1)
    doc.add_paragraph("John 1:1")
    source = BytesIO()
    doc.save(source)
    source.seek(0)
    sections = parse(source, [{"heading": "^Scripture", "action": "scripture"}])
    data, warnings = generate(sections, {}, provider=lambda ref, tr: ("Example scripture", tr))
    assert not warnings
    assert len(Presentation(BytesIO(data)).slides) == 2

def test_missing_provider():
    from engine import Section
    data, warnings = generate([Section("Scripture", ["John 1:1"], "scripture")], {})
    assert warnings
    assert len(Presentation(BytesIO(data)).slides) == 1
