import json
from pathlib import Path
import streamlit as st
from engine import parse, generate, scripture, consolidate
from capabilities import settings, modernize, bind_hymns

st.title("Kinetic Unfolder — Worship slides")
config_text = st.text_area("Section rules (JSON)", (Path(__file__).parent / "rules.json").read_text(), height=280)
bulletin = st.file_uploader("Church bulletin", type=["doc", "docx"])
announcements = st.file_uploader("Announcements", type=["ppt", "pptx"])
files = st.file_uploader("Optional hymn files in bulletin order", type=["ppt", "pptx"], accept_multiple_files=True)
endpoint = st.text_input("Optional Licensed scripture provider endpoint (HTTPS)")
token = st.text_input("Optional Provider token", type="password")
if bulletin:
    try:
        config = json.loads(config_text)
        inputs = settings("input_settings.json")
        sections = consolidate(parse(modernize(bulletin, bulletin.name), config["rules"]), config.get("consolidation", []))
        translation = st.text_input("Bible translation", config.get("translation", "CEB"))
        hymns = bind_hymns(sections, [modernize(f, f.name) for f in files], inputs["max_hymns"])
        for i, section in enumerate(sections):
            st.write(f"{i+1}. {section.heading} ({section.action})")
            st.caption("\n".join(section.lines))
        if st.button("Generate presentation"):
            provider = lambda ref, tr: scripture(ref, tr, endpoint, token)
            supplements = {"announcements": modernize(announcements, announcements.name)} if announcements else {}
            data, warnings = generate(sections, hymns, translation, provider, supplements)
            for warning in warnings:
                st.warning(warning)
            st.download_button("Download PowerPoint", data, "worship.pptx")
    except Exception as exc:
        st.error(str(exc))
