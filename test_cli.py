import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parent


def run(source, output):
    return subprocess.run([sys.executable, str(ROOT / "status_page.py"), "--input", str(source),
                           "--output", str(output)], capture_output=True, text=True, timeout=5)


class StatusTests(unittest.TestCase):
    def test_example_worst_state_and_incident_order(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "out.html"
            r = run(ROOT / "services.json", p)
            self.assertEqual(r.returncode, 0, r.stderr)
            page = p.read_text()
            self.assertIn("Overall:</strong> Degraded", page)
            self.assertLess(page.index("Order lookup latency"), page.index("Scheduled export update"))

    def test_escapes_all_text_and_will_not_overwrite(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)
            source, output = p / "src.json", p / "out.html"
            source.write_text(json.dumps({"title": "<demo>", "services": [
                {"name": "<script>one</script>", "status": "operational"}],
                "incidents": [{"title":"<event>", "summary":"Raw <b>not HTML</b>",
                               "status":"resolved", "started_at":"2026-12-01T12:00:00+02:00"}]}))
            first = run(source, output)
            self.assertEqual(first.returncode, 0, first.stderr)
            before = output.read_text()
            self.assertIn("&lt;script&gt;one&lt;/script&gt;", before)
            self.assertIn("&lt;b&gt;not HTML&lt;/b&gt;", before)
            self.assertIn("2026-12-01T10:00:00+00:00", before)
            self.assertNotIn("<script>", before)
            self.assertEqual(run(source, output).returncode, 2)
            self.assertEqual(output.read_text(), before)

    def test_bad_status_leaves_no_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)
            source, output = p / "src.json", p / "out.html"
            source.write_text('{"title":"Test","services":[{"name":"API","status":"unknown"}]}')
            self.assertEqual(run(source, output).returncode, 2)
            self.assertFalse(output.exists())
