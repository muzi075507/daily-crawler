"""Small HTTP helper: GET JSON with retries.

Daily unattended runs must survive transient network flakes (a dropped
connection, a 5xx), so every collector goes through here: up to 3
attempts with backoff before giving up.
"""

import json
import time
import urllib.request


def get_json(url, headers, retries=3, timeout=20):
    last_error = None
    for attempt in range(1, retries + 1):
        try:
            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return json.load(resp)
        except Exception as e:  # noqa: BLE001 - retry, then re-raise
            last_error = e
            if attempt < retries:
                time.sleep(2 ** attempt)
    raise last_error
