"""TheHive 5 client — creates cases from triaged Wazuh alerts."""
import logging
import os

import requests

log = logging.getLogger(__name__)

THEHIVE_URL = os.environ.get("THEHIVE_URL", "http://thehive:9000").rstrip("/")
THEHIVE_API_KEY = os.environ.get("THEHIVE_API_KEY", "")

_SEV_MAP = {"low": 1, "medium": 2, "high": 3, "critical": 4}


def _headers():
    return {
        "Authorization": f"Bearer {THEHIVE_API_KEY}",
        "Content-Type": "application/json",
    }


def create_case_from_alert(alert, triage, enrichment):
    if not THEHIVE_API_KEY:
        log.warning("THEHIVE_API_KEY not set — skipping case creation")
        return None

    rule = alert.get("rule", {})
    agent = alert.get("agent", {})
    title = f"[Wazuh #{rule.get('id', '?')}] {rule.get('description', 'alert')}"

    mitre_tags = [f"mitre:{t}" for t in triage.get("mitre", [])]
    tags = ["wazuh", f"agent:{agent.get('name', '?')}", f"ai:{triage.get('verdict')}"] + mitre_tags

    description = (
        f"## Summary (AI)\n{triage.get('summary', '')}\n\n"
        f"**Verdict:** {triage.get('verdict')} | "
        f"**Confidence:** {triage.get('confidence')}\n\n"
        f"## Plan de remédiation (IA)\n{triage.get('solution', '—')}\n\n"
        f"## Rule\n- id: {rule.get('id')}\n- level: {rule.get('level')}\n"
        f"- description: {rule.get('description')}\n\n"
        f"## Agent\n- name: {agent.get('name')}\n- ip: {agent.get('ip')}\n\n"
        f"## Enrichment\n```json\n{enrichment}\n```\n\n"
        f"## Full log\n```\n{(alert.get('full_log') or '')[:1500]}\n```"
    )

    case = {
        "title": title[:512],
        "description": description,
        "severity": _SEV_MAP.get(triage.get("severity", "medium"), 2),
        "tlp": 2,
        "pap": 2,
        "tags": tags,
        "flag": triage.get("verdict") == "malicious",
    }

    try:
        r = requests.post(
            f"{THEHIVE_URL}/api/v1/case",
            json=case, headers=_headers(), timeout=15,
        )
        if not r.ok:
            log.error("thehive case creation failed: %s %s", r.status_code, r.text[:300])
            return None
        case_id = r.json().get("_id")
    except requests.RequestException as e:
        log.error("thehive unreachable: %s", e)
        return None

    # Add observables (IP, hash)
    observables = []
    src_ip = alert.get("data", {}).get("srcip")
    if src_ip:
        observables.append({"dataType": "ip", "data": src_ip, "tlp": 2, "ioc": True})
    file_hash = alert.get("data", {}).get("sha256") or alert.get("data", {}).get("md5")
    if file_hash:
        observables.append({"dataType": "hash", "data": file_hash, "tlp": 2, "ioc": True})

    for obs in observables:
        try:
            requests.post(
                f"{THEHIVE_URL}/api/v1/case/{case_id}/observable",
                json=obs, headers=_headers(), timeout=10,
            )
        except requests.RequestException:
            pass

    log.info("thehive case created id=%s", case_id)
    return case_id
