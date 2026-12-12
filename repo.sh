#!/usr/bin/env bash
#

set -euo pipefail
IFS=$'\n\t'


#!/bin/bash

URL="https://github.com/tchalvak/kinetic-unfolder/pulls"

# Launch in the background, detach from the terminal, and suppress output
nohup xdg-open "$URL" >/dev/null 2>&1 &

# Exit the script immediately
exit 0
