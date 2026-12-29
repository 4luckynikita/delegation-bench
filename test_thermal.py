import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from thermal import host_for, monitor, summary, timeline


class Thermal(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)
        self.dest = self.folder / "trial"
        self.dest.mkdir()

    def test_select_target(self):
        config = self.folder / "config.json"
        url = "http://studio.local:8000/v1"
        self.assertIsNone(host_for(url, config))
        config.write_text('{"studio.local":"studio"}')
        self.assertEqual(host_for(url, config), "studio")
        self.assertIsNone(host_for("http://other.local/v1", config))
        with patch("thermal.subprocess.Popen") as popen, monitor(
            None, self.dest
        ) as report:
            self.assertEqual(report, {})
            popen.assert_not_called()

    def test_invalid_mapping_does_not_stop_worker(self):
        with patch("thermal.__file__", str(self.folder / "thermal.py")):
            config = self.folder / "thermal-hosts.json"
            for content in ("{", "[]", '{"test":123}'):
                config.write_text(content)
                with monitor(None, self.dest, "http://test/v1") as report:
                    self.assertIn("warning", report)

    def test_interrupted_stream(self):
        with patch("thermal.subprocess.Popen") as popen:
            proc = popen.return_value
            proc.stdout = io.StringIO(
                '{"fan0_rpm":0,"thermal_state":0}\n{"system_w":"bad","thermal_state":1}\n'
            )
            with monitor("studio", self.dest) as report:
                pass
            self.assertEqual(report["samples"], 1)
            self.assertIn("warning", report)
            self.assertEqual(report["fan0_rpm"]["max"], 0)
            proc.stdin.close.assert_called_once()

    def test_timeline(self):
        rows = [
            dict(time=1000, fan1_rpm=0, thermal_state=0),
            dict(time=1005, fan1_rpm=1500, gpu_c=65, thermal_state=2),
        ]
        stats = summary(rows)
        self.assertEqual(stats["fan1_rpm"]["mean"], 750)
        self.assertEqual(stats["gpu_c"]["count"], 1)
        self.assertEqual(stats["worst_pressure"], "serious")
        self.assertEqual(stats["max_gap_s"], 5)
        (self.dest / "thermal.jsonl").write_text("\n".join(map(json.dumps, rows)))
        call = dict(
            started_unix_s=1003,
            elapsed_s=4,
            usage=dict(generation_tokens_per_second=47),
        )
        (self.dest / "report.json").write_text(
            json.dumps(
                dict(
                    model="test",
                    harness="hermes",
                    case=7,
                    style="natural",
                    status="incomplete",
                    calls=[{}, call],
                )
            )
        )
        first, second = timeline(self.folder)
        self.assertIsNone(first[-1])
        self.assertEqual(second[-2:], ["serious", 47])
