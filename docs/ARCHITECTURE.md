# Architecture

## Logical view

```
┌────────────────────────────────────────────────────────────────────────┐
│                          DETECTION LAYER                                │
│                                                                         │
│   target (Ubuntu)          wazuh.manager         wazuh.indexer          │
│   ┌──────────────┐         ┌───────────┐         ┌──────────────┐       │
│   │ Wazuh agent  │──logs──►│ analysisd │──►──────│ OpenSearch   │       │
│   │ (syslog/FIM) │  1514   │ rule engine│ alerts │ (alerts idx) │       │
│   └──────────────┘         └─────┬─────┘         └──────┬───────┘       │
│                                  │                      │               │
│                          integration                    │  queries      │
│                                  ▼                      ▼               │
│                        ┌───────────────────┐   ┌─────────────────┐      │
│                        │ custom-ai-analyst │   │ wazuh.dashboard │      │
│                        │   (integration)   │   │  (Kibana fork)  │      │
│                        └──────────┬────────┘   └─────────────────┘      │
└───────────────────────────────────┼─────────────────────────────────────┘
                                    │  HTTP POST /webhook
                                    ▼
┌────────────────────────────────────────────────────────────────────────┐
│                       AUTOMATION LAYER (this project)                   │
│                                                                         │
│                        ┌──────────────────┐                             │
│                        │    AI Analyst    │                             │
│                        │   (Flask, 8080)  │                             │
│                        └─┬────────┬──────┬┘                             │
│                          │        │      │                              │
│              ┌───────────▼┐  ┌────▼──┐  ┌▼────────────┐                 │
│              │ OpenRouter │  │VT/AbI │  │  Playbooks  │                 │
│              │  LLM call  │  │enrich │  │ (block_ip,  │                 │
│              │ (triage)   │  │       │  │  isolate…)  │                 │
│              └───────────┘  └───────┘   └─────────────┘                 │
└──────────────────────────────────┬──────────────────────────────────────┘
                                   │ case + observables
                                   ▼
┌────────────────────────────────────────────────────────────────────────┐
│                      INCIDENT MANAGEMENT LAYER                          │
│                                                                         │
│           cassandra              thehive-es               thehive       │
│           ┌─────────┐            ┌─────────┐           ┌──────────┐     │
│           │metadata │◄───────────│  index  │◄──────────│  cases,  │     │
│           │storage  │            │ (ES 7.17)│           │ observables│   │
│           └─────────┘            └─────────┘           └──────────┘     │
└────────────────────────────────────────────────────────────────────────┘
```

## Component choices

| Component           | Version | Why                                                  |
|---------------------|---------|------------------------------------------------------|
| Wazuh stack         | 4.9.0   | Stable, has built-in OpenSearch/Kibana-fork dashboard|
| TheHive             | 5.2     | Modern schema, REST API matches the client           |
| Elasticsearch       | 7.17    | Required by TheHive 5.x index backend                |
| Cassandra           | 4.1     | TheHive primary store                                |
| AI analyst          | custom  | Flask + gunicorn, minimal surface                    |
| OpenRouter          | -       | Model-agnostic — swap anthropic/openai/llama freely  |
| Target              | Ubuntu 22.04 | Minimal, with Wazuh agent preinstalled          |

## Data flow (alert → response)

1. **Log ingest.** Target syslog/FIM/auth events picked up by agent,
   shipped over port 1514 to `wazuh.manager`.
2. **Rule match.** `analysisd` matches against built-in + our 12 custom
   rules in `local_rules.xml`.
3. **Index + forward.** Alert JSON is indexed in OpenSearch *and*
   (if level ≥ 7) POSTed via our `custom-ai-analyst` integration to the
   AI analyst webhook.
4. **Enrich.** AI analyst extracts `srcip`, `sha256`, etc., and calls
   VirusTotal / AbuseIPDB if API keys present.
5. **Triage.** Enriched alert is sent to OpenRouter with a strict JSON
   schema prompt. The LLM returns: verdict, severity, MITRE IDs, summary,
   chosen playbook, confidence.
6. **Case.** If verdict ≠ benign, a TheHive case is created with
   AI-generated title, summary, tags, and observables.
7. **Playbook.** The chosen playbook runs (block IP, notify, isolate,
   enrich-only, or none).
8. **Analyst view.** Dashboards in Kibana/Wazuh + case in TheHive UI.

## Why AI analyst is the "primary" SOAR here

Shuffle adds 5-7 more containers (frontend/backend/orborus/opensearch/
worker…) and ~4 GB RAM. For a lab demo, running playbooks in-process in
the AI analyst is simpler and lets the LLM orchestrate directly.
Shuffle JSON workflows are kept in `shuffle/workflows/` so the cahier
des charges requirement is satisfied and you can swap if you want the
full visual SOAR.

## Security of the lab

- All traffic stays on the `soc-net` Docker network. No ports exposed
  from `cassandra`, `thehive-es`, `ai-analyst` except the analyst webhook.
- TLS between Wazuh components (manager/indexer/dashboard/filebeat).
- `target` runs with `NET_ADMIN` for active-response simulation; nothing
  else. No SSH exposed to the host Internet (only 2222/localhost).
- OpenRouter calls outbound over HTTPS, authenticated with bearer key.

## KPI dashboard (cahier des charges §8)

Wazuh dashboard → **Custom dashboards** → import `docs/kibana-soc-kpis.ndjson`
(create after first boot; template is in `docs/USAGE.md`). Visualizes:
MTTD, MTTR, incident count per rule, per agent, per MITRE technique.
