#!/usr/bin/env python3
"""
Automatic Network Failover Wi-Fi Switch
========================================
Monitors primary internet (ethernet) and auto-fails over to backup Wi-Fi.
Supports multiple backup sources with distinct buzzer alerts.

Backups (tried in order):
  1. S24 Ultra — WPA2 secured (your phone hotspot)
  2. Guest SSID — open network (someone else's phone/travel router)

Buzzer alerts:
  🎵 Startup         C4→E4→G4→C5 ascending
  🔴 Primary DOWN    E5→C5→E5→C5 urgent pulse
  📶 S24 connected   880→1100Hz double-beep
  🟢 Primary BACK    E5→G5→B5→D6 coin-up
  📻 Guest connected Morse code: "-.-. --- -. -. . -.-. - . -.." (CONNECTED)
  ⚠️  Both down       Urgent pulse every 15s

Uses iwd (iwctl) for Wi-Fi management.
"""

import subprocess
import time
import os
import sys
import logging

# ─── Configuration ───────────────────────────────────────────
JIO_IFACE       = "enp9s0"
WIFI_IFACE      = "wlxe84e068af44d"
S24_SSID        = "Manthan S24 Ultra"     # Primary backup (your phone)
S24_PSK         = "11111111"               # WPA2 password
GUEST_SSID      = ""                       # Secondary backup (open network, no password)
CHECK_INTERVAL  = 2                        # seconds
PING_TARGETS    = ["8.8.8.8", "1.1.1.1"]
PING_TIMEOUT    = 2                        # seconds
JIO_GATEWAY     = "192.168.29.1"
BEEP_HS_INTERVAL = 15                      # both-down beep interval
LOG_FILE        = "/var/log/jio-failover.log"

# ─── State machine ───────────────────────────────────────────
NORMAL      = "normal"        # Primary up, Wi-Fi off
FAILOVER    = "failing"       # Primary died, connecting
ON_S24      = "on_s24"        # On S24 Ultra backup
ON_GUEST    = "on_guest"      # On guest hotspot backup
BOTH_DOWN   = "both_down"     # Neither works

# ─── Logging ─────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[logging.FileHandler(LOG_FILE), logging.StreamHandler(sys.stdout)]
)
log = logging.getLogger("failover")


# ═══════════════════════════════════════════════════════════════
#  BUZZER / BEEP
# ═══════════════════════════════════════════════════════════════

def run(cmd, check=True, timeout=10):
    try:
        r = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=timeout)
        out = r.stdout.strip()
        if check and r.returncode != 0:
            log.warning(f"rc={r.returncode} | {cmd[:100]}")
        return out, r.returncode
    except Exception:
        return "", -1


def bz(notes):
    """Play beep pattern. notes: [(freq_hz, dur_ms, gap_ms), ...]"""
    parts = [f"beep -f {f} -l {d} -D {g}" for f, d, g in notes]
    run(" && ".join(parts), check=False)


def beep_startup():
    bz([(262, 200, 50), (330, 200, 50), (392, 200, 50), (523, 300, 0)])

def beep_primary_down():
    bz([(659, 100, 50), (523, 100, 50), (659, 100, 50), (523, 150, 0)])

def beep_s24_connected():
    bz([(880, 80, 40), (1100, 120, 0)])

def beep_primary_back():
    bz([(659, 100, 30), (784, 100, 30), (988, 100, 30), (1175, 250, 0)])

def beep_guest_connected():
    """Morse code 'CONNECTED' on buzzer:
    C (-.-.) O (---) N (-.) N (-.) E (.) C (-.-.) T (-) E (.) D (-..)"""
    bz([
        # C
        (800, 300, 100), (800, 100, 100), (800, 300, 100), (800, 100, 300),
        # O
        (800, 300, 100), (800, 300, 100), (800, 100, 300),
        # N
        (800, 300, 100), (800, 100, 300),
        # N
        (800, 300, 100), (800, 100, 300),
        # E
        (800, 100, 300),
        # C
        (800, 300, 100), (800, 100, 100), (800, 300, 100), (800, 100, 300),
        # T
        (800, 300, 300),
        # E
        (800, 100, 300),
        # D
        (800, 300, 100), (800, 100, 100), (800, 100, 100),
    ])


# ═══════════════════════════════════════════════════════════════
#  NETWORK CHECKS
# ═══════════════════════════════════════════════════════════════

def has_internet():
    for t in PING_TARGETS:
        _, rc = run(f"ping -I {JIO_IFACE} -c 1 -W {PING_TIMEOUT} {t}", check=False, timeout=3)
        if rc == 0:
            return True
    return False


def wifi_associated():
    out, rc = run(f"iw dev {WIFI_IFACE} link", check=False)
    return rc == 0 and "Connected to" in out


def wifi_has_ip():
    out, _ = run(f"ip -4 addr show dev {WIFI_IFACE} | grep 'inet '", check=False)
    return bool(out)


