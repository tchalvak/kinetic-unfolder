import json
import re
import subprocess
import tempfile
from pathlib import Path
from io import BytesIO

ROOT = Path(__file__).parent

def settings(name):
    return json.loads((ROOT / name).read_text())

def matches(heading, names):
    heading = re.sub(r"^[\s*]+", "", heading)
    return any(re.match(r"^" + re.escape(n) + r"\b", heading, re.I) for n in names)

def section_setting(heading, entries, key, default):
    return next((e[key] for e in entries if matches(heading, e["sections"])), default)

def word_limit(section, entries):
    # Named section overrides take precedence over category defaults.
    for entry in entries:
        if matches(section.heading, entry.get("sections", [])):
            return entry["max_words"]
    return next((entry["max_words"] for entry in entries
                 if section.action in entry.get("actions", [])), None)

def paginate(text, limit):
    if limit < 1:
        raise ValueError("Word limit must be positive")
    pages, lines, count = [], [], 0
    for line in text.splitlines():
        words = line.split()
        while words:
            if count and len(words) > limit - count:
                pages.append("\n".join(lines))
                lines, count = [], 0
            part, words = words[:limit], words[limit:]
            lines.append(" ".join(part))
            count += len(part)
    if lines:
        pages.append("\n".join(lines))
    return pages or [""]

def limit_sentences(text, limit):
    if limit < 0:
        raise ValueError("Sentence limit cannot be negative")
    return "\n".join(re.split(r"(?<=[.!?])\s+|\n+", text.strip())[:limit])

def modernize(source, name):
    suffix = Path(name).suffix.lower()
    if suffix not in (".doc", ".ppt"):
        source.seek(0)
        return source
    target = {".doc": "docx", ".ppt": "pptx"}[suffix]
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        path = root / ("input" + suffix)
        source.seek(0)
        path.write_bytes(source.read())
        subprocess.run(["soffice", "-env:UserInstallation=" + (root / "profile").as_uri(),
                        "--headless", "--convert-to", target, "--outdir", directory, str(path)],
                       check=True, timeout=60, capture_output=True)
        return BytesIO((root / ("input." + target)).read_bytes())

def bind_hymns(sections, files, maximum=7):
    indices = [i for i, s in enumerate(sections) if s.action == "hymn"]
    if len(files) > maximum:
        raise ValueError(f"At most {maximum} hymn files allowed")
    if files and len(files) != len(indices):
        raise ValueError(f"Uploaded {len(files)} hymn files but bulletin lists {len(indices)} hymns")
    return dict(zip(indices, files))
