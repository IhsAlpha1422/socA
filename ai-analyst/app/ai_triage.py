"""LLM-based alert triage: verdict, severity, MITRE mapping, playbook pick."""
import json
import logging

from openrouter_client import chat_json

log = logging.getLogger(__name__)

TRIAGE_SYSTEM = """You are an expert SOC tier-2 analyst.
You receive a Wazuh alert plus optional enrichment data and you must:

1. Decide a verdict: "malicious" | "suspicious" | "benign"
2. Assign a severity: "low" | "medium" | "high" | "critical"
3. Give a short (2-4 sentences) analyst summary in plain French.
4. Map to MITRE ATT&CK: list relevant technique IDs (e.g. ["T1110", "T1046"]).
5. Recommend ONE playbook from this list:
   - "block_ip"          : external IP is hostile, block at firewall
   - "enrich_only"       : gather more context, do not act yet
   - "isolate_host"      : host appears compromised, isolate it
   - "notify_analyst"    : suspicious, alert humans
   - "none"              : benign, close silently
6. Provide a concrete remediation plan in French ("solution"):
   - 3 to 6 numbered, actionable steps the SOC team can execute now
   - Mix of immediate containment + longer-term hardening
   - Mention specific commands, config changes, or policy updates when
     relevant (e.g. "fail2ban", "désactiver PasswordAuthentication", etc.)

Respond ONLY with a single JSON object of this shape:
{
  "verdict": "...",
  "severity": "...",
  "summary": "...",
  "mitre": ["Txxxx", ...],
  "playbook": "...",
  "confidence": 0.0_to_1.0,
  "solution": "1. ...\\n2. ...\\n3. ..."
}"""


def triage_alert(alert, enrichment):
    alert_snippet = {
        "rule": alert.get("rule", {}),
        "agent": alert.get("agent", {}),
        "data": alert.get("data", {}),
        "location": alert.get("location"),
        "full_log": (alert.get("full_log") or "")[:800],
    }
    user_msg = (
        "Wazuh alert:\n```json\n"
        + json.dumps(alert_snippet, indent=2, default=str)
        + "\n```\n\nEnrichment:\n```json\n"
        + json.dumps(enrichment, indent=2, default=str)
        + "\n```\n\nReturn the triage JSON."
    )
    result = chat_json([{"role": "user", "content": user_msg}], system=TRIAGE_SYSTEM)

    # Defensive defaults
    result.setdefault("verdict", "suspicious")
    result.setdefault("severity", "medium")
    result.setdefault("summary", alert.get("rule", {}).get("description", ""))
    result.setdefault("mitre", [])
    result.setdefault("playbook", "notify_analyst")
    result.setdefault("confidence", 0.5)
    result.setdefault("solution", "Aucune recommandation générée — vérifier manuellement.")
    return result
