import json
from pathlib import Path
import streamlit as st
from engine import parse, generate, scripture
from scripture_providers import api_read, local_read
import requests
import os
scripture_config = json.loads((Path(__file__).parent / "scripture-settings.json").read_text())

st.title("Kinetic Unfolder — Worship slides")
config_text = st.text_area("Section rules (JSON)", (Path(__file__).parent / "rules.json").read_text(), height=280)
bulletin = st.file_uploader("Church bulletin", type=["docx"])
provider_name = st.selectbox("Scripture provider (optional)", ["api-bible", "local", "manual", "custom"], index=["api-bible", "local", "manual", "custom"].index(scripture_config["defaultProvider"]))
token = st.text_input("API key (optional)", type="password") if provider_name == "api-bible" else ""
endpoint = st.text_input("Licensed scripture provider endpoint (HTTPS, optional)") if provider_name == "custom" else ""
if provider_name == "custom":
    token = st.text_input("Provider token (optional)", type="password")
st.caption("Without scripture retrieval or pasted text, the original bulletin reading is used.")
can_retrieve = (provider_name == "local" or
                (provider_name == "api-bible" and bool(token or os.getenv(scripture_config["providers"]["api-bible"]["apiKeyEnv"]))) or
                (provider_name == "custom" and bool(endpoint)))
if bulletin:
    try:
        config = json.loads(config_text)
        sections = parse(bulletin, config["rules"])
        translation = st.text_input("Bible translation", scripture_config["defaultTranslation"])
        hymns = {}
        readings = {}
        for i, section in enumerate(sections):
            st.write(f"{i+1}. {section.heading} ({section.action})")
            st.caption("\n".join(section.lines))
            if section.action == "scripture":
                reference = "\n".join(section.lines) or section.heading.split(":", 1)[-1]
                key = f"reading-{i}-{reference}-{translation}-{provider_name}"
                attribution_key = key + "-attribution"
                if can_retrieve and st.button("Retrieve scripture", key=key+"-fetch"):
                    try:
                        if provider_name == "api-bible":
                            text, attribution = api_read(reference, translation, scripture_config["providers"]["api-bible"], token)
                        elif provider_name == "local":
                            text, attribution = local_read(reference, translation, scripture_config["providers"]["local"]["directory"])
                        else:
                            text, attribution = scripture(reference, translation, endpoint, token)
                        st.session_state[key] = text
                        st.session_state[attribution_key] = attribution
                    except (ValueError, requests.RequestException, KeyError) as exc:
                        st.warning(f"Scripture unavailable: {exc}. Paste the reading below.")
                text = st.text_area(f"Scripture preview / manual override: {reference}", key=key)
                attribution = st.text_input("Translation / copyright attribution", value=translation, key=attribution_key)
                if text.strip():
                    readings[reference] = (text, attribution)
            if section.action == "hymn":
                file = st.file_uploader("Hymn slides", type=["pptx"], key=f"hymn-{i}")
                if file:
                    hymns[i] = file
        if st.button("Generate presentation"):
            def provider(ref, tr):
                if ref not in readings:
                    return None
                return readings[ref]
            data, warnings = generate(sections, hymns, translation, provider)
            for warning in warnings:
                st.warning(warning)
            st.download_button("Download PowerPoint", data, "worship.pptx")
    except Exception as exc:
        st.error(str(exc))
