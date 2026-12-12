#!/usr/bin/env python3
"""Unit tests for bin/limit-reset using mocked Codex RPC and Claude HTTP backends."""

from __future__ import annotations

import importlib.machinery
import importlib.util
import json
import stat
import sys
import tempfile
import textwrap
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any


def _load_limit_reset():
    script_path = Path(__file__).resolve().parent / "limit-reset"
    loader = importlib.machinery.SourceFileLoader("limit_reset", str(script_path))
    spec = importlib.util.spec_from_loader("limit_reset", loader)
    assert spec is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules["limit_reset"] = module
    loader.exec_module(module)
    return module


lr = _load_limit_reset()


NOW = datetime(2026, 12, 12, 21, 0, 0, tzinfo=timezone.utc)


class FakeBackend:
    def __init__(
        self,
        name: str,
        candidates: list[lr.ResetCandidate],
        outcomes: dict[str, str] | None = None,
        fail_read: str | None = None,
        fail_redeem: dict[str, str] | None = None,
    ) -> None:
        self.name = name
        self._candidates = candidates
        self._outcomes = outcomes or {}
        self._fail_read = fail_read
        self._fail_redeem = fail_redeem or {}
        self.redeemed_ids: list[str] = []

    def list_candidates(self, now: datetime) -> list[lr.ResetCandidate]:
        _ = now
        if self._fail_read:
            raise lr.ProviderError(self._fail_read)
        return list(self._candidates)

    def redeem(self, candidate: lr.ResetCandidate) -> str:
        self.redeemed_ids.append(candidate.credit_id)
        if candidate.credit_id in self._fail_redeem:
            raise lr.ProviderError(self._fail_redeem[candidate.credit_id])
        return self._outcomes.get(candidate.credit_id, "reset")


class DurationParsingTests(unittest.TestCase):
    def test_valid_durations(self) -> None:
        self.assertEqual(lr.parse_duration("30m"), timedelta(minutes=30))
        self.assertEqual(lr.parse_duration("1h30m"), timedelta(hours=1, minutes=30))
        self.assertEqual(lr.parse_duration("2d"), timedelta(days=2))
        self.assertEqual(lr.parse_duration("45s"), timedelta(seconds=45))
        self.assertEqual(lr.parse_duration("120"), timedelta(seconds=120))

    def test_invalid_durations(self) -> None:
        for bad in ("", "0", "0m", "-5m", "10x", "m30", "1h-5m"):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    lr.parse_duration(bad)


