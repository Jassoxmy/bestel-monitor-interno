#!/usr/bin/env bash
set -euo pipefail
cd /opt/bestel-monitor
test -s seccomp_profile.json
sudo docker build --pull -t bestel-monitor:2.0.0 .
sudo docker compose -p bestel-monitor -f compose.yaml config --quiet
