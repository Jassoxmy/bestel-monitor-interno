#!/usr/bin/env bash
set -euo pipefail
cd /opt/bestel-monitor
sudo docker compose -p bestel-monitor -f compose.yaml run --rm --no-deps bestel-monitor python monitor_bestel.py --diagnostic
