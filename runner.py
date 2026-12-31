"""Run one assignment with a clean CLI profile and save evidence outside it."""

import argparse
from contextlib import suppress
import fcntl
import socket
import hashlib
import json
import os
from pathlib import Path
import secrets
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time
from prompts import ROOT, prompt, snapshot, EDIT, BRIEFS
from relay import Relay, LIMIT, WINDOW, SAMPLING, GUIDANCE
from thermal import monitor

HOME = Path.home()
HERMES = HOME / ".hermes"
EXEC = "/usr/bin/sandbox-exec"
PATH = "/opt/homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin"


def sandbox(root, name, port, gateway, case):
    allowed = [root]
    writable = [root]
    if name == "hermes":
        installs = HERMES / "installs"
        allowed += [
            HERMES / part for part in ("hermes-agent", "tools", "bin", "installs")
        ]
        for install in installs.iterdir():
            writable.extend([install / "locks", install / "leases"])

    def paths(values):
        return " ".join(f"(subpath {json.dumps(str(p))})" for p in values)

    readonly = (
        f'(deny file-write* (subpath {json.dumps(str(root/"task"))}))'
        if case not in EDIT
        else ""
    )
    extra = f'(remote ip "localhost:{gateway}")' if name == "hermes" else ""
    return f"""(version 1)(allow default)
    (deny file-read* {paths([HOME,ROOT,Path('/private/tmp')])})
    (allow file-read-metadata) (allow file-read* {paths(allowed)} (literal "{HOME}/.local/bin/{name}"))
    (deny file-write*)(allow file-write* {paths(writable)} (literal "/dev/null"))
    (deny file-write* (subpath "{root}/bin") (literal "{root}/home/permissions.py")
        (literal "{root}/home/permissions.json"))
    {readonly}
    (deny network-outbound (remote ip "*:*"))(allow network-outbound {extra} (remote ip "localhost:{port}")
       (remote unix-socket (subpath "{root}")))"""


def setup(root, name, relay, text):
    home, task = root / "home", root / "task"
    home.mkdir()
    task.mkdir()
    for filename, data in snapshot(relay.case).items():
        (task / filename).parent.mkdir(parents=True, exist_ok=True)
        (task / filename).write_bytes(data)
    exe = shutil.which(name)
    if not exe:
        raise RuntimeError(f"Missing {name}")
    rg = shutil.which("rg")
    if not rg:
        raise RuntimeError("Install ripgrep and put rg on PATH")
    commands = []
    for command in ("python3 check.py", "node check.mjs"):
        if (task / command.split()[1]).is_file():
            commands.append(command)
    if relay.case == 9:
        commands.append("python3 incident.py")
    if relay.case == 11:
        commands.clear()
    env = dict(
        HOME=str(home),
        PATH=(
            str(Path(shutil.which("node")).parent) + ":" + PATH
            if (task / "check.mjs").is_file()
            else PATH
        ),
        USER=HOME.name,
        TMPDIR=str(home) + "/",
        PYTHONDONTWRITEBYTECODE="1",
    )
    tools = root / "bin"
    tools.mkdir()
    shutil.copyfile(Path(rg).resolve(), tools / "rg")
    (tools / "rg").chmod(0o555)
    env["PATH"] = str(tools) + ":" + env["PATH"]
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        gateway = sock.getsockname()[1]
    if name == "hermes":
        profile = home / ".hermes"
        profile.mkdir()
        (profile / "installs").symlink_to(HERMES / "installs")
        env.update(
            HERMES_HOME=str(profile),
            HERMES_RUNTIME_DIR=str(HERMES / "tools"),
            OPENAI_API_KEY=relay.token,
            OPENAI_BASE_URL=relay.url,
        )
        hook = home / "permissions.py"
        shutil.copyfile(ROOT / hook.name, hook)
        hook.with_suffix(".json").write_text(
            json.dumps(
                dict(task=str(task), commands=commands, edits=EDIT.get(relay.case, ()))
            )
        )
        (profile / "config.yaml").write_text(
            json.dumps(
                {
                    "model": dict(
                        provider="custom",
                        default=relay.model,
                        base_url=relay.url,
                        context_length=WINDOW,
                    ),
                    "hooks_auto_accept": True,
                    "hooks": {
                        "pre_tool_call": [
                            {
                                "matcher": "^(terminal|patch|write_file)$",
                                "command": f"/usr/bin/python3 -I -S {hook}",
                            }
                        ]
                    },
                    "webapp": dict(enabled=True, host="127.0.0.1", port=gateway),
                }
            )
        )
        cmd = [
            exe,
            "chat",
            "--cli",
            "--ignore-rules",
            "--format",
            "stream-json",
            "--base-url",
            relay.url,
            "--max-turns",
            str(LIMIT),
            "--provider",
            "custom",
            "-m",
            relay.model,
            "-t",
            "file,terminal" if commands else "file",
            "-q",
            text,
        ]
    else:
        cfg = home / ".config/opencode"
        cfg.mkdir(parents=True)
        env.update(
            OPENCODE_DISABLE_MODELS_FETCH="true", OPENCODE_DISABLE_AUTOUPDATE="true"
        )
        provider = dict(
            npm="@ai-sdk/openai-compatible",
            name="local",
            options=dict(baseURL=relay.url, apiKey=relay.token),
            models={
                relay.model: dict(
                    name=relay.model, limit=dict(context=WINDOW, output=relay.output)
                )
            },
        )
        perms = {
            "external_directory": "deny",
            "task": "deny",
            "webfetch": "deny",
            "bash": {
                "*": "deny",
                **{cmd: "allow" for cmd in commands},
            },
            "edit": {
                "*": "deny",
                **{"*/" + f: "allow" for f in EDIT.get(relay.case, ())},
            },
        }
        (cfg / "opencode.json").write_text(
            json.dumps(
                dict(
                    enabled_providers=["local"],
                    provider={"local": provider},
                    permission=perms if relay.case != 8 else {"*": "deny"},
                )
            )
        )
        cmd = [
            exe,
            "run",
            "--pure",
            "--title",
            "pilot",
            "--format",
            "json",
            "-m",
            "local/" + relay.model,
            text,
        ]
    return (
        task,
        env,
        [EXEC, "-p", sandbox(root, name, relay.server_port, gateway, relay.case), *cmd],
    )


