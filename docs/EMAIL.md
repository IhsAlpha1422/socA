# Email dispatch (AI-generated incident reports)

Every non-benign incident triggers an automatic email containing the full
AI analysis — verdict, severity, MITRE mapping, **remediation plan**, and
the raw log.

## What the email contains

- Subject : `[SEV] SOC incident — rule 100001: Brute-force SSH détectée...`
- Body (HTML + plaintext) :
  - Rule + agent info
  - AI verdict + confidence
  - MITRE ATT&CK techniques
  - **Résumé** (2-4 sentences in French)
  - **Plan de remédiation** — 3-6 numbered actionable steps
  - Enrichment data (VirusTotal / AbuseIPDB)
  - First 1200 chars of the raw log
  - Link/ID of the TheHive case

## Configure SMTP

Edit `.env` and set:

```bash
SMTP_HOST=smtp.gmail.com      # or smtp.office365.com, sandbox.smtp.mailtrap.io, ...
SMTP_PORT=587                 # 587 = STARTTLS, 465 = SSL
SMTP_USER=you@example.com
SMTP_PASSWORD=app_password    # Gmail: use an App Password, not your real one
SMTP_FROM=soc-lab@example.com # optional; defaults to SMTP_USER
SMTP_TO=analyst@example.com   # comma-separated for multiple recipients
SMTP_USE_TLS=true             # false only for Mailtrap port 2525 / local relays
```

Then : `docker compose up -d ai-analyst` to reload.

### Gmail specifics

1. Enable 2-factor on your Google account.
2. Generate an [App Password](https://myaccount.google.com/apppasswords).
3. Use that 16-char password in `SMTP_PASSWORD`.

### Mailtrap (safe for testing)

```bash
SMTP_HOST=sandbox.smtp.mailtrap.io
SMTP_PORT=2525
SMTP_USER=<mailtrap inbox user>
SMTP_PASSWORD=<mailtrap inbox password>
SMTP_USE_TLS=true
```

Emails land in your Mailtrap sandbox — nothing leaves the lab.

## Disable email

Leave `SMTP_HOST` empty. The analyst logs `SMTP not configured — skipping
email` and continues normally.

## Test manually

Once the stack is running and `.env` is filled, POST a fake alert:

```bash
curl -X POST http://localhost:8080/webhook \
  -H 'Content-Type: application/json' \
  -d '{
    "rule": {"id":"100001","level":10,"description":"Brute-force SSH test"},
    "agent": {"name":"target","ip":"172.18.0.5"},
    "data": {"srcip":"203.0.113.42","user":"alice"},
    "full_log":"Failed password for alice from 203.0.113.42 port 52234 ssh2"
  }'
```

The response JSON has an `"email"` field; the analyst logs also show
`incident email sent to …`. Check the destination inbox.

## Troubleshooting

| Symptom                              | Cause                                                   |
|--------------------------------------|---------------------------------------------------------|
| `smtp_not_configured`                | `SMTP_HOST` or credentials empty in `.env`              |
| `SMTPAuthenticationError`            | Bad password (Gmail needs App Password, not real pw)    |
| `[SSL: WRONG_VERSION_NUMBER]`        | Port/TLS mismatch — try `SMTP_PORT=465 SMTP_USE_TLS=false` |
| Timeouts                             | Firewall blocks outbound 587; try 465 or Mailtrap       |
| Landing in spam                      | Normal for lab; use a real domain for production        |
