"""Exercise the council Gateway helper against a stand-in for the Zendesk AI Gateway.

The real Gateway is reachable only inside Zendesk. These tests replace the
HTTPS connection with a fake that returns canned replies, so they prove the
helper's request and response handling, not Gateway access or model behavior.
Run from the repository root: python3 -m unittest discover -s tests -v
"""
import contextlib
import io
import json
import os
import sys
import unittest
from pathlib import Path
from unittest import mock

SCRIPTS = Path(__file__).resolve().parents[1] / "plugins/ta-skills/skills/council/scripts"
sys.path.insert(0, str(SCRIPTS))
import gateway_member  # noqa: E402

TOKEN = "standin-token-not-a-real-credential"
ANTHROPIC_OK = {
    "type": "message", "role": "assistant", "model": "claude-opus-5-5", "stop_reason": "end_turn",
    "content": [{"type": "thinking", "thinking": "..."}, {"type": "text", "text": "No baseline supports the 50% claim."}],
}
OPENAI_OK = {
    "model": "gpt-6.1-sol",
    "choices": [{"finish_reason": "stop", "message": {"role": "assistant", "content": "The savings claim is unsupported."}}],
}


class FakeResponse:
    def __init__(self, status, body):
        self.status = status
        self._raw = json.dumps(body).encode("utf-8")

    def read(self, _limit):
        return self._raw


class FakeConnection:
    """Stands in for http.client.HTTPSConnection and records what was sent."""
    sent = []
    reply = (200, {})

    def __init__(self, host, *args, **kwargs):
        self.host = host

    def request(self, method, path, body=None, headers=None):
        FakeConnection.sent.append(dict(host=self.host, method=method, path=path,
                                        body=json.loads(body) if body else None, headers=headers))

    def getresponse(self):
        return FakeResponse(*FakeConnection.reply)

    def close(self):
        pass


def run(args, reply):
    FakeConnection.sent = []
    FakeConnection.reply = reply
    out = io.StringIO()
    env = {"STANDIN_GATEWAY_TOKEN": TOKEN}
    with mock.patch.object(gateway_member.http.client, "HTTPSConnection", FakeConnection), \
            mock.patch.dict(os.environ, env, clear=True), contextlib.redirect_stdout(out):
        code = gateway_member.main(args + ["--token-env", "STANDIN_GATEWAY_TOKEN"])
    return code, json.loads(out.getvalue()), out.getvalue()


class GatewayStandIn(unittest.TestCase):
    def test_claude_review_completes_through_anthropic_route(self):
        code, result, raw = run(["--protocol", "anthropic", "--model", "claude-opus-5-5",
                                 "--provider", "anthropic", "--smoke-test"], (200, ANTHROPIC_OK))
        self.assertEqual((code, result["status"]), (0, "completed"))
        self.assertEqual(result["returned_model"], "claude-opus-5-5")
        self.assertEqual(result["review"], "No baseline supports the 50% claim.")
        sent = FakeConnection.sent[0]
        self.assertEqual((sent["host"], sent["method"], sent["path"]),
                         ("ai-gateway.zende.sk", "POST", "/anthropic/v1/messages"))
        self.assertEqual(sent["headers"]["Authorization"], "Bearer " + TOKEN)
        self.assertEqual(sent["headers"]["anthropic-version"], "2023-06-01")
        self.assertEqual(sent["body"]["model"], "claude-opus-5-5")
        self.assertIn("max_tokens", sent["body"])
        self.assertNotIn(TOKEN, raw)

    def test_openai_review_completes_through_openai_route(self):
        code, result, _ = run(["--protocol", "openai", "--model", "gpt-6.1-sol",
                               "--provider", "openai", "--smoke-test"], (200, OPENAI_OK))
        self.assertEqual((code, result["status"]), (0, "completed"))
        self.assertEqual(FakeConnection.sent[0]["path"], "/openai/v1/chat/completions")
        self.assertIn("max_completion_tokens", FakeConnection.sent[0]["body"])

    def test_expired_sign_in_is_reported_not_counted(self):
        code, result, raw = run(["--protocol", "anthropic", "--model", "claude-opus-5-5",
                                 "--provider", "anthropic", "--smoke-test"], (401, {}))
        self.assertEqual((code, result["status"], result["reason"]), (1, "failed", "authentication_required"))
        self.assertNotIn(TOKEN, raw)

    def test_truncated_claude_reply_is_not_a_completed_review(self):
        truncated = dict(ANTHROPIC_OK, stop_reason="max_tokens")
        code, result, _ = run(["--protocol", "anthropic", "--model", "claude-opus-5-5",
                               "--provider", "anthropic", "--smoke-test"], (200, truncated))
        self.assertEqual((code, result["reason"]), (1, "output_budget_exhausted"))

    def test_dynamic_router_model_is_refused_before_any_request(self):
        code, result, _ = run(["--protocol", "openai", "--model", "zendesk.smart",
                               "--provider", "openai", "--smoke-test"], (200, OPENAI_OK))
        self.assertEqual((code, result["reason"]), (1, "model_provider_not_fixed"))
        self.assertEqual(FakeConnection.sent, [])


if __name__ == "__main__":
    unittest.main()
