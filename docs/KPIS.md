# KPI tracking

Mapped to cahier des charges §8.

| KPI                 | Target     | How to measure                                          |
|---------------------|------------|---------------------------------------------------------|
| MTTD (Mean TTD)     | < 5 min    | `rule.firedtimes[0] - original_log_timestamp`           |
| MTTR (Mean TTR)     | < 15 min   | `playbook_result.timestamp - rule.firedtimes[0]`        |
| False positive rate | < 10 %     | `(cases tagged ai:benign) / (total cases)`              |
| Availability        | > 95 %     | `docker compose ps --format json` × uptime tracking     |

## Sample Kibana queries

**MTTD per rule (seconds):**

```
GET wazuh-alerts-*/_search
{
  "size": 0,
  "query": { "match": { "rule.groups": "soc_lab" } },
  "aggs": {
    "by_rule": {
      "terms": { "field": "rule.id" },
      "aggs": {
        "avg_detection_lag_s": {
          "avg": {
            "script": "doc['@timestamp'].value.toEpochSecond() - doc['data.timestamp'].value.toEpochSecond()"
          }
        }
      }
    }
  }
}
```

**MTTR from TheHive** (via AI analyst `/data/ai-analyst-data` — replay log
of enriched alerts with playbook timings):

```bash
docker compose exec ai-analyst python -c "
import json, pathlib
logs = pathlib.Path('/data/blocked_ips.txt').read_text().splitlines()
print(f'{len(logs)} IPs auto-blocked')"
```

## Extending

Add these to the AI analyst logs to make KPI computation trivial:

```python
# in main.py after playbook runs:
with open('/data/kpi.jsonl', 'a') as f:
    f.write(json.dumps({
        'ts': time.time(),
        'rule': rule_id,
        'detect_ts': alert.get('timestamp'),
        'playbook': playbook,
        'latency_ms': (time.time() - start) * 1000,
    }) + '\n')
```
