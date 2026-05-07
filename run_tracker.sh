#!/bin/bash
DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$DIR"

if [ -f .env ]; then
    export $(grep -v '^#' .env | xargs)
fi

./venv/bin/streamlit run tracker.py
