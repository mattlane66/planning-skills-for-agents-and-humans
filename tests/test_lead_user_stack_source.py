"""Public community selection, provenance and provider failure controls."""

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

LEAD = Path(__file__).resolve().parents[1] / "lead-user-research"
sys.path.insert(0, str(LEAD / "scripts"))
from evidence_followup import supported_original
from social_research import ProviderUnavailable
from stack_source import StackExchange


class StackSourceTests(unittest.TestCase):
    def test_domain_aware_preview_from_brief_only(self):
        with tempfile.TemporaryDirectory() as temp:
            cli = [sys.executable, str(LEAD / "scripts" / "run_research.py"), "--workspace", str(Path(temp) / "study")]
            subprocess.run(cli + ["start", "--situation", "An individual repairs unrelated bookbindings.",
                                  "--decision", "Can these tasks stay independent?"], check=True, capture_output=True)
            out = subprocess.check_output(cli + ["investigate", "--preview", "--adaptive", "--domain-aware"], text=True)
            plan = json.loads(out)
        self.assertEqual(["stackexchange-crafts"], plan["providers"])
        self.assertEqual("bookbindings", plan["queries"][0]["query"])

    def test_bounded_original_and_answer_provenance(self):
        provider = StackExchange("crafts")
        ref = "https://crafts.stackexchange.com/questions/7"
        self.assertEqual(ref, supported_original(ref + "/a-label"))
        self.assertFalse(provider.accepts("record:https://crafts.stackexchange.com.attacker.invalid/questions/7"))
        rows = {"items": [{"question_id": 7, "answer_id": 20, "body": "<p>Public text</p><script>hidden</script>"},
                          {"question_id": 8, "answer_id": 21, "body": "wrong original"}],
                "backoff": 15}
        with patch("stack_source.request_json", return_value=rows) as api:
            hit, = provider.search(f"thread:{ref}", 3)
            self.assertEqual(ref, hit.thread_url)
            self.assertEqual(f"{ref}#20", hit.primary_url)
            self.assertEqual("Public text", hit.snippet)
            with self.assertRaises(ProviderUnavailable):
                provider.search(f"record:{ref}", 1)
            self.assertEqual(1, api.call_count)
