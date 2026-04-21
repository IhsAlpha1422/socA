FROM ubuntu:22.04

ENV DEBIAN_FRONTEND=noninteractive

RUN apt-get update && apt-get install -y --no-install-recommends \
      openssh-server sudo curl wget nano rsyslog \
      ca-certificates gnupg lsb-release \
    && rm -rf /var/lib/apt/lists/*

# -------- Install Wazuh agent, point it at wazuh.manager ----------
RUN curl -s https://packages.wazuh.com/key/GPG-KEY-WAZUH | \
      gpg --no-default-keyring --keyring gnupg-ring:/usr/share/keyrings/wazuh.gpg --import \
 && chmod 644 /usr/share/keyrings/wazuh.gpg \
 && echo "deb [signed-by=/usr/share/keyrings/wazuh.gpg] https://packages.wazuh.com/4.x/apt/ stable main" \
      > /etc/apt/sources.list.d/wazuh.list \
 && apt-get update \
 && WAZUH_MANAGER="wazuh.manager" apt-get install -y wazuh-agent \
 && rm -rf /var/lib/apt/lists/*

# -------- Create a weak user for brute-force demo ----------
RUN useradd -m -s /bin/bash alice \
 && echo 'alice:password123' | chpasswd \
 && useradd -m -s /bin/bash bob \
 && echo 'bob:bob' | chpasswd

# -------- SSH server setup ----------
RUN mkdir /var/run/sshd \
 && sed -i 's/#PermitRootLogin.*/PermitRootLogin no/' /etc/ssh/sshd_config \
 && sed -i 's/#PasswordAuthentication.*/PasswordAuthentication yes/' /etc/ssh/sshd_config

EXPOSE 22

COPY entrypoint.sh /entrypoint.sh
RUN chmod +x /entrypoint.sh

CMD ["/entrypoint.sh"]
