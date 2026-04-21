#!/bin/bash
set -e

service rsyslog start || true
service wazuh-agent start || /var/ossec/bin/wazuh-control start || true
ssh-keygen -A
/usr/sbin/sshd -D
