"""Read a remote Mac's sensor stream and export a timeline from saved runs."""

from contextlib import contextmanager
import csv
from datetime import datetime, timezone
import json
import math
from pathlib import Path
import subprocess
import sys
import threading
import time
from urllib.parse import urlsplit

FIELDS = ("p_core_c", "e_core_c", "gpu_c", "fan0_rpm", "fan1_rpm", "system_w")
STATES = ("nominal", "fair", "serious", "critical")


def host_for(endpoint, config):
    if not config.exists():
        return None
    mapping = json.loads(config.read_text())
    if not isinstance(mapping, dict):
        raise ValueError("Expected a hostname mapping")
    host = mapping.get(urlsplit(endpoint).hostname)
    if host is not None and (not isinstance(host, str) or not host or "\0" in host):
        raise ValueError("Invalid SSH host")
    return host


def summary(rows):
    result = {"samples": len(rows)}
    for key in FIELDS:
        values = [r[key] for r in rows if key in r]
        if values:
            result[key] = dict(
                count=len(values),
                mean=round(sum(values) / len(values), 2),
                max=round(max(values), 2),
            )
    if rows:
        result["worst_pressure"] = STATES[max(r["thermal_state"] for r in rows)]
        result["max_gap_s"] = round(
            max((b["time"] - a["time"] for a, b in zip(rows, rows[1:])), default=0), 2
        )
    return result


@contextmanager
def monitor(host, dest, endpoint=None):
    report = {}
    if host is None and endpoint:
        try:
            host = host_for(endpoint, Path(__file__).with_name("thermal-hosts.json"))
        except (ValueError, OSError):
            report.update(samples=0, warning="Invalid thermal-hosts.json")
    if not host:
        yield report
        return
    rows = []
    ready = threading.Event()
    done = threading.Event()
    try:
        proc = subprocess.Popen(
            [
                "ssh",
                "-T",
                "-oBatchMode=yes",
                "-oConnectTimeout=4",
                "-oServerAliveInterval=5",
                "-oServerAliveCountMax=2",
                "--",
                host,
                "exec ~/.local/bin/delegation-sensors",
            ],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            text=True,
        )
    except OSError:
        report.update(samples=0, warning="Could not start SSH")
        yield report
        return

    def record():
        try:
            with (dest / "thermal.jsonl").open("x") as out:
                for line in proc.stdout:
                    row = json.loads(line)
                    state = row["thermal_state"]
                    if (
                        isinstance(state, bool)
                        or not isinstance(state, int)
                        or state not in range(4)
                    ):
                        raise ValueError("Invalid pressure")
                    for key in FIELDS:
                        if key in row and (
                            type(row[key]) not in (float, int)
                            or not math.isfinite(row[key])
                            or row[key] < 0
                        ):
                            raise ValueError("Invalid sensor value")
                    row["time"] = time.time()
                    print(json.dumps(row), file=out, flush=True)
                    rows.append(row)
                    ready.set()
            if not done.is_set():
                report["warning"] = "Sensor stream ended early"
        except (OSError, ValueError, TypeError, KeyError):
            report["warning"] = "Sensor stream unreadable"
        finally:
            ready.set()

    reader = threading.Thread(target=record, daemon=True)
    reader.start()
    try:
        if not ready.wait(6):
            report["warning"] = "Sensor startup exceeded six seconds"
        yield report
    finally:
        done.set()
        proc.stdin.close()
        try:
            proc.wait(timeout=2)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait()
        reader.join()
        proc.stdout.close()
        report.update(summary(rows))
        if not rows or time.time() - rows[-1]["time"] > 8 or report["max_gap_s"] > 8:
            report.setdefault("warning", "Missing sensor samples")
        elif not any(field in report for field in FIELDS):
            report.setdefault("warning", "Hardware sensors unavailable")


def timeline(folder):
    for path in folder.glob("*/thermal.jsonl"):
        report = path.with_name("report.json")
        if not report.exists():
            continue
        data = json.loads(report.read_text())
        for line in path.read_text().splitlines():
            row = json.loads(line)
            ts = row["time"]
            call = next(
                (
                    c
                    for c in data["calls"]
                    if "started_unix_s" in c
                    and c["started_unix_s"]
                    <= ts
                    <= c["started_unix_s"] + c.get("elapsed_s", 0)
                ),
                {},
            )
            yield [
                datetime.fromtimestamp(ts, timezone.utc).isoformat(),
                path.parent.name,
                data["model"],
                data["harness"],
                data["case"],
                data["style"],
                data["status"],
                *(row.get(k) for k in FIELDS),
                STATES[row["thermal_state"]],
                (call.get("usage") or {}).get("generation_tokens_per_second"),
            ]


if __name__ == "__main__":
    writer = csv.writer(sys.stdout)
    writer.writerow(
        [
            "utc",
            "run",
            "model",
            "harness",
            "case",
            "style",
            "status",
            *FIELDS,
            "pressure",
            "request_generation_tok_s",
        ]
    )
    writer.writerows(sorted(timeline(Path(__file__).resolve().parent / "runs")))
