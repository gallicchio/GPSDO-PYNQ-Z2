#!/bin/bash
# On bell: ssh to the PYNQ through the reverse tunnel it keeps open (pynq_tunnel.sh on the board).
# It is on the first of bell's localhost:22022-22027 that answers with the board's own host key.
#
#   gateware/board/pynq_ssh.sh                       # a shell on the board
#   gateware/board/pynq_ssh.sh ip -br addr           # one command
#   gateware/board/pynq_ssh.sh -L 9090:localhost:9090 -N   # Jupyter at http://localhost:9090 on bell
#
# The board's host key is in pynq_known_hosts beside this script, so ~/.ssh/known_hosts is untouched,
# and nothing but the board can answer.
HERE=$(cd "$(dirname "$0")" && pwd)
OPTS=(-o HostKeyAlias=pynq-z2 -o UserKnownHostsFile="$HERE/pynq_known_hosts" -o StrictHostKeyChecking=yes
      -o ForwardAgent=no -o ForwardX11=no)
for p in 22022 22023 22024 22025 22026 22027; do
  # -n: the probe must not read stdin, or `pynq_ssh.sh 'cat > f' < f` would send it an empty file
  if ssh -n -p "$p" "${OPTS[@]}" -o ConnectTimeout=4 -o BatchMode=yes xilinx@localhost true 2>/dev/null; then
    exec ssh -p "$p" "${OPTS[@]}" xilinx@localhost "$@"
  fi
done
echo "no tunnel from the PYNQ on bell's localhost:22022-22027 (is it on, and has it a network?)" >&2
exit 1
