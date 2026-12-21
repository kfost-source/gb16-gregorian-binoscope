# Copied on 2026-12-15 (design rev J, P3-FW-6) from dvp/stage3/firmware_motion/fixture/gen_unit_credentials.py, unchanged below this
# header: the programming-station reference implementation that writes the factory NVS read by the Smart Web Server fork.
"""
gen_unit_credentials.py -- R6.11 / R6.12: per-unit credentials for the GB-16 Wi-Fi module (ESP32, Smart Web Server),
generated at the production programming station.  Reference implementation for the fixture software.

For each serial number it makes:
  * Wi-Fi access-point passphrase (WPA2/WPA3-PSK): 20 symbols from a 31-symbol alphabet without look-alikes,
    printed in 4 groups of 5 -> log2(31) x 20 = 99.1 bits
  * web-settings password (Smart Web Server PASSWORD_DEFAULT replacement): 12 symbols -> 59.4 bits
  * OTA password (ArduinoOTA): 20 symbols -> 99.1 bits, never printed (service use; recorded hashed only)
  * SSID "GB16-<last 5 of serial>"
and writes
  * <serial>_nvs.csv     input for ESP-IDF nvs_partition_gen.py (namespace 'factory'); flashed into a dedicated NVS
                         partition, optionally encrypted (XTS-AES) per the ESP-IDF tool [REF ESP-IDF docs, 2026-12-15]
  * <serial>_label.txt   the text of the label printed for the unit and the quick-start card (passphrase, SSID, QR payload)
  * production_record.csv  serial, SSID, firmware tags, SHA-256 of (salt + secret) for each secret, salt; no plaintext
Secrets come from the OS CSPRNG (Python 'secrets').  The plaintext exists only in the device, on its label and card.

Self-check (run with --selftest N): N units, all secrets distinct, alphabet and lengths as specified.
    python gen_unit_credentials.py --demo out/fixture_demo      (writes 3 DEMO units, marked as such)
"""
import csv
import hashlib
import math
import os
import secrets
import sys

ALPHABET = "23456789ABCDEFGHJKLMNPQRSTUVWXYZ"[:31]     # no 0/O, 1/I, no lower case: read off a label in red light
FW = dict(onstepx="10.30b+gb16 (tag to be set at release)", sws="2.11d+gb16 (tag to be set at release)")


def secret(n):
    return "".join(secrets.choice(ALPHABET) for _ in range(n))


def h(salt, s):
    return hashlib.sha256(bytes.fromhex(salt) + s.encode()).hexdigest()


def make_unit(serial):
    psk, web, ota = secret(20), secret(12), secret(20)
    return dict(serial=serial, ssid=f"GB16-{serial[-5:]}", psk="-".join(psk[i:i + 5] for i in range(0, 20, 5)), web=web, ota=ota)


def write_unit(u, outdir, demo=False):
    tag = "DEMO-NOT-A-REAL-UNIT " if demo else ""
    with open(os.path.join(outdir, f"{u['serial']}_nvs.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["key", "type", "encoding", "value"])
        w.writerow(["factory", "namespace", "", ""])
        for k in ("serial", "ssid", "psk", "web", "ota"):
            w.writerow([k, "data", "string", u[k]])
    with open(os.path.join(outdir, f"{u['serial']}_label.txt"), "w") as f:
        f.write(f"{tag}GB-16 serial {u['serial']}\nWi-Fi: {u['ssid']}\nPassword: {u['psk']}\nSettings password: {u['web']}\n"
                f"QR: WIFI:T:WPA;S:{u['ssid']};P:{u['psk']};;\n")
    salt = secrets.token_hex(16)
    return dict(serial=u["serial"], ssid=u["ssid"], salt=salt, psk_sha256=h(salt, u["psk"]), web_sha256=h(salt, u["web"]),
                ota_sha256=h(salt, u["ota"]), onstepx=FW["onstepx"], sws=FW["sws"], demo=demo)


def selftest(n):
    units = [make_unit(f"GB16{k:06d}") for k in range(n)]
    secrets_all = [u[k] for u in units for k in ("psk", "web", "ota")]
    ok = len(set(secrets_all)) == len(secrets_all)
    ok &= all(set(u["psk"].replace("-", "")) <= set(ALPHABET) and len(u["psk"]) == 23 and len(u["web"]) == 12 for u in units)
    bits = dict(psk=20 * math.log2(len(ALPHABET)), web=12 * math.log2(len(ALPHABET)), ota=20 * math.log2(len(ALPHABET)))
    return dict(units=n, all_distinct=bool(len(set(secrets_all)) == len(secrets_all)), format_ok=bool(ok), entropy_bits=bits,
                alphabet=ALPHABET, alphabet_size=len(ALPHABET))


if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[1] == "--demo":
        out = sys.argv[2]
        os.makedirs(out, exist_ok=True)
        recs = [write_unit(make_unit(f"DEMO{k:05d}"), out, demo=True) for k in range(3)]
        with open(os.path.join(out, "production_record.csv"), "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(recs[0].keys()))
            w.writeheader()
            w.writerows(recs)
        print("demo written to", out)
    else:
        import json
        n = int(sys.argv[2]) if len(sys.argv) > 2 else 2000
        print(json.dumps(selftest(n), indent=1))
