# Usage walkthrough

End-to-end demo of the lab. Assumes `docker compose up -d` is healthy.

## 1. Confirm wiring

```bash
docker compose ps
#  All services "running (healthy)" except kali (profile: attack).

curl -k https://localhost  # wazuh dashboard login page
curl http://localhost:9000 # thehive login page
curl http://localhost:8080/health
```

## 2. Simulate an SSH brute-force

```bash
docker compose --profile attack run --rm kali
# we're now inside the kali container
bash /attacks/01_bruteforce_ssh.sh
```

Expected timeline (under a minute):

| T    | Event                                                      |
|------|------------------------------------------------------------|
| +0s  | Hydra starts, `sshd` on target logs 15 `Failed password`   |
| +2s  | Wazuh agent ships logs to manager                          |
| +3s  | Rule **100001** fires (level 10, T1110.001)                |
| +4s  | `custom-ai-analyst` integration POSTs alert to AI analyst  |
| +5s  | AI analyst enriches source IP (AbuseIPDB / VT if keys set) |
| +7s  | OpenRouter returns verdict=malicious, playbook=block_ip    |
| +8s  | TheHive case created with AI-generated title + MITRE tag   |
| +9s  | Playbook appends IP to `/data/blocked_ips.txt`             |

## 3. Inspect the case in TheHive

- http://localhost:9000 → Cases → the new case
- Description is AI-generated (French), summarises the attack
- Tags include `mitre:T1110.001`, `ai:malicious`
- Observables panel shows the attacker IP as an IOC

## 4. Inspect the alert in Wazuh

- https://localhost → **Threat Hunting**
- Filter by `rule.id: 100001`
- See all 15 failed logins + the derived high-severity alert

## 5. Ask the AI analyst a question

```bash
curl -s http://localhost:8080/chat \
  -H 'Content-Type: application/json' \
  -d '{"prompt":"Summarize the last brute-force incident and suggest hardening."}' \
  | jq .reply
```

This hits `/chat`, which uses OpenRouter with a SOC-analyst system prompt.

## 6. Run the remaining scenarios

```bash
bash /attacks/02_nmap_scan.sh         # rules 100003 + 100004
bash /attacks/03_malware_download.sh  # rule 100009
bash /attacks/04_reverse_shell_sim.sh # rule 100008
exit  # leave kali container
# FIM scenario — run inside target
docker compose exec target bash /attacks/05_fim_trigger.sh   # rule 100006
```

## 7. Measure KPIs

The cahier des charges requires:

- **MTTD < 5 min** — in the lab it's ~3–8 seconds (from packet to dashboard).
- **MTTR < 15 min** — same order of magnitude (block_ip playbook is instant).
- **False positive rate < 10%** — tune rule frequencies in
  `wazuh/rules/local_rules.xml` if too noisy.
- **Availability > 95%** — `docker compose ps` should show all healthy.

Compute live from Kibana:

1. Open `Discover`, index pattern `wazuh-alerts-*`.
2. Add saved search: `rule.groups: "soc_lab"`.
3. Metric → Count, Split by `rule.id`.
4. For MTTD: compare `@timestamp` vs `data.timestamp` on original log.

## 8. Shut it down cleanly

```bash
docker compose down
# or keep the data volumes for next session:
docker compose stop
```
