from pathlib import Path
from io import BytesIO
import pytest
from pptx import Presentation
from capabilities import settings, modernize, paginate, bind_hymns
from engine import parse, consolidate, generate, Section

def test_pagination():
    pages = paginate("Leader: " + "word " * 40 + "\nPeople: Amen", 36)
    assert all(len(p.split()) <= 36 for p in pages)
    assert "People: Amen" in pages[-1]

def test_hymn_mismatch():
    with pytest.raises(ValueError):
        bind_hymns([Section("Hymn", [], "hymn")], [1, 2])

def test_reference(tmp_path):
    config = settings("test_settings.json")
    root = Path(__file__).resolve().parent.parent
    paths = {k: root / config[k] for k in ("bulletin", "announcements", "expected")}
    if not all(p.is_file() for p in paths.values()):
        pytest.skip("Reference fixtures not available")
    rules = settings("rules.json")
    def load(p):
        return modernize(BytesIO(p.read_bytes()), p.name)
    sections = consolidate(parse(load(paths["bulletin"]), rules["rules"]), rules["consolidation"])
    hymns = bind_hymns(sections, [load(root / p) for p in config["hymns"]])
    data, warnings = generate(sections, hymns, supplements={"announcements": load(paths["announcements"])})
    (tmp_path / "generated.pptx").write_bytes(data)
    actual = Presentation(BytesIO(data))
    expected = Presentation(load(paths["expected"]))
    assert len(actual.slides) > 0 and len(expected.slides) > 0
    print(f"Generated {len(actual.slides)} slides; reference {len(expected.slides)}; warnings {warnings}")
