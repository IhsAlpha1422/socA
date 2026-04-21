# Attack simulation scripts

Run from the Kali container:

```bash
docker compose --profile attack run --rm kali
# inside the kali container:
bash /attacks/01_bruteforce_ssh.sh
bash /attacks/02_nmap_scan.sh
bash /attacks/03_malware_download.sh
bash /attacks/04_reverse_shell_sim.sh
bash /attacks/05_fim_trigger.sh   # run INSIDE the target container instead
```

Each script is isolated to the lab network (`soc-net`). Nothing touches real
infrastructure. Triggered Wazuh rule IDs are listed next to each scenario.
