#!/usr/bin/env python3
"""controller_supervisor.py — Quan ly controller (detector.py) va DOI BASELINE live.

Doc logs/baseline_cmd (b0/b1/b2/b3); khi gia tri thay doi -> khoi dong lai detector
voi cau hinh baseline tuong ung (co retry khi RAM segfault). Neu detector chet giua
chung cung tu dung lai. Chay bang sudo (vi detector can quyen + moi truong P4).

  sudo env "PATH=$PATH" P4_UTILS="$P4_UTILS" python3 controller/controller_supervisor.py \\
      --p4info build/telemetry.p4.p4info.txtpb --bmv2 build/telemetry.json --initial b3

Baseline:
  B0 = model + KHONG giam thieu (phat hien nhung khong chan)
  B1 = nguong tinh (khong model) + chan tho
  B2 = model + chan tho
  B3 = model + chan co muc tieu + phan hoi LSR  (he thong nhom)
"""
import argparse
import os
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DETECTOR = os.path.join(ROOT, "controller", "detector.py")
READY = os.path.join(ROOT, "logs", "detector_ready")
VALID = ("b0", "b1", "b2", "b3")


def flags_for(bl, p4info, bmv2):
    model = os.path.join(ROOT, "models", "rf.pkl")
    out = os.path.join(ROOT, "logs", "realtime.csv")
    base = [sys.executable, DETECTOR, "--p4info", p4info, "--bmv2", bmv2, "--out", out]
    if bl == "b0":
        return base + ["--model", model, "--no-mitigation"]
    if bl == "b1":
        return base + ["--mitigation", "coarse"]                 # nguong tinh + chan tho
    if bl == "b2":
        return base + ["--model", model, "--mitigation", "coarse"]
    return base + ["--model", model, "--mitigation", "targeted", "--feedback"]  # b3


def kill_detector():
    subprocess.run(["pkill", "-9", "-f", "controller/detector.py"],
                   stderr=subprocess.DEVNULL)


def start(bl, p4info, bmv2):
    """Khoi dong detector cho baseline bl, retry khi segfault (RAM)."""
    for k in range(1, 21):
        try:
            os.remove(READY)
        except OSError:
            pass
        kill_detector()
        time.sleep(1)
        logf = open("/tmp/live_ctrl.log", "ab")
        p = subprocess.Popen(flags_for(bl, p4info, bmv2), stdout=logf,
                             stderr=subprocess.STDOUT)
        for _ in range(8):
            time.sleep(1)
            if os.path.exists(READY):
                print("[sup] controller %s OK (lan %d)" % (bl.upper(), k), flush=True)
                return p
            if p.poll() is not None:
                break           # crash som -> thu lai
        try:
            p.kill()
        except Exception:
            pass
        print("[sup] %s crash (RAM?), thu lai %d" % (bl.upper(), k), flush=True)
    print("[sup] KHONG khoi dong duoc controller %s" % bl.upper(), flush=True)
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--p4info", required=True)
    ap.add_argument("--bmv2", required=True)
    ap.add_argument("--initial", default="b3")
    ap.add_argument("--cmd-file", default=os.path.join(ROOT, "logs", "baseline_cmd"))
    a = ap.parse_args()
    os.makedirs(os.path.join(ROOT, "logs"), exist_ok=True)

    cur = a.initial if a.initial in VALID else "b3"
    with open(a.cmd_file, "w") as f:
        f.write(cur)
    proc = start(cur, a.p4info, a.bmv2)
    try:
        while True:
            time.sleep(1)
            try:
                want = open(a.cmd_file).read().strip().lower()
            except OSError:
                want = cur
            if want in VALID and want != cur:
                print("[sup] doi baseline %s -> %s" % (cur.upper(), want.upper()), flush=True)
                cur = want
                proc = start(cur, a.p4info, a.bmv2)
            elif proc is not None and proc.poll() is not None:
                print("[sup] controller chet, dung lai %s" % cur.upper(), flush=True)
                proc = start(cur, a.p4info, a.bmv2)
    except KeyboardInterrupt:
        pass
    finally:
        kill_detector()


if __name__ == "__main__":
    main()
