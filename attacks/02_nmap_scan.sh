#!/bin/bash
# Scenario 2 — Network recon (triggers rule 100003/100004 → T1046, T1595.002)
set -u
TARGET_HOST="${TARGET_HOST:-target}"

echo "[*] TCP connect scan (noisy — many denied packets)"
nmap -sS -T4 -p- "${TARGET_HOST}" || true

echo "[*] Service/version scan"
nmap -sV -A -T4 "${TARGET_HOST}" || true

echo "[*] Web scanner user-agent (triggers rule 100004 if HTTP is reachable)"
curl -s -A "Mozilla/5.0 Nmap Scripting Engine" "http://${TARGET_HOST}/" || true
curl -s -A "sqlmap/1.7 (http://sqlmap.org)" "http://${TARGET_HOST}/login" || true
