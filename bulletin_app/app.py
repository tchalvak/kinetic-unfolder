import json
from html import escape
from pathlib import Path
import streamlit as st
from engine import parse, generate, scripture, consolidate
from capabilities import settings, modernize, bind_hymns, matches

st.title("Kinetic Unfolder — Worship slides")
st.caption("Technical data — section recognition and processing rules")
config_text = st.text_area("Section rules (JSON)", (Path(__file__).parent / "rules.json").read_text(), height=120)
inputs = settings("input_settings.json")
st.markdown("**Words per slide**")
for entry in inputs["word_limits"]:
    label = ", ".join(entry.get("sections", []) + [a.title() + " (category)" for a in entry.get("actions", [])])
    st.write(f"{label}: {entry['max_words']} words")
st.caption("Other sections use the existing character limit unless configured otherwise. Single-slide sections bypass pagination.")
bulletin = st.file_uploader("Church bulletin", type=["doc", "docx"])
announcements = st.file_uploader("Announcements", type=["ppt", "pptx"])
files = st.file_uploader("Optional hymn files in bulletin order", type=["ppt", "pptx"], accept_multiple_files=True)
endpoint = st.text_input("Optional Licensed scripture provider endpoint (HTTPS)")
token = st.text_input("Optional Provider token", type="password")
if bulletin:
    try:
        config = json.loads(config_text)
        sections = consolidate(parse(modernize(bulletin, bulletin.name), config["rules"]), config.get("consolidation", []))
        outputs = settings("output_settings.json")
        eligible = list(dict.fromkeys(s.heading for s in sections if s.action != "skip"))
        defaults = [heading for heading in eligible
                    if matches(heading, outputs.get("blank_slide_before_sections", []))]
        selected = st.multiselect("Insert blank slide before", eligible, default=defaults,
                                  help="Adds a header-only slide before the selected section, without removing its content.")
        outputs["blank_slide_before_sections"] = []
        outputs["blank_slide_before_exact_headings"] = selected
        translation = st.text_input("Bible translation", config.get("translation", "CEB"))
        hymns = bind_hymns(sections, [modernize(f, f.name) for f in files], inputs["max_hymns"])
        category_colors = {
            "text": ("#e2e8f0", "#334155"),
            "hymn": ("#dbeafe", "#1e40af"),
            "scripture": ("#ede9fe", "#5b21b6"),
            "supplement": ("#d1fae5", "#065f46"),
            "skip": ("#fef3c7", "#92400e"),
        }
        st.caption("Colored badges indicate processing categories, not bulletin content.")
        for i, section in enumerate(sections):
            background, foreground = category_colors.get(section.action, category_colors["text"])
            st.markdown(
                f'<div>{i+1}. {escape(section.heading)} '
                f'<span style="background:{background};color:{foreground};'
                f'border-radius:0.35rem;padding:0.15rem 0.45rem;font-size:0.8em;'
                f'font-weight:600;white-space:nowrap;">({escape(section.action)})</span></div>',
                unsafe_allow_html=True,
            )
            st.caption("\n".join(section.lines))
        if st.button("Generate presentation"):
            provider = lambda ref, tr: scripture(ref, tr, endpoint, token)
            supplements = {"announcements": modernize(announcements, announcements.name)} if announcements else {}
            data, warnings = generate(sections, hymns, translation, provider, supplements, input_config=inputs, output_config=outputs)
            for warning in warnings:
                st.warning(warning)
            st.download_button("Download PowerPoint", data, "worship.pptx")
    except Exception as exc:
        st.error(str(exc))
