# AI Analyst deep-dive

## What it does

A Flask service (`ai-analyst/`) that acts as the glue between Wazuh and
TheHive, driven by an LLM via OpenRouter.

## Endpoints

| Method | Path      | Purpose                                         |
|--------|-----------|-------------------------------------------------|
| GET    | /health   | Health check                                    |
| POST   | /webhook  | Wazuh integration calls this with alert JSON    |
| POST   | /chat     | Free-form analyst Q&A (uses the same LLM)       |

## Triage prompt

System prompt lives in `ai_triage.py::TRIAGE_SYSTEM`. It pins the model
to a strict JSON schema: verdict / severity / summary / mitre /
playbook / confidence. We use `response_format: json_object` for models
that support it, with a regex-based fallback parser for the rest.

## Choosing an OpenRouter model

Any OpenAI-compatible chat model works. Suggested defaults by budget:

| Budget  | Model                                   | Why                      |
|---------|-----------------------------------------|--------------------------|
| High    | `anthropic/claude-3.5-sonnet`           | Best reasoning + JSON    |
| Mid     | `openai/gpt-4o-mini`                    | Cheap, fast, reliable    |
| Low     | `meta-llama/llama-3.1-70b-instruct`     | Free-tier generous       |
| Local   | swap to Ollama (see below)              | Zero cost, offline       |

Change `OPENROUTER_MODEL` in `.env` and restart `ai-analyst`.

## Swapping to Ollama (optional)

OpenRouter is OpenAI-compatible, and so is Ollama. In `openrouter_client.py`
change:

```python
API_URL = "http://ollama:11434/v1/chat/completions"
```

Add an `ollama` service to compose:

```yaml
ollama:
  image: ollama/ollama
  volumes: [ollama-data:/root/.ollama]
  networks: [soc-net]
  command: serve
```

Then `docker compose exec ollama ollama pull llama3.1:8b`.

## Adding a new playbook

1. Write a function in `app/playbooks.py`:
   ```python
   def quarantine_user(alert, triage, enrichment):
       user = alert.get("data", {}).get("user")
       # ... suspend the account in your IdP ...
       return {"quarantined": user}
   ```
2. Register it:
   ```python
   PLAYBOOKS["quarantine_user"] = quarantine_user
   ```
3. Teach the LLM about it — edit the `TRIAGE_SYSTEM` prompt list in
   `ai_triage.py`.
4. `docker compose restart ai-analyst`.

## Observability

```bash
docker compose logs -f ai-analyst          # see triage decisions live
docker compose exec ai-analyst cat /data/blocked_ips.txt
```

Each alert goes through the pipeline in a single log line:
```
2026-04-20 10:22:14 [INFO] ai-analyst: alert received id=100001 level=10 ...
2026-04-20 10:22:19 [INFO] ai-analyst: triage verdict=malicious severity=high playbook=block_ip
2026-04-20 10:22:19 [INFO] ai-analyst: thehive case created id=~1234567
```

## Cost estimate

Assuming `anthropic/claude-3.5-sonnet` at $3/MTok in, $15/MTok out, and
an average alert payload of 4 KB ≈ 1 000 input tokens + 300 output
tokens: **~$0.008 per alert**. At 1 000 alerts/day = $8/day.
Use `openai/gpt-4o-mini` for 10× cheaper.
