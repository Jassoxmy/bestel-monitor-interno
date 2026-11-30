"""Comprueba lecturas y envio al webhook, no entrega final en Teams/correo."""
import json
import math
import sys
import time
from pathlib import Path

def healthy(directory=Path('/app/data'), now=None):
    now = time.time() if now is None else now
    try:
        age = now - float((directory / 'last_success').read_text())
        status = json.loads((directory / 'delivery_status.json').read_text())
        checked_age = now - float(status['checked_at'])
        oldest = float(status['oldest_age']) + checked_age
        return (math.isfinite(age) and 0 <= age < 600
                and math.isfinite(checked_age) and 0 <= checked_age < 600
                and status['webhook_configured'] is True
                and status['failed'] is False
                and (status['pending'] == 0 or (math.isfinite(oldest) and 0 <= oldest < 600)))
    except (OSError, ValueError, KeyError, TypeError):
        return False

if __name__ == '__main__':
    sys.exit(0 if healthy() else 1)
