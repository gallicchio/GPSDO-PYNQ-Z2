#!/usr/bin/env python3
"""Roof watch: poll the PYNQ once a minute (remote.sh over the tunnel, read-only) and write
STATUS lines every 5 min, EVENT lines on lock changes, ALERT / CLEAR lines on trouble, to stdout."""
import datetime as dt, re, subprocess, sys, time

HERE = sys.argv[1]                      # dir holding remote.sh
BOARD = "/home/jason/pcbs/GPSDO-PYNQ-Z2/gateware/board"
POWER_ON = dt.datetime(2026, 12, 10, 22, 35, 50, tzinfo=dt.timezone.utc).timestamp()
PROBES = {"1C28": "amb", "3A28": "ZYTtop", "0E28": "cans", "3928": "LBE", "6B28": "Rb"}
TMAX = {"amb": 40, "ZYTtop": 50, "cans": 55, "LBE": 50, "Rb": 55, "board": 50, "die": 80}
LBSER = {"0C7BB80E50E2": "LBEdrone", "0C7BB8100134": "LBEcart"}

def now(): return dt.datetime.now(dt.timezone.utc).strftime("%H:%M:%SZ")
def out(kind, msg): print(f"{kind} {now()} {msg}", flush=True)

active = {}                             # alert key -> message
def alert(key, cond, msg):
    if cond and key not in active:
        active[key] = msg; out("ALERT", msg)
    elif not cond and key in active:
        out("CLEAR", f"{key}: back to normal (was: {active.pop(key)})")

def poll():
    try:
        p = subprocess.run([f"{BOARD}/pynq_ssh.sh", "bash -s"], stdin=open(f"{HERE}/remote.sh"),
                           capture_output=True, text=True, timeout=90)
    except subprocess.TimeoutExpired:
        return None
    if "NOW " not in p.stdout:
        return None
    d = {}
    for line in p.stdout.splitlines():
        k, _, v = line.partition(" ")
        d.setdefault(k, []).append(v.strip())
    return d

