import json
from pathlib import Path
import streamlit as st
from engine import parse, generate, scripture

st.title("Kinetic Unfolder — Worship slides")
config_text = st.text_area("Section rules (JSON)", (Path(__file__).parent / "rules.json").read_text(), height=280)
bulletin = st.file_uploader("Church bulletin", type=["docx"])
endpoint = st.text_input("Licensed scripture provider endpoint (HTTPS)")
token = st.text_input("Provider token", type="password")
if bulletin:
    try:
        config = json.loads(config_text)
        sections = parse(bulletin, config["rules"])
        translation = st.text_input("Bible translation", config.get("translation", "CEB"))
        hymns = {}
        for i, section in enumerate(sections):
            st.write(f"{i+1}. {section.heading} ({section.action})")
            st.caption("\n".join(section.lines))
            if section.action == "hymn":
                file = st.file_uploader("Hymn slides", type=["pptx"], key=f"hymn-{i}")
                if file:
                    hymns[i] = file
        if st.button("Generate presentation"):
            provider = lambda ref, tr: scripture(ref, tr, endpoint, token)
            data, warnings = generate(sections, hymns, translation, provider)
            for warning in warnings:
                st.warning(warning)
            st.download_button("Download PowerPoint", data, "worship.pptx")
    except Exception as exc:
        st.error(str(exc))
