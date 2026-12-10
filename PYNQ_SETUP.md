# From a blank SD card to a recording board

This is everything done to the PYNQ-Z2's Linux to make the rev B board record all 13 channels
unattended for a week: the system changes, the software, the services, the network, and how
the data reach a server. It was checked file by file against the running board on 2026-12-10.
Section 9 lists every file on that board that differs from the stock image.

Other documents cover the rest:

| For | Read |
|---|---|
| Making and assembling the PCB, power, the bring-up order | [`HANDBOOK.md`](HANDBOOK.md) (sections 7, 8, 11) |
| Building the bitstream, the register map, the gateware versions | [`gateware/README.md`](gateware/README.md) |
| PYNQ 3.0's Python traps, the bench tools | [`gateware/board/README.md`](gateware/board/README.md) |
| What the December 2026 campaign records, and why | [`CAMPAIGN_202612.md`](CAMPAIGN_202612.md) |
| One night's data, as a data set | [`analysis/baseline_20261210/DATASET.md`](analysis/baseline_20261210/DATASET.md) |

**Names used below.** The board is `pynq`, user `xilinx`. The network section is an example,
because yours will differ. Its machines are named after people who made GPS work:
- `parkinson`, the server that receives the data (and the tunnel);
- `easton`, a host the campus WiFi may reach by SSH (the jump host);
- `spilker`, the lab's own router and LAN;
- `west`, a laptop.

The WiFi is `ExampleSSID`. Addresses are from the documentation ranges (198.51.100.0/24) or
private ones.

---

## 1. What you need

- A **TUL PYNQ-Z2** and a **16 GB or larger microSD card**. On ours the image fills 9 GB of the
  15 GB root, which leaves room for about 8 days of recording with no network at all.
- The **rev B front-end board** on the Raspberry Pi header (`HANDBOOK.md`), and its power.
- A **powered USB 2.0 hub**, for the units' USB-serial adapters and USB-HID units (Leo Bodnar).
  The PYNQ-Z2 has one USB host port.
- A **network uplink**: Ethernet, or a USB WiFi adapter (section 6.1).
- A **Linux server** (`parkinson`) that keeps the data, with a clone of this repository.
- For building the bitstream: Vivado 2022.1 and TUL's PYNQ-Z2 board files (`gateware/README.md`).

## 2. The image and the first boot

1. **Flash PYNQ v3.0.1 for the PYNQ-Z2** (`pynq_z2_v3.0.1.img`, from pynq.io) onto the card.
   - Everything here was done on v3.0.1: Ubuntu 22.04, kernel `5.15.19-xilinx-v2022.1`, Python
     3.10.
   - v3.1.1 (kernel 6.6) should work too, but has not been tried with this board.
2. **Set the jumpers:** boot from SD.
3. **Get a console**, either way:
   - **Serial:** the PROG/UART micro-USB. It enumerates as two ports, and the second
     (`/dev/ttyUSB1` on Linux) is the console, at 115200 8N1: `picocom -b 115200 /dev/ttyUSB1`.
   - **Ethernet:** to a LAN with DHCP, or a direct cable to the image's fixed alias
     192.168.2.99.
4. **Log in** as `xilinx` (password `xilinx`), and change the password with `passwd`.

## 3. System changes (as root)

**3.1 Passwordless sudo.** The supervisor uses `sudo` to start and stop the root recorder, set
IRQ affinities, write to serial ports and read USB.

    echo 'xilinx ALL=(ALL) NOPASSWD: ALL' | sudo tee /etc/sudoers.d/90-xilinx-nopasswd
    sudo chmod 440 /etc/sudoers.d/90-xilinx-nopasswd

(`pynq-run` pipes `xilinx`, or `$SUDO_PW`, to `sudo -S`. With this line nothing reads it.)

**3.2 Packages.**

    sudo apt-get update
    sudo apt-get install -y python3-usb tmux traceroute tcpdump iperf3

- `python3-usb` is for the Leo Bodnar units.
- The rest are for diagnosing the network.

**3.3 One CPU for the recorder.** The recorder pins its poll loop to CPU 1. Everything else
must stay off CPU 1, or the loop loses a scheduler tick (~10 ms) dozens of times a minute.

    sudo mkdir -p /etc/systemd/system.conf.d
    sudo install -m 644 gateware/board/gpsdo-cpu.conf /etc/systemd/system.conf.d/   # CPUAffinity=0
    sudo systemctl disable --now haveged apport
    sudo reboot

- `gpsdo_week.sh` moves the hardware interrupts to CPU 0 itself, at every start.
- `haveged` crash-looped once it was pinned, so it is disabled. `apport` is not needed.

