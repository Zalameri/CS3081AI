#!/bin/bash
set -e
cd "$(dirname "$0")"
if [ ! -d .venv ]; then python3 -m venv .venv; fi
. .venv/bin/activate
python -m pip install -r requirements-local.txt
printf '\nAquaGent local demo: http://127.0.0.1:8000\nPress Control-C to stop.\n\n'
exec python -m uvicorn app:app --host 127.0.0.1 --port 8000
