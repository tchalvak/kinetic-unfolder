#!/usr/bin/env bash
#

set -euo pipefail
IFS=$'\n\t'

source .venv/bin/activate

python -m pytest bulletin_app