#!/bin/bash
# Scenario 5 — File Integrity Monitoring trigger (rule 100006 → T1565.001)
# Run INSIDE the target container:
#   docker compose exec target bash /attacks/05_fim_trigger.sh
set -u
echo "# fake backdoor comment added $(date)" >> /etc/passwd
echo "[+] /etc/passwd modified — Wazuh FIM should alert within ~10 min."
