import logging

from app.services.narrative_balance_checker import NarrativeBalanceChecker
from app.services.siming_runtime import SimingRuntime


def test_check_narrative_balance_detects_too_many_conflicts():
    runtime = SimingRuntime()
    runtime._storyline_history = [{"obligation_type": "rising_conflict"}] * 9 + [
        {"obligation_type": "open_opportunity"}
    ]
    issues = runtime.check_narrative_balance()
    assert any(issue.issue_type == "too_many_conflicts" for issue in issues)


def test_check_narrative_balance_detects_lacking_conflicts():
    runtime = SimingRuntime()
    runtime._storyline_history = [{"obligation_type": "open_opportunity"}] * 9 + [
        {"obligation_type": "rising_conflict"}
    ]
    issues = runtime.check_narrative_balance()
    assert any(issue.issue_type == "lacking_conflicts" for issue in issues)


def test_check_narrative_balance_logs_issues(caplog):
    runtime = SimingRuntime(balance_checker=NarrativeBalanceChecker())
    runtime._storyline_history = [{"obligation_type": "open_opportunity"}] * 9 + [
        {"obligation_type": "rising_conflict"}
    ]
    with caplog.at_level(logging.WARNING):
        runtime.check_narrative_balance()
    assert "siming.narrative_imbalance" in caplog.text


def test_committed_storyline_projection_uses_configured_checker():
    class Checker:
        def __init__(self):
            self.calls = []

        def check(self, history, window_size=10):
            self.calls.append((history, window_size))
            return []

    checker = Checker()
    runtime = SimingRuntime(balance_checker=checker)
    runtime._check_narrative_balance([{"obligation_type": "open_opportunity"}], window_size=3)
    assert checker.calls == [([{"obligation_type": "open_opportunity"}], 3)]
