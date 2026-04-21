# Shuffle playbooks (optional)

The AI Analyst already runs equivalent playbooks in-process (see
`ai-analyst/app/playbooks.py`). The JSON files under `workflows/` are
drop-in skeletons if you want to stand up Shuffle separately and import
them for a more "traditional" SOAR view.

Cahier des charges §5.3 requires ≥5 playbooks. Provided:

| # | Name                       | Trigger rule(s)       | Action                             |
|---|----------------------------|-----------------------|------------------------------------|
| 1 | enrich_ip.json             | 100001, 100003        | VirusTotal + AbuseIPDB IP lookup   |
| 2 | block_ip.json              | 100012 (compromise)   | Push IP to firewall blocklist      |
| 3 | notify_analyst.json        | any level >= 10       | Webhook + email                    |
| 4 | analyze_hash.json          | 100009 (download)     | VirusTotal hash lookup             |
| 5 | isolate_host.json          | 100012, 100006        | Mark host isolated (simulation)    |

## Run Shuffle separately

```bash
git clone https://github.com/Shuffle/Shuffle
cd Shuffle && docker compose up -d
# UI: http://localhost:3001  (default admin/admin, change on first login)
# Workflows -> Import -> pick files from ./workflows/
```

Then in TheHive, add a responder that calls the Shuffle webhook URL.