ref_edges, temp_hist, locks, first_lock, misses = None, [], {}, {}, 0
last_status, max_pps, usb0, uv0 = 0.0, 0, None, None
while True:
    t0 = time.time()
    d = poll()
    if d is None:
        misses += 1
        alert("net", misses >= 5, f"NO CONTACT WITH THE PYNQ FOR {misses} MIN (tunnel/WiFi down; it keeps recording to its SD card)")
        time.sleep(max(5, 60 - (time.time() - t0))); continue
    if misses >= 5 or "net" in active:
        alert("net", False, "")
    misses = 0
    g = lambda k, i=0: (d.get(k) or [""])[i] if len(d.get(k) or []) > i else ""
    # --- recorder
    ch = g("CHUNK"); m = re.search(r"chunk (\d+):", ch)
    cnum = int(m.group(1)) if m else -1
    drops = re.search(r"drops (\d+), sequence gaps (\d+)", ch)
    edges = [int(x) for x in re.findall(r"\d+", (re.search(r"edges \[([^\]]*)\]", ch) or [None, ""])[1])] if "edges [" in ch else []
    pps = int((re.search(r"pps rows (\d+)", ch) or [0, 0])[1])
    age = int(g("CHUNKAGE") or 9999)
    alert("rec", g("RECPID") != "alive", "RECORDER PROCESS IS NOT RUNNING")
    alert("chunkage", age > 180, f"NO NEW CHUNK FOR {age} S (recorder stalled?)")
    alert("drops", bool(drops) and (int(drops.group(1)) > 0 or int(drops.group(2)) > 0), f"RECORDER LOST EVENTS: {drops.group(0) if drops else ''}")
    alert("verify", bool(ch) and "verified" not in ch, "LAST CHUNK NOT VERIFIED")
    sup = g("SUPERVISOR").split()
    alert("services", sup != ["active"] * 3, f"SERVICE DOWN: gpsdo-week/serial-log/tunnel = {' '.join(sup)}")
    if edges and len(edges) == 13:
        if ref_edges is None: ref_edges = edges
        low = [i + 1 for i, (e, r) in enumerate(zip(edges, ref_edges)) if e < 0.8 * r]
        alert("edges", bool(low), f"CHANNEL(S) {low} LOST EDGES (cable or unit output?) edges={edges}")
        base = sorted(edges)[6]                         # a locked unit's count (the median)
        # ch 10 (HP) always chatters; ch 9 (unit 9) chatters intermittently (~4k extra a minute,
        # 2026-12-10, even with its cable tightened): alert on it only past 25% extra.  Ch 13 (the
        # Rb) always runs a few % extra: +4.0% all through the basement baseline (+15.6% after the
        # 19:41Z bench visit), +1.5% rising to +5% on the roof as it cooled: alert only past 10%
        lim = {8: 1.25, 12: 1.10}
        high = [i + 1 for i, e in enumerate(edges) if i != 9 and e > lim.get(i, 1.05) * base]
        alert("chatter", bool(high), f"CHANNEL(S) {high} CHATTERING (extra edges: signal breaking up) edges={edges}")
    if pps:
        if pps < max_pps - 50:
            out("EVENT", f"PPS rows per chunk fell {max_pps} -> {pps} (a unit's PPS stopped or changed)")
        max_pps = max(max_pps, pps) if pps >= max_pps - 50 else max_pps
    # --- temperatures
    tl = g("TEMPS"); temps = {}
    for sid, v in re.findall(r"[0-9A-F]{12}([0-9A-F]{4})=([0-9.]+)", tl):
        if sid in PROBES: temps[PROBES[sid]] = float(v)
    bt = [float(v) for v in re.findall(r"0x4[8-F]=([0-9.]+)", tl)]
    if bt: temps["board"] = max(bt)
    try: temps["die"] = float(g("DIE"))
    except ValueError: pass
    for k, lim in TMAX.items():
        if k in temps: alert(f"hot_{k}", temps[k] > lim, f"{k.upper()} TEMPERATURE {temps[k]:.1f} C (limit {lim})")
    temp_hist = [(t, h) for t, h in temp_hist if t > t0 - 900] + [(t0, temps)]
    for k in PROBES.values():
        old = [h[k] for t, h in temp_hist if k in h]
        if len(old) > 3:
            alert(f"rise_{k}", old[-1] - min(old) > 5, f"{k.upper()} ROSE {old[-1]-min(old):.1f} C IN 15 MIN (sun on it?)")
    alert("temperr", int(g("TEMPERR") or 0) >= 6, f"1-WIRE PROBES FAILING ({g('TEMPERR')} of the last 10 reads)")
    alert("tempage", int(g("TEMPAGE") or 0) > 200, "TEMPERATURE LOG NOT UPDATING")
    # --- platform
    wifi = g("WIFI").split()
    try:
        alert("wifi", int(wifi[0]) < -80, f"WIFI WEAK: {wifi[0]} dBm")
    except (ValueError, IndexError):
        pass
    alert("disk", int(g("DISK") or 99999) < 1000, f"SD CARD NEARLY FULL: {g('DISK')} MB free")
    alert("mem", int(g("MEM") or 999) < 60, f"PYNQ LOW ON MEMORY: {g('MEM')} MB")
    usb = int(g("USBDISC") or 0); uv = int(g("UVOLT") or 0)
    usb0 = usb if usb0 is None else usb0; uv0 = uv if uv0 is None else uv0
    alert("usb", usb > usb0, f"USB DISCONNECT IN KERNEL LOG ({usb - usb0} new): a USB serial/LB cable or hub moved")
    alert("uvolt", uv > uv0, "UNDER-VOLTAGE / OVER-CURRENT IN KERNEL LOG")
    for s in d.get("SAGE", []):
        u, a = s.split()
        lim = 900 if u.startswith("fe5680a") else 150
        alert(f"serial_{u}", int(a) > lim, f"SERIAL LOG {u} SILENT FOR {a} S")
    alert("lbage", int(g("LBAGE") or 0) > 120, "LEO BODNAR STATUS NOT UPDATING")
    # --- locks and antennas
    tm = {x.split(",")[0]: x for x in d.get("TM4", [])}
    st = {}
    st["TM-4"] = tm.get("#80", "?").split(",")[-1]
    zy = {x.split(" ", 1)[0]: x.split(" ", 1)[1] if " " in x else "" for x in d.get("ZYT", [])}
    st["ZYT"] = zy.get("GPSL", "?")
    st["TF"] = g("TF").replace("CLOCK Current clock state: ", "") if g("TF").startswith("CLOCK") else "?"
    lb = {}
    for x in d.get("LB", []):
        dev, key, val = x.split()
        lb.setdefault(LBSER.get(dev.split(":")[-1], dev), {})[key] = val
    for name, kv in lb.items():
        st[name] = "locked" if kv.get("gps_lock") == "True" and kv.get("pll_locked") == "True" else f"gps={kv.get('gps_lock')} pll={kv.get('pll_locked')}"
        alert(f"ant_{name}", kv.get("antenna_ok") == "False", f"{name} ANTENNA FAULT")
    sats = {}
    gga = {x.split()[0]: x.split()[1] if len(x.split()) > 1 else "" for x in d.get("GGA", [])}
    for u in ("tm4313", "bg7tbl_green_silver"):
        q = gga.get(u, ",").split(",")
        st[u] = f"fix{q[0]}"
        sats[u] = q[1] if len(q) > 1 else "?"
    alert("ant_TM4", tm.get("#65", "#65,0,0,0").split(",")[2:3] == ["1"], "TM-4 ANTENNA FAULT (#65)")
    alert("tm4_10m", tm.get("#65", "#65,0,0,0").split(",")[3:4] == ["1"], "TM-4 10 MHZ OUTPUT FAULT (#65)")
    alert("ant_TM4313", g("TM4313TXT") not in ("ANTENNA OK", ""), f"TM4313 ANTENNA: {g('TM4313TXT')}")
    alert("ant_ZYT", zy.get("HARD", "NONE") not in ("NONE", ""), f"ZYT HARDWARE ALARM: {zy.get('HARD')}")
    for name, s in st.items():
        prev = locks.get(name)
        if prev is not None and s != prev:
            out("EVENT", f"{name}: {prev} -> {s}")
        locks[name] = s
        good = s in ("9", "Locked", "locked") or (name in ("tm4313", "bg7tbl_green_silver") and s.startswith(("fix1", "fix2")))
        if good and name not in first_lock:
            first_lock[name] = t0
            if prev is not None:
                out("EVENT", f"{name} LOCKED, {(t0 - POWER_ON) / 60:.0f} min after power-on")
        alert(f"lost_{name}", name in first_lock and not good and t0 - first_lock[name] > 60,
              f"{name} LOST LOCK/FIX after having it (now {s})")
    if t0 - last_status >= 300:
        last_status = t0
        tt = " ".join(f"{k}={v:.1f}" for k, v in temps.items())
        out("STATUS", f"chunk {cnum} ({age}s ago) {drops.group(0) if drops else '?'}; pps {pps}; edges {edges}; "
            f"temps {tt}; wifi {g('WIFI')}; disk {g('DISK')}MB; locks: " + ", ".join(f"{k}={v}" for k, v in st.items())
            + f"; TM-4 mode #64={tm.get('#64', '?').split(',')[-1]} sats={tm.get('#52', '?').split(',')[-1]}; "
            f"sats tm4313={sats.get('tm4313')} bg7={sats.get('bg7tbl_green_silver')}; ZYT {zy.get('TFOM', '')} {zy.get('SURVEY', '')}; TF sats {g('TF', 1).replace('SATS ', '')}; "
            f"alerts open: {len(active)}")
    time.sleep(max(5, 60 - (time.time() - t0)))
