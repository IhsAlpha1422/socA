"""
AI Analyst — OpenRouter-powered SOAR bridge.

Receives Wazuh alerts via /webhook, uses an LLM (via OpenRouter) to triage,
enriches indicators, creates a TheHive case, and runs the matched playbook.
"""
import logging
import os
from flask import Flask, jsonify, request

from ai_triage import triage_alert
from email_client import send_incident_email
from enrichment import enrich_ip, enrich_hash
from playbooks import run_playbook
from thehive_client import create_case_from_alert

logging.basicConfig(
    level=os.environ.get("LOG_LEVEL", "INFO"),
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
log = logging.getLogger("ai-analyst")

app = Flask(__name__)


@app.get("/health")
def health():
    return jsonify({"status": "ok"})


@app.post("/webhook")
def webhook():
    """Entry point for Wazuh custom integration (custom-ai-analyst)."""
    alert = request.get_json(silent=True) or {}
    if not alert:
        return jsonify({"error": "empty body"}), 400

    rule_id = str(alert.get("rule", {}).get("id", "unknown"))
    level = alert.get("rule", {}).get("level", 0)
    description = alert.get("rule", {}).get("description", "")
    src_ip = alert.get("data", {}).get("srcip") or alert.get("agent", {}).get("ip")
    log.info("alert received id=%s level=%s desc=%r srcip=%s",
             rule_id, level, description, src_ip)

    # 1. Enrich
    enrichment = {}
    if src_ip:
        enrichment["ip"] = enrich_ip(src_ip)
    file_hash = alert.get("data", {}).get("sha256") or alert.get("data", {}).get("md5")
    if file_hash:
        enrichment["hash"] = enrich_hash(file_hash)

    # 2. AI triage (OpenRouter)
    triage = triage_alert(alert, enrichment)
    log.info("triage verdict=%s severity=%s playbook=%s",
             triage.get("verdict"), triage.get("severity"), triage.get("playbook"))

    # 3. Create TheHive case
    case_id = None
    if triage.get("verdict") != "benign":
        case_id = create_case_from_alert(alert, triage, enrichment)

    # 4. Run playbook
    playbook = triage.get("playbook")
    playbook_result = None
    if playbook and playbook != "none":
        playbook_result = run_playbook(playbook, alert, triage, enrichment)

    # 5. Email the AI-generated report (skip benign)
    email_result = None
    if triage.get("verdict") != "benign":
        email_result = send_incident_email(alert, triage, enrichment, case_id)

    return jsonify({
        "rule_id": rule_id,
        "triage": triage,
        "enrichment": enrichment,
        "case_id": case_id,
        "playbook": playbook,
        "playbook_result": playbook_result,
        "email": email_result,
    })


@app.post("/chat")
def chat():
    """Interactive endpoint — lets a SOC analyst ask the AI questions."""
    from openrouter_client import chat_completion
    body = request.get_json(silent=True) or {}
    messages = body.get("messages") or [
        {"role": "user", "content": body.get("prompt", "")}
    ]
    reply = chat_completion(messages, system=(
        "You are a senior SOC analyst assistant. Answer concisely. "
        "When asked about an incident, be concrete and recommend next actions."
    ))
    return jsonify({"reply": reply})


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8080, debug=False)
