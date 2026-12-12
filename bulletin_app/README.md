# Bulletin to worship slides

Run locally with Python 3.10+:

    pip install -r bulletin_app/requirements.txt
    streamlit run bulletin_app/app.py

Run tests: pytest bulletin_app

Upload a DOCX, edit the JSON rules, attach a PPTX for each detected hymn, and generate a 16:9 presentation. Rules are first-match case-insensitive regular expressions on whole paragraphs; Word Heading styles also delimit sections. Actions: text, hymn, scripture, skip. Unmatched headings default to text. Missing supplementary content produces a warning and bulletin-text fallback.

Scripture defaults to CEB. Configure your authorized HTTPS provider or adapter implementing GET with reference and translation query parameters, optional bearer token, and JSON response {"text":"...","attribution":"..."}. This is an integration contract, not an existing CEB service. Obtain appropriate translation permissions and configure required attribution before use. No copyrighted scripture is bundled.

Initial limitations: paragraph-only DOCX extraction (no tables/text boxes), hymn text extraction rather than original slide cloning, whitespace-based pagination, no automatic reference parsing beyond section body or colon-delimited heading, no persisted rules or visual layout editor. Real bulletin fixtures and licensed provider integration are next steps. Run locally with trusted files and endpoints.