**3.4 Logs and time.** The image already does these; just check them.
- The journal is persistent (`/var/log/journal` exists).
- The clock is UTC, kept by `systemd-timesyncd`. `status.txt` logs its offset every 5 minutes.

**Known noise, harmless:** `isc-dhcp-server` and `isc-dhcp-server6` fail at every boot (no
interfaces configured). A `dhclient` on an unplugged `eth0` retries all day into syslog.

## 4. The software: `~/gpsdo-dmtd`

**4.1 Copy it on.** From the repository on `parkinson`, after building the bitstream
(`vivado -mode batch -source gateware/build.tcl`; the output is in `gateware/build/overlay/`):

    B=xilinx@pynq
    ssh $B mkdir -p gpsdo-dmtd/lb
    scp gateware/build/overlay/dmtd_top.bit gateware/build/overlay/dmtd_top.hwh $B:gpsdo-dmtd/
    scp -r gateware/driver $B:gpsdo-dmtd/
    scp gateware/board/*.py gateware/board/*.sh gateware/board/pynq-run \
        gateware/board/*.service gateware/board/gpsdo-week.env $B:gpsdo-dmtd/
    scp gateware/board/lb/*.py $B:gpsdo-dmtd/lb/

**4.2 Check it.** At least two minutes after a boot, run `ssh $B 'cd gpsdo-dmtd && ./pynq-run run_selftest.py'`.
- `pynq-run` runs a script under PYNQ's virtualenv as root, with `XILINX_XRT` set.
- It waits for `boot.py` to finish loading `base.bit`: loading an overlay during that hung the
  Zynq once.
- Then bring the board up in the order of `HANDBOOK.md` section 8. `bringup.py` does the I2C
  side: the helper synthesizer, the thresholds and the heater DAC.

**4.3 Tell it what is plugged in.** Three places name your units. All three are copied into
every run, so the data carry their own record.
- **`driver/cabling.py`:** a name for each channel's 10 MHz (`BEAT_NAMES`) and PPS
  (`PPS_NAMES`), and the date of the cabling (`CABLED`). Keep a unit's 10 MHz and its PPS on
  the same channel number.
- **`serial_log.py`, `PORTS`:** each USB-serial adapter's serial number (as in
  `/dev/serial/by-id/`), with a name and a baud rate. The logger only listens.
- **`week_queries.sh`:** what is asked, and how often. Ask only for queries. Some units must
  never be written to: see the comments there for the ones in this campaign.

**4.4 The Leo Bodnar units** (`lb/`, see `lb/README.md`) are read over libusb, because this
kernel has no `hidraw`. Nothing is ever sent to them but GET_FEATURE.

## 5. The services

| Unit | Runs | Does |
|---|---|---|
| `gpsdo-week.service` | `gpsdo_week.sh $RUN` as xilinx | Keeps `week_record.py` recording into `RUN/cont_<UTC>/`. Every 10 s it sends the serial queries; every 20 s it reads the Leo Bodnars; every 60 s it checks the thermometers; every 5 min it writes a status line. Its header comment has the details. |
| `serial-log.service` | `serial_log.py $RUN` as root | Every unit's serial output, timestamped, in hourly bzip2 files |
| `pynq-tunnel.service` | `/usr/local/sbin/pynq-tunnel` | The way in from `parkinson` (section 6.4) |
| `wifi-watchdog.timer` | `/usr/local/sbin/wifi-watchdog`, every minute | Re-joins WiFi when it stops working (section 6.3) |

Both recording services take `RUN` from `~/gpsdo-dmtd/gpsdo-week.env`.

    sudo install -m 644 ~/gpsdo-dmtd/gpsdo-week.service ~/gpsdo-dmtd/serial-log.service /etc/systemd/system/
    sudo systemctl daemon-reload
    sudo systemctl enable --now serial-log gpsdo-week

**Day to day:**
- **New run:** edit `RUN=` in `gpsdo-week.env`, then `sudo systemctl restart serial-log gpsdo-week`.
- **Stop everything:** `touch $RUN/stop`. The recorder finishes its chunk and the heater goes off.
- **Update the supervisor** without a gap: `sudo systemctl restart gpsdo-week`
  (`KillMode=process` leaves the recorder running, and the new supervisor adopts it).
- **After a reboot** it records again by itself, within about 3 minutes (measured):
  - if `dmtd_top.bit` is not loaded, it loads it;
  - if the helper is not running (after a power cut), it runs `bringup.py` first.
- **Every step that touches I2C, USB or the PL has a timeout.** PYNQ's `XIic_Send` once hung
  for good after a reboot.

**What a healthy run looks like:**
- `RUN/events.txt` has the supervisor's starts and restarts.
- Each line of `RUN/cont_*/log.txt` ends with `drops 0, sequence gaps 0` and `verified`.
- `RUN/status.txt` shows free space and the NTP offset.

## 6. Network (an example: adapt it)

The recorder never needs the network. The SD card holds the data until a server collects
it. The network is for watching the run and moving the data off.

### 6.1 The uplink

- **Ethernet** is simplest. The image runs DHCP on `eth0`.
- **A USB WiFi adapter** needs drivers that the v3.0.1 kernel lacks.
  - We use an RTL8822BU AC1200 adapter (`0bda:b812`), with the out-of-tree
    [rtw88](https://github.com/lwfinger/rtw88) modules cross-compiled for
    `5.15.19-xilinx-v2022.1`. They go in `/lib/modules/$(uname -r)/updates/rtw88/`, with
    firmware in `/lib/firmware/rtw88/` and `/etc/modprobe.d/rtw88.conf`.
  - Two udev helpers matter on a 512 MB board:
    - `rtw88-hotplug` drops the page cache before the driver probes. mac80211 needs one 128 kB
      contiguous allocation, and the PYNQ kernel has no memory compaction.
    - `wifi-probe-recover` resets an adapter whose first probe failed.
  - The build, the installer, these helpers and tests of several adapters are a project of
    their own: **[zynq-usb-wifi](https://github.com/gallicchio/zynq-usb-wifi)**. On a fresh
    v3.0.1 card with the board on Ethernet, its one command installs the prebuilt modules and
    helpers: `host-tools/deploy-to-board.sh <board-ip>` (no SSID: drivers only). Then join
    WiFi as in 6.2.
  - Put the adapter on a short USB extension, clear of metal.
- **A travel router** as a WiFi-to-Ethernet bridge avoids the drivers altogether.

### 6.2 Joining WiFi

The image uses ifupdown, `wpa_supplicant` and `dhclient`: there is no NetworkManager and no
`nmcli`. Copy [`gateware/board/wlan0.interfaces.example`](gateware/board/wlan0.interfaces.example)
to `/etc/network/interfaces.d/wlan0` (mode 600). Put the PSK in as the hash from
`wpa_passphrase`, and leave no plaintext copy of the password on the board.

To re-join by hand (a new association and a fresh DHCP exchange):

    sudo systemctl restart ifup@wlan0

Run it under systemd, as here, so the new `wpa_supplicant` and `dhclient` belong to
`ifup@wlan0.service`, not to your login.

### 6.3 The WiFi watchdog

[`gateware/board/wifi_watchdog.sh`](gateware/board/wifi_watchdog.sh) runs every minute from
`wifi-watchdog.timer`. Its settings are in `/etc/default/wifi-watchdog`
([example](gateware/board/wifi-watchdog.default.example)).

**What it decides:**
- **All well** when an established connection to the tunnel's first hop is up.
- **A local fault** when `wlan0` is not joined, has no address, or the gateway does not answer
  a fresh ARP. After 3 minutes of that, it re-joins with `systemctl restart ifup@wlan0`.
- **An upstream fault** when the gateway answers but no probe gets through. It re-joins only
  after 15 minutes, since this is probably not ours to fix.

**What it never does:** touch the recorder, or reboot. Before the first re-join of each
outage, it saves the network state to `/home/xilinx/netdrop_auto_<UTC>.txt`.

    sudo install -m 755 gateware/board/wifi_watchdog.sh /usr/local/sbin/wifi-watchdog
    sudo install -m 644 gateware/board/wifi-watchdog.service gateware/board/wifi-watchdog.timer /etc/systemd/system/
    sudo install -m 644 <your copy of wifi-watchdog.default.example> /etc/default/wifi-watchdog
    sudo systemctl daemon-reload && sudo systemctl enable --now wifi-watchdog.timer

**Why it tests the gateway, not just the link** (2026-12-10):
- At 05:30 local time, the access point beside the board went silent.
- For the next six hours, every access point the board joined disassociated it about 2 minutes
  later.
- The board kept re-joining with its old DHCP lease and never asked for a new one. The campus
  controller apparently passes a client's traffic only once it has seen it request an address.
- So `wlan0` showed "Connected" and an address the whole time, while the gateway's ARP failed.
- The first version of the watchdog checked only "joined, with an address", and never fired.
- One `ifdown`/`ifup` from the serial console fixed it at once. The watchdog now does that by
  itself within about 4 minutes.

### 6.4 Reaching the board: a reverse SSH tunnel

**Why a tunnel.** On our campus:
- WiFi clients are behind NAT and take no incoming connections;
- from the WiFi, the campus passes SSH to one host on the lab subnet (`easton`) and drops it to
  the others, `parkinson` included.

**How it works.** The board calls out:
- from boot it keeps `ssh -N -R localhost:22022:localhost:22` open to `parkinson`;
- it goes straight there on the lab LAN, and otherwise by `ProxyJump easton`.

`parkinson` then reaches the board's sshd at its own `localhost:22022`, without knowing the
board's address. If that port is still held by a dead session, the tunnel takes the next one,
up to 22027.

```
  pynq --(WiFi, NAT)--> easton:22 --> parkinson:22      (from anywhere on campus)
  pynq --(lab LAN, spilker)--------> parkinson:22      (on the bench)
  parkinson: ssh -p 22022 xilinx@localhost  -->  pynq:22, back through the tunnel
