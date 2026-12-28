#!/bin/bash
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
{
 date -Is
 uname -a
 cat /etc/os-release
 lscpu | grep -E 'Model name|^CPU\(s\)|Architecture|Hypervisor'
 free -m
 df -hT / /tmp .
 id
 ls -l /dev/kvm /var/run/docker.sock 2>&1
 stat -fc %T /sys/fs/cgroup
 cat /proc/self/cgroup
 cat /sys/fs/cgroup/cgroup.controllers
 cat /proc/loadavg
 rustc --version
 python3 --version
 for c in docker dockerd podman runc crun nft iptables apparmor_parser; do command -v $c || echo "$c: not found"; done
 cat /sys/module/apparmor/parameters/enabled 2>&1
} > results/environment.txt 2>&1
{ ip -br link; cat /proc/sys/net/ipv4/ip_forward; mount; ls -la /run /var/lib /sys/fs/cgroup; } > logs/system-before.txt 2>&1
mkdir -p /tmp/kiri-bench/home
env -u DISPLAY HOME=/tmp/kiri-bench/home KIRI_DATA_DIR=/tmp/kiri-bench/data KIRI_SOCKET=/tmp/kiri-bench/docker.sock KIRI_HTTP_PORT=18780 KIRI_HTTPS_PORT=18743 KIRI_NO_UPDATE_CHECK=1 timeout 5 "$ROOT/artifacts/lite/usr/bin/kiri" daemon > "$ROOT/logs/unprivileged-daemon.log" 2>&1
echo exit:$? >> "$ROOT/logs/unprivileged-daemon.log"
cat "$ROOT/results/environment.txt" "$ROOT/logs/unprivileged-daemon.log"
ps aux | grep '[k]iri' || true
