#!/bin/bash
cd "/home/ben/Desktop/Coding Projects/Ali Express price tracker"
rm -rf venv
python3 -m venv venv
./venv/bin/python -m pip install --upgrade pip
./venv/bin/pip install streamlit playwright beautifulsoup4 matplotlib pillow pandas openai
./venv/bin/playwright install chromium
echo "Setup complete!"