def get_wifi_gw():
    out, _ = run(f"ip route show dev {WIFI_IFACE} | grep '^default'", check=False)
    if out:
        parts = out.split()
        return parts[2] if len(parts) >= 3 else None
    return None


def ensure_jio_route():
    out, _ = run(f"ip route show dev {JIO_IFACE} | grep '^default'", check=False)
    if not out:
        run(f"ip route add default via {JIO_GATEWAY} dev {JIO_IFACE} metric 100", check=False)


def remove_jio_route():
    out, _ = run(f"ip route show dev {JIO_IFACE} | grep '^default'", check=False)
    if out:
        gw = out.split()[2] if len(out.split()) >= 3 else JIO_GATEWAY
        run(f"ip route del default via {gw} dev {JIO_IFACE}", check=False)


# ═══════════════════════════════════════════════════════════════
#  WI-FI (iwd)
# ═══════════════════════════════════════════════════════════════

def _connect_iwd(ssid):
    """Connect to SSID via iwctl. Returns True on association + IP."""
    if wifi_associated() and wifi_has_ip():
        return True

    # Associated but no IP
    if wifi_associated() and not wifi_has_ip():
        run("dhcpcd -n " + WIFI_IFACE + " 2>/dev/null", check=False)
        for _ in range(10):
            time.sleep(1)
            if wifi_has_ip():
                return True
        wifi_disconnect()

    run("ip link set " + WIFI_IFACE + " up", check=False)
    time.sleep(1)

    log.info(f"Connecting to '{ssid}' via iwd...")
    run(f"iwctl station {WIFI_IFACE} connect '{ssid}'", check=False, timeout=15)

    for i in range(10):
        time.sleep(2)
        if wifi_associated():
            log.info(f"Associated after ~{(i+1)*2}s")
            break
    else:
        return False

    run("dhcpcd -n " + WIFI_IFACE + " 2>/dev/null", check=False)
    for i in range(6):
        time.sleep(2)
        if wifi_has_ip():
            gw = get_wifi_gw()
            if gw:
                log.info(f"IP obtained, route via {gw}")
            return True

    run("dhcpcd " + WIFI_IFACE + " 2>/dev/null", check=False)
    time.sleep(4)
    return wifi_has_ip()


def scan_open_networks():
    """Scan for open (no password) Wi-Fi networks. Returns list of SSID names sorted by signal strength."""
    run("ip link set " + WIFI_IFACE + " up", check=False)
    time.sleep(1)

    out, rc = run(f"iw dev {WIFI_IFACE} scan 2>/dev/null", check=False, timeout=15)
    if rc != 0 or not out:
        return []

    # Parse BSS blocks: open networks have no 'Privacy' in capability and no 'RSN:'/'WPA:' section
    open_networks = []
    current_bss = {}
    in_rsn = False

    for line in out.split('\n'):
        line = line.strip()

        if line.startswith('BSS '):
            # Save previous BSS if open
            if current_bss.get('ssid') and not current_bss.get('has_security'):
                open_networks.append(current_bss)
            current_bss = {'has_security': False, 'signal': -100}
            in_rsn = False

        elif line.startswith('SSID:'):
            ssid = line.split('SSID:', 1)[1].strip()
            if ssid:
                current_bss['ssid'] = ssid

        elif line.startswith('signal:'):
            try:
                sig = line.split()[1]
                current_bss['signal'] = float(sig)
            except (IndexError, ValueError):
                pass

        elif line.startswith('capability:'):
            if 'Privacy' in line:
                current_bss['has_security'] = True

        elif line.startswith('RSN:') or line.startswith('WPA:'):
            current_bss['has_security'] = True
            in_rsn = True

        elif in_rsn and (line == '' or line.startswith('BSS ')):
            in_rsn = False
        elif in_rsn and 'Group cipher' in line:
            if '--' in line or 'none' in line.lower():
                current_bss['has_security'] = False

    # Don't forget the last BSS
    if current_bss.get('ssid') and not current_bss.get('has_security'):
        open_networks.append(current_bss)

    # Sort by signal strength (higher dBm = stronger)
    open_networks.sort(key=lambda x: x['signal'], reverse=True)
    return [n['ssid'] for n in open_networks]


def wifi_connect_s24():
    """Connect to S24 Ultra. Returns True on success."""
    return _connect_iwd(S24_SSID)


def wifi_connect_guest():
    """Connect to configured guest network. Returns True on success."""
    return _connect_iwd(GUEST_SSID)


def wifi_scan_and_connect():
    """Scan for any open network and connect to the strongest one."""
    log.info("Scanning for open networks...")
    open_ssids = scan_open_networks()
    if not open_ssids:
        log.warning("No open networks found")
        return False

    log.info(f"Found open networks: {open_ssids}")
    for ssid in open_ssids[:5]:  # Try top 5 strongest
        log.info(f"Trying open network '{ssid}'...")
        if _connect_iwd(ssid):
            log.info(f"Connected to open network '{ssid}'")
            return True

    return False