class PolicyDecisionTests(unittest.TestCase):
    def test_dry_run_never_redeems_expiring_credit(self) -> None:
        backend = FakeBackend(
            "codex",
            [
                lr.ResetCandidate(
                    provider="codex",
                    credit_id="cred-expiring",
                    label="Full reset",
                    status="available",
                    expires_at=NOW + timedelta(minutes=10),
                    usable_now=True,
                    used_percent=42.0,
                    scope_key="codex:all",
                )
            ],
        )
        report = lr.evaluate_and_run(
            backend, now=NOW, within=timedelta(minutes=30), min_used=1.0, apply=False
        )
        self.assertTrue(report.ok)
        self.assertEqual(backend.redeemed_ids, [])
        self.assertEqual(report.decisions[0].action, "would_redeem")

    def test_apply_redeems_only_credits_within_window(self) -> None:
        backend = FakeBackend(
            "codex",
            [
                lr.ResetCandidate(
                    provider="codex",
                    credit_id="cred-no-expiry",
                    label="Perpetual",
                    status="available",
                    expires_at=None,
                    usable_now=True,
                    used_percent=80.0,
                    scope_key="codex:all",
                ),
                lr.ResetCandidate(
                    provider="codex",
                    credit_id="cred-expired",
                    label="Old",
                    status="available",
                    expires_at=NOW - timedelta(seconds=1),
                    usable_now=True,
                    used_percent=80.0,
                    scope_key="codex:all",
                ),
                lr.ResetCandidate(
                    provider="codex",
                    credit_id="cred-outside",
                    label="Future",
                    status="available",
                    expires_at=NOW + timedelta(minutes=30, seconds=1),
                    usable_now=True,
                    used_percent=80.0,
                    scope_key="codex:all",
                ),
                lr.ResetCandidate(
                    provider="codex",
                    credit_id="cred-inside",
                    label="Expiring soon",
                    status="available",
                    expires_at=NOW + timedelta(minutes=29),
                    usable_now=True,
                    used_percent=80.0,
                    scope_key="codex:all",
                ),
            ],
        )
        report = lr.evaluate_and_run(
            backend, now=NOW, within=timedelta(minutes=30), min_used=1.0, apply=True
        )
        self.assertTrue(report.ok)
        self.assertEqual(backend.redeemed_ids, ["cred-inside"])
        by_id = {d.credit_id: d.action for d in report.decisions}
        self.assertEqual(
            by_id,
            {
                "cred-expired": "ineligible",
                "cred-inside": "redeemed",
                "cred-outside": "keep",
                "cred-no-expiry": "keep",
            },
        )

    def test_min_used_prevents_wasting_reset_on_unused_window(self) -> None:
        backend = FakeBackend(
            "claude",
            [
                lr.ResetCandidate(
                    provider="claude",
                    credit_id="grant-zero",
                    label="Fable reset",
                    status="available",
                    expires_at=NOW + timedelta(minutes=5),
                    usable_now=True,
                    used_percent=0.0,
                    scope_key="claude:seven_day_overage_included",
                )
            ],
        )
        report = lr.evaluate_and_run(
            backend, now=NOW, within=timedelta(minutes=30), min_used=1.0, apply=True
        )
        self.assertEqual(backend.redeemed_ids, [])
        self.assertEqual(report.decisions[0].action, "keep")

        # Allowing min_used=0 permits resetting an unused window if explicitly requested.
        report_zero = lr.evaluate_and_run(
            backend, now=NOW, within=timedelta(minutes=30), min_used=0.0, apply=True
        )
        self.assertEqual(backend.redeemed_ids, ["grant-zero"])
        self.assertEqual(report_zero.decisions[0].action, "redeemed")

    def test_overlapping_scope_redeems_only_earliest_expiring(self) -> None:
        backend = FakeBackend(
            "claude",
            [
                lr.ResetCandidate(
                    provider="claude",
                    credit_id="grant-later",
                    label="Fable 2",
                    status="available",
                    expires_at=NOW + timedelta(minutes=20),
                    usable_now=True,
                    used_percent=50.0,
                    scope_key="claude:seven_day_overage_included",
                ),
                lr.ResetCandidate(
                    provider="claude",
                    credit_id="grant-sooner",
                    label="Fable 1",
                    status="available",
                    expires_at=NOW + timedelta(minutes=5),
                    usable_now=True,
                    used_percent=50.0,
                    scope_key="claude:seven_day_overage_included",
                ),
                lr.ResetCandidate(
                    provider="claude",
                    credit_id="grant-session",
                    label="5-hour reset",
                    status="available",
                    expires_at=NOW + timedelta(minutes=10),
                    usable_now=True,
                    used_percent=50.0,
                    scope_key="claude:five_hour",
                ),
            ],
        )
        report = lr.evaluate_and_run(
            backend, now=NOW, within=timedelta(minutes=30), min_used=1.0, apply=True
        )
        self.assertTrue(report.ok)
        self.assertEqual(backend.redeemed_ids, ["grant-sooner", "grant-session"])
        by_id = {d.credit_id: d.action for d in report.decisions}
        self.assertEqual(by_id["grant-sooner"], "redeemed")
        self.assertEqual(by_id["grant-session"], "redeemed")
        self.assertEqual(by_id["grant-later"], "skipped_after_reset")

    def test_subsecond_positive_remaining_is_not_treated_as_expired(self) -> None:
        backend = FakeBackend(
            "codex",
            [
                lr.ResetCandidate(
                    provider="codex",
                    credit_id="cred-half-sec",
                    label="Full reset",
                    status="available",
                    expires_at=NOW + timedelta(milliseconds=400),
                    usable_now=True,
                    used_percent=10.0,
                    scope_key="codex:all",
                )
            ],
        )
        report = lr.evaluate_and_run(
            backend, now=NOW, within=timedelta(minutes=5), min_used=1.0, apply=False
        )
        self.assertEqual(report.decisions[0].action, "would_redeem")
        self.assertEqual(report.decisions[0].remaining_seconds, 1)


