# Install guide

## Prerequisites

- **Docker Desktop 4.30+** with WSL2 backend (Windows) or Docker Engine 25+ (Linux).
- **8 GB RAM** allocated to Docker, **4 CPUs**, **25 GB disk**.
- An **OpenRouter** account → https://openrouter.ai → create API key.
- (Optional) VirusTotal, AbuseIPDB free API keys for richer enrichment.

## Step 1 — Clone / extract

Unzip this folder to a short path. Docker Desktop on Windows is unhappy with
very long paths. Recommended: `C:\soc-lab\`.

## Step 2 — Configure secrets

```bash
cp .env.example .env
```

Open `.env` and set at minimum:

| Variable                   | Value                                           |
|----------------------------|-------------------------------------------------|
| `OPENROUTER_API_KEY`       | `sk-or-v1-...` (from openrouter.ai/keys)        |
| `OPENROUTER_MODEL`         | e.g. `anthropic/claude-3.5-sonnet`              |
| `WAZUH_INDEXER_PASSWORD`   | any strong password                             |
| `WAZUH_DASHBOARD_PASSWORD` | default is `kibanaserver`                       |
| `WAZUH_API_PASSWORD`       | any strong password (matches `ossec.conf`)      |
| `THEHIVE_SECRET`           | `openssl rand -hex 64` output                   |

Leave `THEHIVE_API_KEY` empty for now — you'll fill it after first login.

## Step 3 — Generate Wazuh TLS certs

```bash
docker compose -f generate-certs.yml run --rm generator
```

This populates `wazuh/config/wazuh_indexer_ssl_certs/`.

## Step 4 — Start the stack

```bash
docker compose up -d
docker compose logs -f wazuh.manager   # watch until "INFO: Started"
```

Startup order (managed by compose):

1. `wazuh.indexer` — 30-60s
2. `wazuh.manager` — 60-90s (performs security init against indexer)
3. `wazuh.dashboard` — 60s
4. `cassandra`, `thehive-es` — 30s
5. `thehive` — 90-120s (first boot runs migrations)
6. `ai-analyst`, `target` — <10s each

Total: ~3 minutes on SSD.

## Step 5 — First-time TheHive setup

1. Open http://localhost:9000
2. Log in as `admin@thehive.local` / `secret`
3. Create an organization (e.g. `soc-lab`)
4. Create a user with role **org-admin**
5. Log out, log back in as that user
6. Settings → API key → **Create**
7. Copy the key into `.env`:
   ```
   THEHIVE_API_KEY=<pasted key>
   ```
8. `docker compose up -d ai-analyst` to reload with the new key.

## Step 6 — Verify

```bash
curl http://localhost:8080/health
# → {"status":"ok"}

curl -s http://localhost:8080/chat \
  -H 'Content-Type: application/json' \
  -d '{"prompt":"Summarize what a brute-force attack looks like in auth logs."}'
# → OpenRouter reply
```

Open Wazuh dashboard at **https://localhost** (accept self-signed cert).
Log in as `admin` / `SecretPassword1!`.

## Step 7 — Run the demo

See `docs/USAGE.md`.

## Troubleshooting

| Symptom                                   | Fix                                                                 |
|-------------------------------------------|---------------------------------------------------------------------|
| `wazuh.indexer` exits with `max_map_count`| Run `wsl -d docker-desktop sh -c "sysctl -w vm.max_map_count=262144"` |
| Ports 443/9200/9000 already in use        | Change host ports in `docker-compose.yml`                           |
| AI analyst returns `"[stub]"`             | `OPENROUTER_API_KEY` not set in `.env` — fix and `docker compose up -d ai-analyst` |
| No case created in TheHive                | `THEHIVE_API_KEY` missing; see Step 5                              |
| Target agent not registering              | `docker compose exec target /var/ossec/bin/agent-auth -m wazuh.manager` |

## Teardown

```bash
docker compose down          # stop containers, keep data
docker compose down -v       # stop and wipe volumes (fresh start)
```
