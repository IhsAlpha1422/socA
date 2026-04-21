#!/bin/bash
# Scenario 4 — Reverse shell pattern in sudo log (triggers rule 100008 → T1548.003)
# No actual shell opened; we just log a suspicious sudo command.
set -u
TARGET_HOST="${TARGET_HOST:-target}"

sshpass -p "password123" ssh -o StrictHostKeyChecking=no alice@"${TARGET_HOST}" \
  'echo "alice ALL=(ALL) NOPASSWD: ALL" | sudo tee -a /etc/sudoers >/dev/null 2>&1; \
   sudo -n bash -c "echo fake reverse-shell via curl | nc -l 4444" 2>&1 | head -5' \
  || true