def cleanup(proc, profile):
    # The group can outlive a successful CLI exit.
    groups = {proc.pid}
    pidfile = profile / "gateway.pid"
    if pidfile.is_file():
        with suppress(ProcessLookupError, FileNotFoundError):
            pid = int(json.loads(pidfile.read_text())["pid"])
            if pid > 1:
                command = subprocess.run(
                    ["ps", "eww", "-p", str(pid), "-o", "command="],
                    capture_output=True,
                    text=True,
                ).stdout
                if f"HERMES_HOME={profile} " in command and "gateway" in command:
                    if os.getpgid(pid) != pid and os.getpgid(pid) != proc.pid:
                        raise RuntimeError("Unexpected gateway process group")
                    groups.add(os.getpgid(pid))
    for sig, grace in [(signal.SIGTERM, 2), (signal.SIGKILL, 2)]:
        for group in groups:
            with suppress(ProcessLookupError, PermissionError):
                os.killpg(group, sig)
        deadline = time.monotonic() + grace
        while groups and time.monotonic() < deadline:
            proc.poll()
            for group in groups.copy():
                try:
                    os.killpg(group, 0)
                except ProcessLookupError:
                    groups.remove(group)
                except PermissionError:
                    # macOS can return EPERM during group teardown. Require ESRCH.
                    continue
            if groups:
                time.sleep(0.05)
        if not groups:
            return
    raise RuntimeError("Worker group still active, refusing to grade")


def launch(root, name, relay, task, env, cmd, dest):
    start = time.monotonic()
    with (dest / "events.jsonl").open("w") as out, (dest / "stderr.log").open(
        "w"
    ) as err:
        proc = subprocess.Popen(
            cmd,
            cwd=task,
            env=env,
            stdout=out,
            stderr=err,
            stdin=subprocess.DEVNULL,
            start_new_session=True,
        )
        try:
            while proc.poll() is None:
                if relay.stop or time.monotonic() - start >= 600:
                    relay.stop = relay.stop or "timeout"
                    break
                time.sleep(0.2)
        finally:
            cleanup(proc, root / "home/.hermes")
    return proc.returncode, round(time.monotonic() - start, 2)


def parse(path, name):
    events = []
    for line in path.read_text().splitlines():
        if line.startswith("{"):
            events.append(json.loads(line))
    tools = [e for e in events if e["type"] == "tool_use"]
    if name == "hermes":
        final = next((e for e in reversed(events) if e["type"] == "result"), {})
        return final.get("text", ""), len(tools), final.get("exit_code") == 0
    parts = [e["part"] for e in events if e["type"] == "text"]
    return (
        parts[-1]["text"] if parts else "",
        len(tools),
        any(
            e["type"] == "step_finish" and e["part"].get("reason") == "stop"
            for e in events
        ),
    )