```

**The pieces:**
- [`pynq_tunnel.example.sh`](gateware/board/pynq_tunnel.example.sh), installed as
  `/usr/local/sbin/pynq-tunnel`;
- [`pynq-tunnel.service`](gateware/board/pynq-tunnel.service);
- [`pynq_tunnel_ssh_config.example`](gateware/board/pynq_tunnel_ssh_config.example), which
  becomes `~xilinx/.ssh/config`;
- on `parkinson`, [`pynq_ssh.sh`](gateware/board/pynq_ssh.sh), which finds the live port and
  checks the board's host key against `pynq_known_hosts`.

**The tunnel's key.** Make it on the board with `ssh-keygen -t ed25519 -f ~/.ssh/pynq_tunnel -N ''`.
It is restricted at both ends and gets no shell anywhere.

On `parkinson`, in `~labuser/.ssh/authorized_keys`, it may only listen on those six ports:

    restrict,port-forwarding,permitlisten="localhost:22022",permitlisten="localhost:22023",permitlisten="localhost:22024",permitlisten="localhost:22025",permitlisten="localhost:22026",permitlisten="localhost:22027",permitopen="127.0.0.1:1",command="/bin/false" ssh-ed25519 AAAA... pynq reverse tunnel

On `easton`, it may only open a connection to `parkinson:22`:

    restrict,port-forwarding,permitopen="198.51.100.40:22",permitlisten="localhost:1",command="/bin/false" ssh-ed25519 AAAA... pynq jump to parkinson only

Put both servers' host keys in the board's `~/.ssh/known_hosts`, under their `HostKeyAlias`
names. Then:

    sudo systemctl enable --now pynq-tunnel

**Test it:** `pynq_ssh.sh hostname` on `parkinson` should answer. Then pull the Ethernet cable,
or run `sudo ifdown eth0` from the console. Within about a minute it should answer again,
through `easton`. `~xilinx/pynq-tunnel.log` records which route each attempt took and the
board's addresses.

### 6.5 Moving the data off: `gpsdo_sync.sh` on `parkinson`

[`gpsdo_sync.sh`](gateware/board/gpsdo_sync.sh) runs from cron every 15 minutes, through the
tunnel:
- it **moves** finished chunks and finished serial-log hours off the board;
- it **copies** the text logs.

It has its own key, `~/.ssh/pynq_sync`, with no passphrase, because cron has no agent. The board
accepts that key only through the tunnel, with no forwarding and no terminal. On the board, in
`~xilinx/.ssh/authorized_keys`:

    from="127.0.0.1,::1",no-agent-forwarding,no-X11-forwarding,no-port-forwarding,no-pty ssh-ed25519 AAAA... parkinson gpsdo_sync.sh -> pynq (cron)

On `parkinson`, `crontab -e`. The first line is the sync. The second keeps a second copy of the
data on another disk.

    */15 * * * * cd ~/GPSDO-PYNQ-Z2/gateware/board && flock -n /tmp/gpsdo_sync.lock ./gpsdo_sync.sh --once <LOCAL_DIR> 'baseline_2*' 'roof_2*' > /dev/null 2>&1
    7-59/15 * * * * rsync -a --exclude "*.part" ~/GPSDO-PYNQ-Z2/gateware/board/<LOCAL_DIR>/ /other/disk/<LOCAL_DIR>/

**Check what arrived:**
- `verify_run.py RUN_DIR` checks that every chunk decodes, that the chunks are continuous, and
  the witness copies.
- A SHA-256 manifest beside the analysis (see `DATASET.md`) lets any copy be checked later.

## 7. When something goes wrong

**Start with the console.** It reaches the board whatever the network is doing. Connect from a
laptop running on its battery (no ground loop through the measurement):
`picocom -b 115200 /dev/ttyUSB1`.

**Save the evidence before rebooting.** A reboot loses the kernel log and the live network
state. This line writes them to a file:

    sudo sh -c 'f=/home/xilinx/netdrop_$(date -u +%Y%m%dT%H%MZ).txt; { date -u; uptime; ip -br addr; ip route; ip neigh; iw dev wlan0 link; wpa_cli -i wlan0 status; tail -40 /home/xilinx/pynq-tunnel.log; dmesg -T | tail -300; journalctl -b --no-pager -n 1500; } > $f 2>&1; sync; echo saved $f'

**Network down, board fine:**
- `ip neigh show dev wlan0` shows whether the gateway answers ARP: `INCOMPLETE` or `FAILED`
  means it does not.
- `sudo systemctl restart ifup@wlan0` re-joins.
- `journalctl -t wpa_supplicant -t wifi-watchdog` shows the history.
- Remember that **ping is not a test here.** Campus networks often drop ICMP, and a name that
  will not resolve says more than a ping with no reply.

**Board hung** (nothing on the console): press SRST. The supervisor records again within ~3
minutes.

## 8. Things that cost time, so they need not again

- **Under `sudo`, plain `python3` is the wrong interpreter.** pynq is in a virtualenv and needs
  `XILINX_XRT`. Use `pynq-run`.
- **Don't load an overlay during `boot.py`.** It hung the Zynq, and the power cut that followed
  corrupted pynq's PL state file.
- **A one-shot systemd service that runs `ifup` takes `wpa_supplicant` and `dhclient` down with
  it** when it exits: systemd kills what is left in its cgroup. Restart `ifup@wlan0` instead.
- **Re-attaching the kernel's `usbhid` after every libusb read** printed a kernel line each time.
  At one read every 20 s, that flushed the kernel log within the hour and hid the WiFi
  driver's messages when they were needed. Hence `LB_KEEP_DETACHED=1`.
- **Never write to a unit you do not understand.** Some GPSDOs' serial ports reach NVRAM, or are
  polled by their own controller. `week_queries.sh` lists what is safe in this campaign.

## 9. Every change from the stock image (checked on the board, 2026-12-10)

| Path | From | Purpose |
|---|---|---|
| `/etc/sudoers.d/90-xilinx-nopasswd` | 3.1 | passwordless sudo for xilinx |
| packages `python3-usb tmux traceroute tcpdump iperf3` (`bc dkms`) | 3.2 | USB-HID units; diagnosis (`bc dkms` were for a driver build on the board, not needed with prebuilt modules) |
| `/etc/systemd/system.conf.d/gpsdo-cpu.conf` | `gateware/board/gpsdo-cpu.conf` | every service on CPU 0 |
| `haveged`, `apport` disabled | 3.3 | |
| `~xilinx/gpsdo-dmtd/` | `gateware/board/`, `gateware/driver/`, the bitstream | the software; one directory per run |
| `/etc/systemd/system/gpsdo-week.service`, `serial-log.service` | `gateware/board/` | recording |
| `/etc/systemd/system/pynq-tunnel.service`, `/usr/local/sbin/pynq-tunnel` | `gateware/board/`, `pynq_tunnel.example.sh` | the way in |
| `/etc/systemd/system/wifi-watchdog.service`, `.timer`, `/usr/local/sbin/wifi-watchdog`, `/etc/default/wifi-watchdog` | `gateware/board/` | WiFi re-join |
| `/etc/network/interfaces.d/wlan0` | `wlan0.interfaces.example` | WiFi client |
| `/lib/modules/5.15.19-xilinx-v2022.1/updates/{rtw88,rtl8xxxu}/`, `/lib/firmware/rtw88/`, `/etc/modprobe.d/rtw88.conf` | [zynq-usb-wifi](https://github.com/gallicchio/zynq-usb-wifi) | USB WiFi drivers |
| `/etc/udev/rules.d/79-usb-wifi-hotplug.rules`, `/usr/local/sbin/rtw88-hotplug`, `wifi-probe-recover` | [zynq-usb-wifi](https://github.com/gallicchio/zynq-usb-wifi) | adapter probe fixes |
| `~xilinx/.ssh/config`, `pynq_tunnel{,.pub}`, `known_hosts`, `authorized_keys` | 6.4, 6.5 | tunnel and sync keys |

Left over from earlier runs and disabled: `gpsdo-night2.service`, `gpsdo-night3.service`.
