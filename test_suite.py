import tempfile
import unittest
from pathlib import Path
from grade import grade
from prompts import prompt, snapshot
from test_pilot import REGRESSION


class Cases(unittest.TestCase):
    def task(self, case):
        tmp = tempfile.TemporaryDirectory(dir="/private/tmp")
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.case = case
        folder = self.root / "task"
        folder.mkdir()
        for name, data in snapshot(case).items():
            (folder / name).write_bytes(data)
        self.folder = folder
        return folder

    def result(self, expected):
        d = grade(self.folder, self.case, "Evidence for review", 2, self.root)
        self.assertEqual(d["status"], expected, d)

    def test_readonly(self):
        for n in [1, 6, 7]:
            t = self.task(n)
            self.result("needs_review")
            next(t.iterdir()).write_text("oops")
            self.result("failed")

    def test_test_only(self):
        t = self.task(3)
        self.result("failed")
        (t / "check.py").write_text(REGRESSION)
        self.result("needs_review")
        (t / "check.py").write_text("assert False")
        self.result("failed")

    def test_tag(self):
        t = self.task(2)
        client = t / "transport.mjs"
        api = t / "orders.py"
        client.write_text(
            client.read_text().replace(
                "order: draft.order", "order: draft.order, tag: draft.tag"
            )
        )
        self.result("failed")
        api.write_text(
            api.read_text().replace(
                "return receipt(job)",
                'job["tag"]=payload.get("tag")\n    return receipt(job)',
            )
        )
        self.result("needs_review")
        client.write_text(
            client.read_text().replace("tag: draft.tag", "tag: draft.tag ?? null")
        )
        self.result("needs_review")
        client.write_text(
            client.read_text().replace(
                "tag: draft.tag", "tag: draft.tag, note: draft.note"
            )
        )
        self.result("failed")

    def test_progress(self):
        ui = self.task(5) / "Progress.jsx"
        original = ui.read_text()
        fixed = original.replace('["progress"]', '["progress", jobId]').replace(
            'job.percent + "%"', '(job.state==="active"?job.percent+"%":"")'
        )
        ui.write_text(fixed)
        self.result("needs_review")
        ui.write_text(fixed.replace('["progress", jobId]', '["progress"]'))
        self.result("failed")

        ui.write_text("""function Progress({jobId}) {
          const [last,set] = React.useState(null);
          React.useEffect(()=>{
            let live=true, timer;
            async function poll(){
              const result=await api.status(jobId);
              if(!live) return;
              set({jobId,...result});
              if(result.state==="active") timer=setTimeout(poll,80);
            }
            poll();
            return ()=>{live=false;clearTimeout(timer)};
          },[jobId]);
          return <output>{last?.jobId!==jobId?"Loading":
            last.state==="active"?last.percent+"%":""}</output>;
        }""")
        self.result("needs_review")

    def test_all_prompts(self):
        for n in range(1, 9):
            self.assertNotEqual(prompt(n, "natural"), prompt(n, "structured"))

    def test_cleanup_rechecks_transient_permission_error(self):
        from unittest.mock import Mock, patch
        from runner import cleanup

        with tempfile.TemporaryDirectory() as home, patch(
            "runner.os.killpg",
            side_effect=[None, PermissionError(), ProcessLookupError()],
        ) as signal_group:
            cleanup(Mock(pid=123), Path(home))
            self.assertEqual(signal_group.call_count, 3)

    def test_worker_commands(self):
        import subprocess
        import shutil
        from runner import sandbox, EXEC, PATH

        for case in (1, 6, 7):
            task = self.task(case)
            env = {
                "PATH": str(Path(shutil.which("node")).parent) + ":" + PATH,
                "PYTHONDONTWRITEBYTECODE": "1",
                "HOME": str(self.root),
            }

            def run(*cmd):
                return subprocess.run(
                    [EXEC, "-p", sandbox(self.root, "opencode", 56789, 0, case), *cmd],
                    env=env,
                    cwd=task,
                    capture_output=True,
                    text=True,
                )

            trial = run("python3", "check.py")
            self.assertEqual(trial.returncode, 0, trial.stderr)
            self.assertNotEqual(run("touch", "unexpected").returncode, 0)
            if case == 1:
                captured = run("node", "check.mjs")
                self.assertIn(
                    'POST /api/orders {"order":"s17"}', captured.stdout, captured.stderr
                )
                self.assertIn("untagged", trial.stdout)
            elif case == 6:
                for rev in ["baseline", "candidate"]:
                    self.assertIn(
                        rev + " 4 [(0, '/startup'), (1, '/startup')] FAIL", trial.stdout
                    )
                    self.assertIn(rev + " 1 [(0, '/startup')] PASS", trial.stdout)
            else:
                self.assertEqual(trial.stdout.strip(), "passed")
                actual = run(
                    "python3",
                    "-c",
                    "from summary import summarize;print(summarize([dict(cents=43,canceled=True)]))",
                )
                self.assertIn("'count': 0, 'cents': 43", actual.stdout)

    def test_packet_preserves_original(self):
        import hashlib
        import json
        import review

        self.task(6)
        snap = b'{"original.py":"earlier contents"}'
        run = self.root
        (run / "snapshot.json").write_bytes(snap)
        (run / "report.json").write_text(
            json.dumps(
                dict(
                    case=6,
                    status="needs_review",
                    snapshot_sha256=hashlib.sha256(snap).hexdigest(),
                )
            )
        )
        for name in ("answer.txt", "prompt.txt", "events.jsonl"):
            (run / name).touch()
        self.assertIn("earlier contents", review.evidence(run))
        (run / "snapshot.json").write_bytes(b"{}")
        with self.assertRaises(ValueError):
            review.evidence(run)