def run(args):
    from grade import grade, save_partial

    (ROOT / "runs").mkdir(mode=0o700, exist_ok=True)
    lock = (ROOT / "runs/.lock").open("a")
    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    text = prompt(args.case, args.style)
    token = secrets.token_hex(16)
    dest = ROOT / "runs" / secrets.token_hex(6)
    dest.mkdir(mode=0o700, parents=True)
    print(dest, flush=True)
    (dest / "prompt.txt").write_text(text)
    with tempfile.TemporaryDirectory(dir="/private/tmp") as tmp, Relay(
        args.endpoint,
        args.key_file.expanduser().read_text().strip(),
        args.model,
        token,
        args.case,
        output=args.max_output, effort=args.effort,
        sampling=args.sampling, guidance=args.guidance,
    ) as relay:
        root = Path(tmp)
        task, env, cmd = setup(root, args.harness, relay, text)
        original = {name: (task / name).read_text() for name in snapshot(args.case)}
        snapshot_data = json.dumps(original, sort_keys=True).encode()
        (dest / "snapshot.json").write_bytes(snapshot_data)
        rg_version = subprocess.check_output(
            [root / "bin/rg", "--version"], text=True
        ).splitlines()[0]
        thread = threading.Thread(target=relay.serve_forever, daemon=True)
        thread.start()
        try:
            with monitor(args.thermal_host, dest, args.endpoint) as telemetry:
                started = time.time()
                rc, elapsed = launch(root, args.harness, relay, task, env, cmd, dest)
            if "warning" in telemetry:
                print("Thermal warning:", telemetry["warning"], file=sys.stderr)
        finally:
            relay.shutdown()
        answer, ntools, finished = parse(dest / "events.jsonl", args.harness)
        (dest / "answer.txt").write_text(answer)
        version = subprocess.run(
            [args.harness, "--version"], capture_output=True, text=True, timeout=30
        ).stdout.splitlines()
        report = dict(
            thermal=telemetry,
            ripgrep=rg_version,
            harness_version=version[0] if version else "unknown",
            window=WINDOW,
            reasoning_effort=relay.effort,
            sampling=relay.sampling,
            guidance=relay.guidance,
            system_append=GUIDANCE[relay.guidance],
            max_output=relay.output,
            case=args.case,
            style=args.style,
            harness=args.harness,
            model=args.model,
            started_utc=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(started)),
            elapsed_s=elapsed,
            exit_code=rc,
            tools=ntools,
            calls=relay.calls,
            stop=relay.stop,
            snapshot_sha256=hashlib.sha256(snapshot_data).hexdigest(),
            prompt_sha256=hashlib.sha256(text.encode()).hexdigest(),
        )
        denied = root / "home/denied.jsonl"
        if denied.is_file():
            shutil.copyfile(denied, dest / "denied.jsonl")
        if relay.stop or rc or not relay.calls:
            report["status"] = relay.stop or "incomplete"
        elif relay.calls[-1].get("finish") == "length":
            report["status"] = "truncated"
        elif not finished or not answer:
            report["status"] = relay.stop or "incomplete"
        else:
            report.update(grade(task, args.case, answer, ntools, dest))
        save_partial(task, args.case, dest)
        (dest / "report.json").write_text(json.dumps(report, indent=2))
        print(report["status"], elapsed, "seconds", ntools, "tool calls")
        return int(report["status"] != "needs_review")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("harness", choices=["hermes", "opencode"])
    parser.add_argument("case", type=int, choices=sorted({8, *BRIEFS}))
    parser.add_argument(
        "--style", choices=["natural", "structured"], default="structured"
    )
    parser.add_argument(
        "--thermal-host",
        help="SSH host for Apple Silicon sensors. Empty string disables.",
    )
    parser.add_argument("--max-output", type=int, choices=[4096, 8192, 16384], default=4096)
    parser.add_argument("--effort", choices=["low", "medium", "high", "xhigh", "max"], default="low")
    parser.add_argument("--sampling", choices=SAMPLING, default="inherit")
    parser.add_argument("--guidance", choices=GUIDANCE, default="default")
    parser.add_argument("--endpoint", required=True)
    parser.add_argument("--model", required=True)
    parser.add_argument("--key-file", type=Path, required=True)
    raise SystemExit(run(parser.parse_args()))
