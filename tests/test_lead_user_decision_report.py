from html.parser import HTMLParser
from pathlib import Path
import sys
import tempfile
import unittest

LEAD = Path(__file__).resolve().parents[1] / "lead-user-research"
sys.path.insert(0, str(LEAD / "scripts"))
from render_decision_report import render, brief_html, inline, write_exclusive
from study_fingerprint import study_fingerprint


class ReportHTML(HTMLParser):
    def __init__(self, html):
        super().__init__()
        self.ids, self.links, self.tags = [], [], []
        self.feed(html)

    def handle_starttag(self, tag, attrs):
        self.tags.append(tag)
        values = dict(attrs)
        if "id" in values:
            self.ids.append(values["id"])
        if tag == "a" and values.get("href", "").startswith("#"):
            self.links.append(values["href"][1:])


class DecisionReportTests(unittest.TestCase):
    def test_static_reference_and_live_reports(self):
        for name in ("reference-study", "buildmap-coordination", "jupyter-notebook-continuity"):
            with self.subTest(name=name):
                root = LEAD / "examples" / name
                if (root / "study" / "manifest.json").is_file():
                    root = root / "study"
                before = study_fingerprint(root)
                html = render(root)
                parsed = ReportHTML(html)
                self.assertEqual(before, study_fingerprint(root))
                self.assertEqual(len(set(parsed.ids)), len(parsed.ids))
                self.assertFalse(set(parsed.links) - set(parsed.ids))
                self.assertNotIn("script", parsed.tags)
                self.assertIn("Decision Brief", html)
                self.assertIn("Decision at a glance", html)
                expected_sections = ("brief", "trends", "findings", "opportunity",
                                     "concepts", "uncertainty", "evidence-appendix")
                self.assertEqual(sorted(expected_sections, key=lambda ident: html.index('id="' + ident + '"')),
                                 list(expected_sections))
                self.assertIn("LU1 · Advancement on trend", html)
                self.assertIn("LU2 · Expected own-use benefit", html)
                self.assertIn("LU1 evidence", html)
                self.assertIn("LU2 evidence", html)
                self.assertIn("Recorded trends", html)
                self.assertIn("Recorded execution and review statuses", html)
                self.assertIn("Where value might be created", html)
                self.assertIn("What to do next", html)
                self.assertIn("Who should we learn from next?", html)
                self.assertNotIn("Reviewed professional profile", html)
                self.assertLess(html.index('id="brief"'), html.index('id="visual-evidence"'))
                self.assertLess(html.index('id="next-actions"'), html.index('id="evidence-appendix"'))
                self.assertIn("<details><summary>Full linked record index", html)
                self.assertNotIn("<details open>", html)
                printed = render(root, print_mode=True)
                self.assertIn("<details open><summary>Full linked record index", printed)
                self.assertIn("Evidence and record index", html)
                self.assertIn(before, html)
                if name == "reference-study":
                    self.assertIn("Synthetic reference fixture", html)
                    self.assertIn("Distinct linked finding records per need", html)
                    self.assertIn("3 (F2, F3, F4)", html)
                    self.assertIn("Recorded contradictory findings", html)

    def test_escape_and_markdown_table(self):
        html, _ = brief_html("# title\n\n| A | B |\n| --- | --- |\n| a\\|b | **safe** |\n\n- <img src=x onerror=alert(1)>\n")
        self.assertIn("a|b", html)
        self.assertIn("<strong>safe</strong>", html)
        self.assertNotIn("<img", html)
        self.assertNotIn('href="javascript:', inline("[unsafe](javascript:evil)"))
        self.assertIn('href="#e1"', inline("[E1](#e1)"))

    def test_exclusive_write(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "report.html"
            write_exclusive(target, b"first")
            with self.assertRaises(FileExistsError):
                write_exclusive(target, b"second")
            self.assertEqual(b"first", target.read_bytes())
            self.assertEqual(0o600, target.stat().st_mode & 0o777)


if __name__ == "__main__":
    unittest.main()
