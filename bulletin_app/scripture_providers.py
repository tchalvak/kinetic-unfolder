import json
import os
import re
from pathlib import Path
import requests

def reference_parts(reference):
    match = re.fullmatch(r"\s*(.+?)\s+(\d+):([\d,\s–-]+)\s*", reference)
    if not match:
        raise ValueError("Use Book chapter:verse, e.g. Isaiah 61:1-4, 8-11")
    book, chapter, ranges = match.groups()
    verses = []
    for part in ranges.replace("–", "-").split(","):
        ends = part.strip().split("-")
        if len(ends) > 2 or not all(x.isdigit() for x in ends):
            raise ValueError("Invalid verse range")
        start, end = int(ends[0]), int(ends[-1])
        if not 1 <= start <= end <= 200:
            raise ValueError("Invalid verse range")
        verses.extend(range(start, end+1))
    return book, chapter, verses

def local_read(reference, translation, directory):
    if not re.fullmatch(r"[A-Za-z0-9_-]+", translation):
        raise ValueError("Invalid translation")
    path = Path(directory) / (translation + ".json")
    if not path.is_file():
        raise ValueError("Local translation file not found: " + str(path))
    data = json.loads(path.read_text())
    book, chapter, verses = reference_parts(reference)
    try:
        return "\n".join(data["books"][book][chapter][str(v)] for v in verses), data["attribution"]
    except KeyError as exc:
        raise ValueError("Local Bible is missing requested text or attribution") from exc

def api_read(reference, translation, config, key=None):
    key = key or os.getenv(config["apiKeyEnv"])
    if not key:
        raise ValueError("Set " + config["apiKeyEnv"] + " or paste scripture manually.")
    base = "https://api.scripture.api.bible/v1"
    def get(path, **params):
        response = requests.get(base + path, headers={"api-key": key}, params=params, timeout=20)
        response.raise_for_status()
        return response.json()["data"]
    bible_id = config.get("bibleIds", {}).get(translation)
    if not bible_id:
        matches = [b for b in get("/bibles") if b.get("abbreviation","").casefold() == translation.casefold()]
        if len(matches) != 1:
            raise ValueError("Translation unavailable or ambiguous; configure an authorized Bible ID.")
        bible_id = matches[0]["id"]
    book, chapter, verses = reference_parts(reference)
    books = get(f"/bibles/{bible_id}/books")
    matches = [b for b in books if book.casefold() in (b.get("name","").casefold(), b.get("nameLong","").casefold(), b.get("abbreviation","").casefold())]
    if len(matches) != 1:
        raise ValueError("Book not found: " + book)
    book_id = matches[0]["id"]
    passages = [get(f"/bibles/{bible_id}/verses/{book_id}.{chapter}.{v}", **{"content-type":"text","include-verse-numbers":"false"}) for v in verses]
    info = get(f"/bibles/{bible_id}")
    attribution = info.get("copyright") or info.get("name")
    if not attribution:
        raise ValueError("Provider did not supply attribution")
    return "\n".join(p["content"].strip() for p in passages), attribution
