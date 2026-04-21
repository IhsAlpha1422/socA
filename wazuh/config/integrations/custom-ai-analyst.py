#!/var/ossec/framework/python/bin/python3
"""
Wazuh custom integration — forwards matched alerts to the AI Analyst webhook.
Invoked by Wazuh manager via <integration>custom-ai-analyst</integration>.
Args (positional, Wazuh convention):
  1: path to the alert JSON file
  2: API key (unused here)
  3: hook URL (e.g. http://ai-analyst:8080/webhook)
"""
import json
import sys

import urllib.request


def main():
    if len(sys.argv) < 4:
        return
    alert_path, _api_key, hook_url = sys.argv[1], sys.argv[2], sys.argv[3]
    with open(alert_path, "r") as f:
        alert = json.load(f)
    req = urllib.request.Request(
        hook_url,
        data=json.dumps(alert).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        urllib.request.urlopen(req, timeout=10).read()
    except Exception:
        # never block Wazuh on integration failure
        pass


if __name__ == "__main__":
    main()
