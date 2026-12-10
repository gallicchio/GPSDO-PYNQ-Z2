#!/bin/bash
# pynq-tunnel (EXAMPLE: replace the names and addresses with your own; see PYNQ_SETUP.md, "Reaching
# the board").  Keeps a reverse SSH tunnel open from this board to a server, here called parkinson,
# so that parkinson reaches the board's sshd on its own localhost, whatever network the board is on
# and whatever address DHCP gave it.  Installed as /usr/local/sbin/pynq-tunnel and run by
# pynq-tunnel.service (User=xilinx) from boot.  The hosts are aliases in ~xilinx/.ssh/config
# (pynq_tunnel_ssh_config.example).
#
# The shape, from what our campus network allowed (yours will differ):
#   * campus WiFi clients sit behind NAT and take no incoming connections, so the board calls out;
#   * from the WiFi, the campus passed SSH to one host on the lab subnet (here easton) and dropped
#     it to the others, parkinson included;
#   * easton may ssh to parkinson (same subnet).
# So: on the lab's own LAN, straight to parkinson; anywhere else, through easton (ProxyJump).
#
# Port: parkinson's localhost:22022, or the next of 22023-22027 if that one is taken.  A tunnel
# whose board lost power or network stays listening on parkinson until its sshd notices (TCP
# keepalive, up to ~2 h), and the new one must not wait for it.  Only "remote port forwarding
# failed" moves to the next port; any other failure (no network yet, a host down) retries the same
# one.  On parkinson, gateware/board/pynq_ssh.sh finds whichever is live.
#
# The key (~/.ssh/pynq_tunnel) is restricted on parkinson to listening on those ports, and on
# easton to opening parkinson:22.  It gives no shell anywhere (PYNQ_SETUP.md has the lines).
LAN_ADDR=192.168.8.207            # parkinson on the lab LAN (EXAMPLE)
LOG=/home/xilinx/pynq-tunnel.log
ERR=/tmp/pynq-tunnel.err
log() { echo "$(date -u +%FT%TZ) $*" >> "$LOG"; }
[ -f "$LOG" ] && [ "$(stat -c %s "$LOG")" -gt 1000000 ] && mv "$LOG" "$LOG.1"
addrs() { ip -4 -br addr show "$1" 2>/dev/null | awk '{$1=$2=""; print}' | xargs; }
log "start"
while true; do
  if timeout 5 bash -c "</dev/tcp/$LAN_ADDR/22" 2>/dev/null; then
    host=parkinson-lan
  else
    host=parkinson-via-easton
  fi
  for port in 22022 22023 22024 22025 22026 22027; do
    log "to $host, parkinson localhost:$port; wlan0 $(addrs wlan0) eth0 $(addrs eth0)"
    t0=$(date +%s)
    ssh -N -R "localhost:$port:localhost:22" "$host" 2> "$ERR"
    rc=$?
    cat "$ERR" >> "$LOG"
    log "ssh rc=$rc after $(( $(date +%s) - t0 )) s"
    grep -q "remote port forwarding failed" "$ERR" || break    # only a taken port moves us on
  done
  sleep 10
done
