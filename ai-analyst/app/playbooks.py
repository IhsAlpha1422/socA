"""SOAR playbooks — response actions the AI analyst can trigger."""
import logging
import os
import subprocess
import time

import requests

log = logging.getLogger(__name__)

BLOCKLIST_FILE = "/data/blocked_ips.txt"


def run_playbook(name, alert, triage, enrichment):
    log.info("running playbook=%s for rule=%s",
             name, alert.get("rule", {}).get("id"))
    fn = PLAYBOOKS.get(name)
    if not fn:
        return {"error": f"unknown playbook: {name}"}
    try:
        return fn(alert, triage, enrichment)
    except Exception as e:  # noqa: BLE001 — playbooks are best-effort
        log.exception("playbook %s failed", name)
        return {"error": str(e)}


def block_ip(alert, triage, enrichment):
    ip = (enrichment.get("ip") or {}).get("ip") \
        or alert.get("data", {}).get("srcip")
    if not ip:
        return {"skipped": "no ip to block"}
    if (enrichment.get("ip") or {}).get("private"):
        return {"skipped": f"{ip} is private, refusing"}

    os.makedirs(os.path.dirname(BLOCKLIST_FILE), exist_ok=True)
    with open(BLOCKLIST_FILE, "a") as f:
        f.write(f"{int(time.time())} {ip}\n")

    # Best-effort iptables (requires NET_ADMIN; harmless if it fails)
    try:
        subprocess.run(
            ["iptables", "-I", "INPUT", "-s", ip, "-j", "DROP"],
            check=False, capture_output=True, timeout=5,
        )
    except Exception:
        pass

    return {"blocked": ip, "method": "iptables+blocklist"}


def enrich_only(alert, triage, enrichment):
    return {"enrichment_attached": bool(enrichment)}


def isolate_host(alert, triage, enrichment):
    agent_id = alert.get("agent", {}).get("id")
    agent_name = alert.get("agent", {}).get("name")
    log.warning("[SIM] isolating host agent_id=%s name=%s", agent_id, agent_name)
    # In a real env: call Wazuh active-response or EDR API.
    return {"simulated_isolation": True, "agent": agent_name}


def notify_analyst(alert, triage, enrichment):
    webhook_url = os.environ.get("ANALYST_WEBHOOK_URL")
    payload = {
        "text": f"[SOC Lab] {triage.get('severity','?').upper()} — "
                f"{triage.get('summary', alert.get('rule', {}).get('description', ''))}",
        "alert_id": alert.get("id"),
        "rule_id": alert.get("rule", {}).get("id"),
    }
    if webhook_url:
        try:
            requests.post(webhook_url, json=payload, timeout=5)
        except requests.RequestException as e:
            log.warning("notify webhook failed: %s", e)
            return {"notified": False, "error": str(e)}
        return {"notified": True}
    log.info("notify (no webhook configured): %s", payload["text"])
    return {"notified": "log-only", "message": payload["text"]}


PLAYBOOKS = {
    "block_ip": block_ip,
    "enrich_only": enrich_only,
    "isolate_host": isolate_host,
    "notify_analyst": notify_analyst,
}
