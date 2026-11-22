#!/usr/bin/env python3
"""Run every free CLI autorouter on one board, same time limit, logs streamed (route image, native arm64).

    docker compose run --rm -T pcb hardware/pipeline/route.py export build/pcb/v2-1row-120deg/rx-adc-32/rx-adc-32.kicad_pcb
    docker compose run --rm -T route "python3 hardware/pipeline/route_bench.py rx-adc-32 600"
    tail -f build/pcb/v2-1row-120deg/rx-adc-32/bench/rx-adc-32-*.log            # live
Outputs build/pcb/v2-1row-120deg/<board>/bench/<board>-<router>.ses (or .kicad_pcb); score them with bench_score.py in the pcb image.
"""

import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CPUS = str(os.cpu_count())


def routers(dsn: Path, pcb: Path, out: Path, t: int) -> dict:
    ses = lambda name: out.with_name(f"{out.name}-{name}.ses")
    return {
        "fastroute": ([
            "fastroute", "-de", str(dsn), "-do", str(ses("fastroute")), f"--max-time={t}", "--multi-start=4",
            f"--router.autorouter.max_threads={CPUS}", "--router.fanout.enabled=false",
            "--router.min_trace_width_um=100"], ses("fastroute")),
        "traxide": (["traxide", "route", str(dsn), "-o", str(ses("traxide")), "--time-limit", str(t), "-j", CPUS],
                    ses("traxide")),
        "copperroute": (["copperroute", "route", str(dsn), "-o", str(ses("copperroute")), "--timeout", str(t)],
                        ses("copperroute")),
        "freerouting": (["java", "-jar", "/opt/freerouting.jar", "--gui.enabled=false", "-de", str(dsn), "-do",
                         str(ses("freerouting")), "-mt", CPUS, "--router.fanout.enabled=false",
                         "--router.optimizer.enabled=false"], ses("freerouting")),
        # autoplan's chain fails on these boards; its router alone routes them (GND/+5VA vias drop into the planes)
        "kicadroutingtools": (["python3", "/opt/krt/py_router/route.py", "--nets", "*", "--", str(pcb),
                               str(out.with_name(f"{out.name}-kicadroutingtools.kicad_pcb"))],
                              out.with_name(f"{out.name}-kicadroutingtools.kicad_pcb")),
    }


def run(name, cmd, result: Path, log: Path, limit: float) -> str:
    result.unlink(missing_ok=True)
    t0, last = time.time(), 0.0
    with open(log, "w", encoding="utf-8") as fh:
        fh.write(" ".join(cmd) + "\n")
        fh.flush()
        proc = subprocess.Popen(cmd, stdout=fh, stderr=subprocess.STDOUT, cwd="/opt/krt" if "krt" in cmd[1] else None)
        while proc.poll() is None:
            time.sleep(2)
            t = time.time() - t0
            if t - last >= 30:
                fh.write(f"--- heartbeat {t:.0f} s / hard limit {limit:.0f} s\n")
                fh.flush()
                last = t
            if t > limit:
                proc.kill()
                fh.write(f"--- hard limit {limit:.0f} s reached, killed\n")
                break
    status = f"{'result' if result.exists() else 'NO RESULT'} exit {proc.returncode} {time.time() - t0:.0f} s"
    print(f"{name:18s} {status}", flush=True)
    return status


def main() -> None:
    board, t = sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 600
    only = sys.argv[3].split(",") if len(sys.argv) > 3 else None
    pcb = ROOT / "build" / "pcb" / "v2-1row-120deg" / board
    bench = pcb / "bench"
    bench.mkdir(exist_ok=True)
    for name, (cmd, result) in routers(pcb / f"{board}.dsn", pcb / f"{board}.kicad_pcb", bench / board, t).items():
        if only is None or name in only:
            run(name, cmd, result, bench / f"{board}-{name}.log", t + 120)


if __name__ == "__main__":
    main()
