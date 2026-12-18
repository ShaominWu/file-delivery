#!/bin/bash
set -eu
cd "$(dirname "$0")/.."
test -x venv/bin/python
test -f config/clients.json
test -f tools/.env
mkdir -p logs "$HOME/Library/LaunchAgents"
venv/bin/python mac_setup/install_hourly.py
