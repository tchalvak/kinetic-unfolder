import re
from dataclasses import dataclass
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

def parse(source, rules):
    sections = []
    current = Section("Bulletin", [], "text")
    for p in Document(source).paragraphs:
        value = p.text.strip()
        if not value:
            continue
        rule = next((r for r in rules if re.search(r["heading"], value, re.I)), None)
        if rule or p.style.name.startswith("Heading"):
            if current.lines or current.heading != "Bulletin":
                sections.append(current)
            current = Section(value, [], rule["action"] if rule else "text")
        else:
            current.lines.append(value)
    if current.lines or current.heading != "Bulletin":
        sections.append(current)
    return sections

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

def generate(sections, hymns, translation="CEB", provider=None):
    deck = Presentation()
    deck.slide_width, deck.slide_height = Inches(13.333), Inches(7.5)
    warnings = []
    def add(title, body):
        slide = deck.slides.add_slide(deck.slide_layouts[6])
        for value, y, height, size in [(title, .35, 1.2, 30), (body, 1.7, 5.3, 32)]:
            box = slide.shapes.add_textbox(Inches(.65), Inches(y), Inches(12), Inches(height))
            frame = box.text_frame
            frame.word_wrap = True
            frame.text = value
            for p in frame.paragraphs:
                p.font.size = Pt(size)
    for i, section in enumerate(sections):
        if section.action == "skip":
            continue
        body = "\n".join(section.lines)
        if section.action == "hymn":
            if i in hymns:
                for lyric in hymn_text(hymns[i]):
                    for paragraph in chunks(lyric):
                        add(section.heading, paragraph)
                continue
            warnings.append(f"Missing hymn file: {section.heading}")
        elif section.action == "scripture":
            reference = body or section.heading.split(":", 1)[-1]
            try:
                reading = provider(reference, translation) if provider is not None else None
                if reading is None:
                    add(section.heading, body)
                    continue
                text, attribution = reading
                for paragraph in chunks(text):
                    add(f"{reference} — {attribution}", paragraph)
                continue
            except (ValueError, requests.RequestException) as exc:
                warnings.append(f"Scripture unavailable: {reference} ({exc})")
        elif section.action != "text":
            raise ValueError(f"Unknown action: {section.action}")
        for paragraph in chunks(body) or [""]:
            add(section.heading, paragraph)
    output = BytesIO()
    deck.save(output)
    return output.getvalue(), warnings