class CodexBackendTests(unittest.TestCase):
    def test_parse_codex_candidates_and_real_stdio_rpc(self) -> None:
        exp_ts = int((NOW + timedelta(minutes=15)).timestamp())
        far_ts = int((NOW + timedelta(days=14)).timestamp())
        mock_script = textwrap.dedent(
            f"""\
            #!{sys.executable}
            import json, sys
            log_path = sys.argv[2] if len(sys.argv) > 2 else None
            # Actually read from env for recording calls.
            import os
            rec_path = os.environ["MOCK_CODEX_LOG"]
            for line in sys.stdin:
                msg = json.loads(line)
                with open(rec_path, "a", encoding="utf-8") as fh:
                    fh.write(json.dumps(msg) + "\\n")
                method = msg.get("method")
                req_id = msg.get("id")
                if method == "initialize":
                    # Emit an unsolicited notification before replying to verify skipping.
                    sys.stdout.write(json.dumps({{"jsonrpc": "2.0", "method": "log/info", "params": {{}}}}) + "\\n")
                    sys.stdout.write(json.dumps({{"jsonrpc": "2.0", "id": req_id, "result": {{"serverInfo": {{"name": "mock"}}}}}}) + "\\n")
                    sys.stdout.flush()
                elif method == "account/rateLimits/read":
                    sys.stdout.write(json.dumps({{
                        "jsonrpc": "2.0",
                        "id": req_id,
                        "result": {{
                            "rateLimits": {{
                                "limitId": "codex",
                                "primary": {{"usedPercent": 27, "windowDurationMins": 10080}},
                                "secondary": None,
                            }},
                            "rateLimitResetCredits": {{
                                "availableCount": 2,
                                "credits": [
                                    {{
                                        "id": "cred_soon",
                                        "resetType": "codexRateLimits",
                                        "status": "available",
                                        "grantedAt": 1700000000,
                                        "expiresAt": {exp_ts},
                                        "title": "Full reset",
                                    }},
                                    {{
                                        "id": "cred_far",
                                        "resetType": "codexRateLimits",
                                        "status": "available",
                                        "grantedAt": 1700000000,
                                        "expiresAt": {far_ts},
                                        "title": "Full reset",
                                    }},
                                ],
                            }},
                        }},
                    }}) + "\\n")
                    sys.stdout.flush()
                elif method == "account/rateLimitResetCredit/consume":
                    sys.stdout.write(json.dumps({{
                        "jsonrpc": "2.0",
                        "id": req_id,
                        "result": {{"outcome": "reset"}},
                    }}) + "\\n")
                    sys.stdout.flush()
            """
        )
        with tempfile.TemporaryDirectory() as tmp:
            mock_bin = Path(tmp) / "mock-codex"
            mock_bin.write_text(mock_script, encoding="utf-8")
            mock_bin.chmod(mock_bin.stat().st_mode | stat.S_IXUSR)
            log_file = Path(tmp) / "calls.jsonl"

            import os

            old = os.environ.get("MOCK_CODEX_LOG")
            os.environ["MOCK_CODEX_LOG"] = str(log_file)
            try:
                rpc = lr.CodexAppServerRpc(binary=str(mock_bin), timeout=5.0)
                backend = lr.CodexBackend(rpc)

                # Dry run must not send consume.
                dry = lr.evaluate_and_run(
                    backend, now=NOW, within=timedelta(minutes=30), min_used=1.0, apply=False
                )
                self.assertTrue(dry.ok)
                self.assertEqual([d.action for d in dry.decisions], ["would_redeem", "keep"])
                calls_after_dry = [
                    json.loads(line) for line in log_file.read_text(encoding="utf-8").splitlines()
                ]
                self.assertFalse(
                    any(c.get("method") == "account/rateLimitResetCredit/consume" for c in calls_after_dry)
                )

                # Apply redeems only cred_soon and passes explicit creditId + deterministic UUIDv5.
                applied = lr.evaluate_and_run(
                    backend, now=NOW, within=timedelta(minutes=30), min_used=1.0, apply=True
                )
                self.assertTrue(applied.ok)
                self.assertEqual([d.action for d in applied.decisions], ["redeemed", "keep"])
                all_calls = [
                    json.loads(line) for line in log_file.read_text(encoding="utf-8").splitlines()
                ]
                consume_calls = [
                    c for c in all_calls if c.get("method") == "account/rateLimitResetCredit/consume"
                ]
                self.assertEqual(len(consume_calls), 1)
                self.assertEqual(consume_calls[0]["params"]["creditId"], "cred_soon")
                self.assertEqual(
                    consume_calls[0]["params"]["idempotencyKey"],
                    lr.deterministic_idempotency_key("codex", "cred_soon"),
                )
            finally:
                if old is None:
                    os.environ.pop("MOCK_CODEX_LOG", None)
                else:
                    os.environ["MOCK_CODEX_LOG"] = old


