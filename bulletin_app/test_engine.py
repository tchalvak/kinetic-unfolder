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


def test_hymn_boundaries_and_postlude():
    import json
    from pathlib import Path
    rules = json.loads(Path(__file__).with_name("rules.json").read_text())["rules"]
    doc = Document()
    for title, marker in [("* opening hymn", "(Verses 1, 2, & 4)"), ("  * Prayer Hymn", "(All verses)"), ("CHOIR ANTHEM", "(Verses *)"), ("Hymn Of Response", "(all verses)  220")]:
        doc.add_paragraph(title)
        doc.add_paragraph("Song title")
        doc.add_paragraph(marker)
        doc.add_paragraph("PASTORAL PRAYER/LORD'S PRAYER")
        doc.add_paragraph("Prayer content")
    doc.add_paragraph("Postlude")
    long_text = "remaining content " * 100
    doc.add_paragraph(long_text)
    doc.add_paragraph("ANNOUNCEMENTS")
    doc.add_paragraph("Final notice")
    source = BytesIO()
    doc.save(source)
    source.seek(0)
    sections = parse(source, rules)
    assert len(sections) == 9
    assert sum(s.action == "hymn" for s in sections) == 4
    assert all(s.lines[-1].lower().find("verses") >= 0 for s in sections if s.action == "hymn")
    assert sections[1].heading == "PASTORAL PRAYER/LORD'S PRAYER"
    assert sections[-1].lines[-2:] == ["ANNOUNCEMENTS", "Final notice"]
    from capabilities import settings
    output_config = settings("output_settings.json")
    output_config["blank_slide_before_sections"] = []
    data, _ = generate([sections[-1]], {}, output_config=output_config)
    slides = Presentation(BytesIO(data)).slides
    assert len(slides) == 1
    assert "Final notice" in slides[0].shapes[1].text


def test_anthem_without_verses_and_starred_headings():
    import json
    from pathlib import Path
    from capabilities import matches
    rules = json.loads(Path(__file__).with_name("rules.json").read_text())["rules"]
    doc = Document()
    # This creates the paragraphs to then parse through
    for line in ["* CHOIR ANTHEM", 
                 "Song title", 
                 "* PASTORAL PRAYER/LORD'S PRAYER", "Prayer text", "* MOMENT OF REFLECTION", 
                 "Reflection text", "* Scripture", "Isaiah 61:1-4, 8-11", "* Postlude", 
                 "Closing music"]:
        doc.add_paragraph(line)
    source = BytesIO()
    doc.save(source)
    source.seek(0)
    sections = parse(source, rules)
    assert [s.heading for s in sections] == ["* CHOIR ANTHEM", 
                                             "* PASTORAL PRAYER/LORD'S PRAYER", 
                                             "* MOMENT OF REFLECTION", 
                                             "* Scripture", "* Postlude"]
    assert [s.action for s in sections] == ["hymn", "text", "text", "scripture", "text"]
    assert sections[0].lines == ["Song title"]
    assert sections[1].lines == ["Prayer text"]
    assert sections[2].lines == ["Reflection text"]
    assert sections[3].lines == ["Isaiah 61:1-4, 8-11"]
    assert sections[4].rule["consume_remaining"]
    assert matches("* Call to Worship", ["Call to Worship"])


def test_hymn_lyrics_without_repeated_heading():
    from engine import Section
    hymn = Presentation()
    for lyric in ["First verse", "Second verse"]:
        slide = hymn.slides.add_slide(hymn.slide_layouts[6])
        from pptx.util import Inches
        slide.shapes.add_textbox(Inches(1), Inches(1), Inches(5), Inches(2)).text = lyric
    source = BytesIO()
    hymn.save(source)
    source.seek(0)
    data, warnings = generate([Section("Opening Hymn: Example", [], "hymn")], {0: source})
    assert not warnings
    slides = Presentation(BytesIO(data)).slides
    assert len(slides) == 2
    for slide, lyric in zip(slides, ["First verse", "Second verse"]):
        assert [s.text for s in slide.shapes if s.has_text_frame] == [lyric]


def test_hymn_category_word_limit():
    from engine import Section
    from capabilities import settings, word_limit
    from pptx.util import Inches
    config = settings("input_settings.json")
    section = Section("* Choir Anthem", [], "hymn")
    assert word_limit(section, config["word_limits"]) == 100
    hymn = Presentation()
    slide = hymn.slides.add_slide(hymn.slide_layouts[6])
    slide.shapes.add_textbox(Inches(1), Inches(1), Inches(5), Inches(2)).text = " ".join(["lyric"] * 101)
    source = BytesIO()
    hymn.save(source)
    source.seek(0)
    data, warnings = generate([section], {0: source}, input_config=config)
    assert not warnings
    slides = Presentation(BytesIO(data)).slides
    assert [len(s.shapes[0].text.split()) for s in slides] == [100, 1]
    assert word_limit(section, [{"sections": ["Choir Anthem"], "max_words": 50}, {"actions": ["hymn"], "max_words": 100}]) == 50


def test_output_heading_asterisks():
    from engine import Section
    data, _ = generate([Section("* Call to Worship", ["Response *"], "text"), Section("* Opening Hymn", ["Song"], "hymn")], {})
    slides = Presentation(BytesIO(data)).slides
    assert slides[0].shapes[0].text == "Call to Worship"
    assert slides[0].shapes[1].text == "Response *"
    assert slides[1].shapes[0].text == "* Opening Hymn"


def test_blank_slide_before_section():
    from engine import Section
    from capabilities import settings
    config = settings("output_settings.json")
    sections = [Section("Welcome", ["Welcome text"], "text"),
                Section("* POSTLUDE", ["Closing music"], "text", rule={"single_slide": True})]
    data, _ = generate(sections, {}, output_config=config)
    slides = Presentation(BytesIO(data)).slides
    assert len(slides) == 3
    assert [s.text for s in slides[1].shapes if s.has_text_frame] == ["POSTLUDE", ""]
    assert [s.text for s in slides[2].shapes if s.has_text_frame] == ["POSTLUDE", "Closing music"]
    config["blank_slide_before_sections"] = []
    data, _ = generate(sections, {}, output_config=config)
    assert len(Presentation(BytesIO(data)).slides) == 2
