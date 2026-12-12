#!/usr/bin/env bash
#

set -euo pipefail
IFS=$'\n\t'

source .venv/bin/activate

streamlit run bulletin_app/app.py