class ClaudeBackendTests(unittest.TestCase):
    def test_claude_parsing_and_redemption_with_mock_http(self) -> None:
        soon_iso = (NOW + timedelta(minutes=12)).isoformat()
        far_iso = (NOW + timedelta(days=60)).isoformat()
        requests: list[tuple[str, str, dict[str, str], dict[str, Any] | None]] = []

        def fake_http(
            method: str,
            url: str,
            headers: dict[str, str],
            body: dict[str, Any] | None,
            timeout: float,
        ) -> tuple[int, dict[str, Any]]:
            _ = timeout
            requests.append((method, url, headers, body))
            if method == "GET":
                return 200, {
                    "cedar_ember": {
                        "eligible": True,
                        "at_limit": False,
                        "cooldown_until": None,
                        "grants": [
                            {
                                "id": "grant-soon",
                                "label": "Fable soon",
                                "resets_left": 1,
                                "ends_at": soon_iso,
                                "clears": ["seven_day_overage_included"],
                                "paused": False,
                                "usable_now": True,
                                "use_requires_limit": False,
                                "percent_used": {"seven_day_overage_included": 18, "seven_day": 18},
                                "blocking": [],
                                "type": "full",
                                "gives_back_weekly": True,
                            },
                            {
                                "id": "grant-requires-limit",
                                "label": "Needs limit",
                                "resets_left": 1,
                                "ends_at": soon_iso,
                                "clears": ["five_hour"],
                                "paused": False,
                                "usable_now": True,
                                "use_requires_limit": True,
                                "percent_used": {"five_hour": 40},
                                "blocking": [],
                                "type": "session",
                                "gives_back_weekly": False,
                            },
                            {
                                "id": "grant-far",
                                "label": "Fable far",
                                "resets_left": 1,
                                "ends_at": far_iso,
                                "clears": ["seven_day_overage_included"],
                                "paused": False,
                                "usable_now": True,
                                "use_requires_limit": False,
                                "percent_used": {"seven_day_overage_included": 18},
                                "blocking": [],
                                "type": "full",
                                "gives_back_weekly": True,
                            },
                        ],
                    }
                }
            return 200, {"result": "reset"}

        with tempfile.TemporaryDirectory() as tmp:
            creds = Path(tmp) / ".credentials.json"
            acct = Path(tmp) / ".claude.json"
            creds.write_text(json.dumps({"claudeAiOauth": {"accessToken": "tok-secret"}}), encoding="utf-8")
            acct.write_text(json.dumps({"oauthAccount": {"organizationUuid": "org-123"}}), encoding="utf-8")

            backend = lr.ClaudeBackend(
                credentials_path=creds,
                account_config_path=acct,
                version="2.1.346",
                http_json=fake_http,
            )

            report = lr.evaluate_and_run(
                backend, now=NOW, within=timedelta(minutes=30), min_used=1.0, apply=True
            )
            self.assertTrue(report.ok)
            by_id = {d.credit_id: (d.action, d.reason) for d in report.decisions}
            self.assertEqual(by_id["grant-soon"][0], "redeemed")
            self.assertEqual(by_id["grant-requires-limit"], ("ineligible", "requires_limit"))
            self.assertEqual(by_id["grant-far"], ("keep", "not_expiring_soon"))

            # Verify exact POST URL, headers, and payload.
            self.assertEqual(len(requests), 2)
            post_method, post_url, post_headers, post_body = requests[1]
            self.assertEqual(post_method, "POST")
            self.assertEqual(
                post_url, "https://api.anthropic.com/api/organizations/org-123/reset_rate_limits"
            )
            self.assertEqual(post_headers["authorization"], "Bearer tok-secret")
            self.assertEqual(post_headers["anthropic-beta"], "oauth-2025-04-20")
            self.assertEqual(post_headers["user-agent"], "claude-cli/2.1.346 (external, cli)")
            self.assertEqual(
                post_body,
                {
                    "program": "cedar_ember",
                    "grant_id": "grant-soon",
                    "request_id": lr.deterministic_idempotency_key("claude", "org-123", "grant-soon", "1"),
                },
            )

    def test_claude_cooldown_blocks_redemption(self) -> None:
        soon_iso = (NOW + timedelta(minutes=10)).isoformat()
        body = {
            "cedar_ember": {
                "eligible": True,
                "cooldown_until": (NOW + timedelta(hours=1)).isoformat(),
                "grants": [
                    {
                        "id": "grant-soon",
                        "resets_left": 1,
                        "ends_at": soon_iso,
                        "clears": ["five_hour"],
                        "paused": False,
                        "usable_now": True,
                        "percent_used": {"five_hour": 50},
                    }
                ],
            }
        }
        cands = lr.parse_claude_candidates(body, NOW)
        self.assertEqual(len(cands), 1)
        self.assertEqual(cands[0].ineligible_reason, "cooldown")


if __name__ == "__main__":
    unittest.main()
