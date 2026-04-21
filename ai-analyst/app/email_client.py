"""SMTP email dispatcher for triaged incidents."""
import logging
import os
import smtplib
import ssl
from email.message import EmailMessage

log = logging.getLogger(__name__)

SMTP_HOST = os.environ.get("SMTP_HOST", "")
SMTP_PORT = int(os.environ.get("SMTP_PORT", "587"))
SMTP_USER = os.environ.get("SMTP_USER", "")
SMTP_PASSWORD = os.environ.get("SMTP_PASSWORD", "")
SMTP_FROM = os.environ.get("SMTP_FROM", SMTP_USER)
SMTP_TO = os.environ.get("SMTP_TO", "")
SMTP_USE_TLS = os.environ.get("SMTP_USE_TLS", "true").lower() == "true"

SEVERITY_EMOJI = {
    "low": "[LOW]",
    "medium": "[MED]",
    "high": "[HIGH]",
    "critical": "[CRIT]",
}


def _render_html(alert, triage, enrichment, case_id):
    rule = alert.get("rule", {})
    agent = alert.get("agent", {})
    mitre = ", ".join(triage.get("mitre") or []) or "—"
    solution_html = (triage.get("solution") or "").replace("\n", "<br>")
    return f"""<!DOCTYPE html>
<html><body style="font-family:Arial,sans-serif;max-width:720px;margin:auto">
  <h2 style="color:#c0392b">Incident SOC — {triage.get('severity','?').upper()}</h2>
  <p><b>Règle :</b> {rule.get('id')} — {rule.get('description')}<br>
     <b>Agent :</b> {agent.get('name','?')} ({agent.get('ip','?')})<br>
     <b>Verdict IA :</b> {triage.get('verdict')} (confiance {triage.get('confidence')})<br>
     <b>MITRE ATT&amp;CK :</b> {mitre}<br>
     <b>Case TheHive :</b> {case_id or 'non créé'}</p>

  <h3 style="color:#2c3e50">Résumé</h3>
  <p>{triage.get('summary','')}</p>

  <h3 style="color:#2c3e50">Plan de remédiation (généré par IA)</h3>
  <div style="background:#f4f6f8;padding:12px;border-left:4px solid #3498db">
    {solution_html}
  </div>

  <h3 style="color:#2c3e50">Enrichissement</h3>
  <pre style="background:#f4f6f8;padding:12px;font-size:12px">{enrichment}</pre>

  <h3 style="color:#2c3e50">Log brut</h3>
  <pre style="background:#f4f6f8;padding:12px;font-size:12px">{(alert.get('full_log') or '')[:1200]}</pre>

  <hr><p style="font-size:11px;color:#888">
    Auto-généré par le SOC Lab AI Analyst (OpenRouter : {os.environ.get('OPENROUTER_MODEL','?')}).
  </p>
</body></html>"""


def _render_text(alert, triage, enrichment, case_id):
    rule = alert.get("rule", {})
    agent = alert.get("agent", {})
    mitre = ", ".join(triage.get("mitre") or []) or "—"
    return (
        f"Incident SOC — sévérité {triage.get('severity','?').upper()}\n"
        f"{'=' * 60}\n"
        f"Règle      : {rule.get('id')} — {rule.get('description')}\n"
        f"Agent      : {agent.get('name','?')} ({agent.get('ip','?')})\n"
        f"Verdict IA : {triage.get('verdict')} (confiance {triage.get('confidence')})\n"
        f"MITRE      : {mitre}\n"
        f"Case       : {case_id or 'non créé'}\n\n"
        f"Résumé\n------\n{triage.get('summary','')}\n\n"
        f"Plan de remédiation\n-------------------\n{triage.get('solution','')}\n\n"
        f"Enrichissement\n--------------\n{enrichment}\n\n"
        f"Log brut\n--------\n{(alert.get('full_log') or '')[:1200]}\n"
    )


def send_incident_email(alert, triage, enrichment, case_id=None):
    """Send the AI-generated incident report to the SOC distribution list."""
    if not (SMTP_HOST and SMTP_USER and SMTP_PASSWORD and SMTP_TO):
        log.info("SMTP not configured — skipping email for rule %s",
                 alert.get("rule", {}).get("id"))
        return {"sent": False, "reason": "smtp_not_configured"}

    rule = alert.get("rule", {})
    tag = SEVERITY_EMOJI.get(triage.get("severity", ""), "[?]")
    subject = (f"{tag} SOC incident — rule {rule.get('id','?')}: "
               f"{rule.get('description','')}")[:200]

    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = SMTP_FROM or SMTP_USER
    msg["To"] = SMTP_TO
    msg.set_content(_render_text(alert, triage, enrichment, case_id))
    msg.add_alternative(
        _render_html(alert, triage, enrichment, case_id), subtype="html"
    )

    try:
        if SMTP_PORT == 465:
            ctx = ssl.create_default_context()
            with smtplib.SMTP_SSL(SMTP_HOST, SMTP_PORT, context=ctx, timeout=15) as s:
                s.login(SMTP_USER, SMTP_PASSWORD)
                s.send_message(msg)
        else:
            with smtplib.SMTP(SMTP_HOST, SMTP_PORT, timeout=15) as s:
                s.ehlo()
                if SMTP_USE_TLS:
                    s.starttls(context=ssl.create_default_context())
                    s.ehlo()
                s.login(SMTP_USER, SMTP_PASSWORD)
                s.send_message(msg)
        log.info("incident email sent to %s (rule=%s)", SMTP_TO, rule.get("id"))
        return {"sent": True, "to": SMTP_TO}
    except Exception as e:  # noqa: BLE001 — emailing is best-effort
        log.error("smtp send failed: %s", e)
        return {"sent": False, "error": str(e)}
