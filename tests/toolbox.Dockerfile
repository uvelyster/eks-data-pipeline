# 작업용 서버(Amazon Linux 2023)와 같은 환경에서 설치 명령과 aws 명령을 확인할 때 쓴다
FROM amazonlinux:2023
RUN dnf install -y -q awscli-2 jq git gettext tar gzip zip openssl diffutils && dnf clean all
RUN cd /tmp && KVER=$(curl -sL https://dl.k8s.io/release/stable-1.36.txt) \
 && curl -sLO "https://dl.k8s.io/release/${KVER}/bin/linux/amd64/kubectl" && install -m 0755 kubectl /usr/local/bin/kubectl \
 && curl -sLO "https://github.com/eksctl-io/eksctl/releases/latest/download/eksctl_Linux_amd64.tar.gz" && tar -xzf eksctl_Linux_amd64.tar.gz && install -m 0755 eksctl /usr/local/bin/eksctl \
 && curl -sLO "https://get.helm.sh/helm-v4.3.3-linux-amd64.tar.gz" && tar -xzf helm-v4.3.3-linux-amd64.tar.gz && install -m 0755 linux-amd64/helm /usr/local/bin/helm && rm -rf /tmp/*
