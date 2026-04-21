# SOC Lab — Intelligent SOC with AI-driven response

End-to-end open-source SOC lab fulfilling the PFA *cahier des charges*:
**Wazuh** (SIEM) + **TheHive** (IR) + **AI Analyst** (OpenRouter-powered SOAR).
Ships Shuffle workflow stubs too.

```
         ┌──────────┐   alerts   ┌──────────────┐  triage/enrich   ┌───────────┐
  logs → │  Wazuh   │ ─────────► │ AI Analyst   │ ───────────────► │ OpenRouter│
         │ Manager  │            │ (FastAPI)    │  ◄───verdict───  │  (LLM)    │
         └────┬─────┘            └──────┬───────┘                  └───────────┘
              │                         │ case + playbook
              ▼                         ▼
        ┌──────────┐              ┌──────────┐
        │ Indexer  │              │ TheHive  │
        │(Dashboard│              │          │
        └──────────┘              └──────────┘
```

## Quick start (Windows + Docker Desktop)

```bash
# 1. Prereqs: Docker Desktop with WSL2, 8+ GB RAM allocated, 25 GB disk.

# 2. Copy env template and fill in your OpenRouter key.
cp .env.example .env
# edit .env and set OPENROUTER_API_KEY=sk-or-v1-...

# 3. Generate TLS certs (one-off).
docker compose -f generate-certs.yml run --rm generator

# 4. Start the stack.
docker compose up -d

# 5. Wait ~3 min, then open:
#    Wazuh dashboard : https://localhost (admin / SecretPassword1!)
#    TheHive          : http://localhost:9000 (admin@thehive.local / secret)
#    AI analyst health: http://localhost:8080/health

# 6. First login to TheHive → create API key → paste into .env
#    (THEHIVE_API_KEY=...), then:
docker compose up -d ai-analyst
```

## Run an attack

```bash
# one-off attacker container
docker compose --profile attack run --rm kali
# inside:
bash /attacks/01_bruteforce_ssh.sh    # → rule 100001 → AI triage → TheHive case
bash /attacks/02_nmap_scan.sh          # → rule 100003/100004
bash /attacks/03_malware_download.sh   # → rule 100009
```

## What's where

```
.
├── docker-compose.yml           # Wazuh + TheHive + AI analyst + target
├── generate-certs.yml           # One-off TLS cert generator for Wazuh
├── .env.example                 # Secrets template (OpenRouter key goes here)
├── ai-analyst/                  # OpenRouter-powered SOAR bridge (Flask)
│   ├── Dockerfile
│   └── app/
│       ├── main.py              # /webhook and /chat endpoints
│       ├── openrouter_client.py # OpenAI-compatible chat call
│       ├── ai_triage.py         # LLM verdict + MITRE + playbook choice
│       ├── enrichment.py        # VirusTotal + AbuseIPDB
│       ├── thehive_client.py    # Case creation
│       └── playbooks.py         # block_ip / isolate / notify / ...
├── wazuh/
│   ├── config/                  # ossec.conf + indexer + dashboard + integration
│   └── rules/local_rules.xml    # 12 custom rules, MITRE-tagged
├── shuffle/workflows/*.json     # 5 importable Shuffle SOAR playbooks
├── target/                      # Vulnerable Ubuntu + Wazuh agent
├── attacks/                     # Kali-side attack scripts
└── docs/                        # INSTALL / ARCHITECTURE / USAGE / KPIS
```

## Deliverables (cahier des charges §7)

- [x] Documentation technique — `docs/`
- [x] Schéma d'architecture — `docs/ARCHITECTURE.md`
- [x] Configuration des outils — `wazuh/config/`, `docker-compose.yml`
- [x] Règles de détection ≥10 — `wazuh/rules/local_rules.xml` (12 rules)
- [x] Playbooks SOAR ≥5 — `shuffle/workflows/` + `ai-analyst/app/playbooks.py`
- [x] Dashboards Kibana — auto-provisioned by Wazuh dashboard app
- [x] Rapport d'analyse — AI-generated per incident, attached to TheHive cases
- [x] Démonstration — `attacks/` scripts + walkthrough in `docs/USAGE.md`

See `docs/INSTALL.md` for the full setup walkthrough.
