import re
from dataclasses import dataclass, field
from capabilities import settings, matches, section_setting, paginate, limit_sentences, word_limit
from io import BytesIO
from docx import Document
from pptx import Presentation
from pptx.util import Inches, Pt
import requests

@dataclass
class Section:
    heading: str
    lines: list[str]
    action: str
    images: list = field(default_factory=list)
    rule: dict = field(default_factory=dict)

def unknown_heading(value):
    # Conservative fallback for unstyled uppercase bulletin headings.
    value = value.lstrip("* ").strip()
    letters = [c for c in value if c.isalpha()]
    return (len(letters) >= 3 and all(c.isupper() for c in letters)
            and len(value.split()) <= 12 and not value.endswith((".", "!", "?"))
            and not re.match(r"^(?:L|P|ALL|LEADER|PEOPLE|RESPONSE)\s*:", value))

def parse(source, rules):
    sections = []
    current = Section("Bulletin", [], "text")
    doc = Document(source)
    pending = []
    for p in doc.paragraphs:
        for blip in p._p.xpath('.//a:blip'):
            rid = blip.get('{http://schemas.openxmlformats.org/officeDocument/2006/relationships}embed')
            if rid:
                pending.append(doc.part.related_parts[rid].blob)
        value = p.text.strip()
        if not value:
            continue
        if current.rule.get("consume_remaining"):
            current.lines.append(value)
            continue
        heading_value = re.sub(r"^[\s*]+", "", value)
        rule = next((r for r in rules if re.search(r["heading"], heading_value, re.I) or re.search(r["heading"], value, re.I)), None)
        if current.action == "hymn" and not rule and re.search(current.rule.get("end_after", r"\bverses?\b"), value, re.I):
            current.lines.append(value)
            sections.append(current)
            current = Section("Bulletin", [], "text")
            continue
        if rule or p.style.name.startswith("Heading") or unknown_heading(value):
            if current.lines or current.heading != "Bulletin":
                sections.append(current)
            current = Section(value, [], rule["action"] if rule else "text", pending, rule or {})
            pending = []
        else:
            current.lines.append(value)
        if current.action == "hymn" and re.search(current.rule.get("end_after", r"\bverses?\b"), value, re.I):
            sections.append(current)
            current = Section("Bulletin", [], "text")
    if current.lines or current.heading != "Bulletin":
        sections.append(current)
    return sections


def consolidate(sections, rules):
    result = []
    i = 0
    while i < len(sections):
        for rule in rules:
            names = rule["sections"]
            group = sections[i:i+len(names)]
            if len(group) == len(names) and all(matches(s.heading, [n]) for s, n in zip(group, names)):
                result.append(Section(rule["title"], [line for s in group for line in [s.heading.replace("*", "").strip() if s.action != "hymn" else s.heading, *s.lines]], "text", group[0].images if rule.get("include_preceding_image") else [], {"single_slide": True}))
                i += len(names)
                break
        else:
            result.append(sections[i])
            i += 1
    return result

def chunks(text, limit=240):
    words = text.split()
    result, line = [], ""
    for word in words:
        if line and len(line) + len(word) + 1 > limit:
            result.append(line)
            line = ""
        line = (line + " " + word).strip()
    if line:
        result.append(line)
    return result

def scripture(reference, translation, endpoint, token=""):
    if not endpoint:
        raise ValueError("Configure a licensed scripture provider endpoint.")
    response = requests.get(endpoint, params={"reference": reference, "translation": translation},
                            headers={"Authorization": "Bearer " + token} if token else {},
                            timeout=20)
    response.raise_for_status()
    data = response.json()
    if not isinstance(data.get("text"), str) or not data["text"].strip():
        raise ValueError("Provider returned no scripture text.")
    return data["text"], data.get("attribution", translation)

def hymn_text(source):
    for slide in Presentation(source).slides:
        text = "\n".join(s.text for s in slide.shapes if s.has_text_frame and s.text.strip())
        if text:
            yield text

def generate(sections, hymns, translation="CEB", provider=None, supplements=None, input_config=None, output_config=None):
    input_config = input_config or settings("input_settings.json")
    output_config = output_config or settings("output_settings.json")
    supplements = supplements or {}
    deck = Presentation()
    deck.slide_width, deck.slide_height = Inches(13.333), Inches(7.5)
    warnings = []
    def add(title, body, images=(), show_title=True, preserve_asterisks=False):
        if not preserve_asterisks:
            title = title.replace("*", "").strip()
        slide = deck.slides.add_slide(deck.slide_layouts[6])
        minimum = section_setting(title, output_config["minimum_font_sizes"], "points", 0)
        width = 7.5 if images else 12
        if images:
            slide.shapes.add_picture(BytesIO(images[-1]), Inches(8.5), Inches(1.7), width=Inches(4))
        boxes = [(title, .35, 1.2, 30), (body, 1.7, 5.3, 32)] if show_title else [(body, .35, 6.65, 32)]
        for value, y, height, size in boxes:
            box = slide.shapes.add_textbox(Inches(.65), Inches(y), Inches(width), Inches(height))
            frame = box.text_frame
            frame.word_wrap = True
            frame.text = value
            for p in frame.paragraphs:
                p.font.size = Pt(max(size, minimum))
    for i, section in enumerate(sections):
        if section.action == "skip":
            continue
        if (matches(section.heading, output_config.get("blank_slide_before_sections", []))
                or section.heading in output_config.get("blank_slide_before_exact_headings", [])):
            add(section.heading, "", preserve_asterisks=section.action == "hymn")
        body = "\n".join(section.lines)
        limit = word_limit(section, input_config["word_limits"])
        if section.action == "hymn":
            if i in hymns:
                for lyric in hymn_text(hymns[i]):
                    for paragraph in (paginate(lyric, limit) if limit is not None else chunks(lyric)):
                        add(section.heading, paragraph, show_title=False)
                continue
            warnings.append(f"Missing hymn file: {section.heading}")
        elif section.action == "supplement":
            source = supplements.get(section.rule.get("source"))
            if source:
                source.seek(0)
                body = "\n".join(hymn_text(source))
            else:
                warnings.append(f"Missing supplementary file: {section.heading}")
            if section.rule.get("sentence_limit"):
                body = limit_sentences(body, output_config[section.rule["sentence_limit"]])
        elif section.action == "scripture":
            reference = body or section.heading.split(":", 1)[-1]
            try:
                if provider is None:
                    raise ValueError("No scripture provider configured")
                text, attribution = provider(reference, translation)
                for paragraph in (paginate(text, limit) if limit is not None else chunks(text)):
                    add(f"{reference} — {attribution}", paragraph)
                continue
            except (ValueError, requests.RequestException) as exc:
                warnings.append(f"Warning: Scripture source unavailable: {reference} ({exc}) or add it manually")
        elif section.action != "text":
            raise ValueError(f"Unknown action: {section.action}")
        pages = [body] if section.rule.get("single_slide") else paginate(body, limit) if limit is not None else chunks(body) or [""]
        for paragraph in pages:
            add(section.heading, paragraph, section.images, preserve_asterisks=section.action == "hymn")
    output = BytesIO()
    deck.save(output)
    return output.getvalue(), warnings