def wifi_connect_any():
    """Try S24 first, then configured guest, then scan for open. Returns ('source_name', True/False)."""
    if wifi_associated() and wifi_has_ip():
        return "unknown", True

    if S24_SSID:
        log.info("Attempting S24 Ultra...")
        if _connect_iwd(S24_SSID):
            return "s24", True

    if GUEST_SSID:
        log.info("Attempting guest network...")
        if _connect_iwd(GUEST_SSID):
            return "guest", True

    # Auto-scan for any open network
    log.info("Scanning for open networks...")
    if wifi_scan_and_connect():
        return "guest", True

    return "", False


def wifi_disconnect():
    log.info("Disconnecting Wi-Fi...")
    gw = get_wifi_gw()
    if gw:
        run(f"ip route del default via {gw} dev {WIFI_IFACE} 2>/dev/null", check=False)
    run("dhcpcd -k " + WIFI_IFACE + " 2>/dev/null", check=False)
    run("iwctl station " + WIFI_IFACE + " disconnect 2>/dev/null", check=False)
    time.sleep(1)
    run("ip addr flush dev " + WIFI_IFACE + " 2>/dev/null", check=False)
    run("ip link set " + WIFI_IFACE + " down", check=False)


# ═══════════════════════════════════════════════════════════════
#  MAIN
# ═══════════════════════════════════════════════════════════════

def main():
    state = NORMAL
    last_beep = 0.0
    first_run = True
    last_hb = time.time()

    log.info("=" * 52)
    log.info("  Network Failover Monitor — STARTING")
    log.info(f"  Primary: {JIO_IFACE} (gw {JIO_GATEWAY})")
    log.info(f"  Wi-Fi:   {WIFI_IFACE}")
    log.info(f"  S24:     {S24_SSID or '(not set)'}")
    log.info(f"  Guest:   {GUEST_SSID or '(not set)'}")
    log.info(f"  Check:   every {CHECK_INTERVAL}s")
    log.info("=" * 52)

    while True:
        try:
            jio_ok = has_internet()
            wifi_on = wifi_associated()

            # Heartbeat
            now = time.time()
            if now - last_hb >= 60:
                log.info(f"HB — Primary={'UP' if jio_ok else 'DOWN'}, "
                         f"WiFi={'on' if wifi_on else 'off'}, state={state}")
                last_hb = now

            # Startup
            if first_run:
                if jio_ok and wifi_on:
                    log.info("Startup: Primary up with stale Wi-Fi — cleaning up")
                    wifi_disconnect()
                elif not jio_ok and wifi_on:
                    log.info("Startup: On backup Wi-Fi")
                    state = ON_S24
                beep_startup()
                first_run = False

            # ── Primary UP ──
            if jio_ok:
                if state in (ON_S24, ON_GUEST, FAILOVER, BOTH_DOWN):
                    log.info("✓ Primary RESTORED")
                    beep_primary_back()
                    if wifi_on:
                        wifi_disconnect()
                    ensure_jio_route()
                    state = NORMAL

            # ── Primary DOWN ──
            else:
                if state == NORMAL:
                    log.warning("✗ Primary DOWN — failing over")
                    beep_primary_down()
                    remove_jio_route()
                    state = FAILOVER

                    src, ok = wifi_connect_any()
                    if ok:
                        if src == "s24":
                            state = ON_S24
                            log.info("✓ On S24 Ultra")
                            beep_s24_connected()
                        elif src == "guest":
                            state = ON_GUEST
                            log.info("✓ On guest hotspot")
                            beep_guest_connected()
                        else:
                            state = ON_S24
                            log.info("✓ Connected (unknown source)")
                            beep_s24_connected()
                    else:
                        state = BOTH_DOWN
                        log.warning("✗ No backup available")
                        last_beep = time.time()

                elif state == ON_S24 or state == ON_GUEST:
                    if not wifi_on:
                        log.warning("✗ Wi-Fi lost — reconnecting...")
                        src, ok = wifi_connect_any()
                        if ok:
                            if src == "guest":
                                state = ON_GUEST
                                beep_guest_connected()
                            else:
                                state = ON_S24
                                beep_s24_connected()
                        else:
                            state = BOTH_DOWN
                            last_beep = time.time()

                elif state == BOTH_DOWN:
                    t = time.time()
                    if t - last_beep >= BEEP_HS_INTERVAL:
                        beep_primary_down()
                        last_beep = t

                    # Retry every 10s
                    if int(t) % 10 < CHECK_INTERVAL:
                        log.info("Retrying...")
                        src, ok = wifi_connect_any()
                        if ok:
                            if src == "guest":
                                state = ON_GUEST
                                beep_guest_connected()
                            else:
                                state = ON_S24
                                beep_s24_connected()

            time.sleep(CHECK_INTERVAL)

        except KeyboardInterrupt:
            log.info("Stopped")
            sys.exit(0)
        except Exception as e:
            log.error(f"Error: {e}")
            time.sleep(CHECK_INTERVAL)


if __name__ == "__main__":
    if os.geteuid() != 0:
        print("Must be root")
        sys.exit(1)
    main()
