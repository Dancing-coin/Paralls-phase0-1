from app.services.narrative_balance_checker import NarrativeBalanceChecker


def check(history):
    return NarrativeBalanceChecker().check(history, window_size=10)


def test_check_too_many_conflicts_raises_issue():
    issues = check([{"obligation_type": "rising_conflict"}] * 9 + [{"obligation_type": "open_opportunity"}])
    assert any(issue.issue_type == "too_many_conflicts" for issue in issues)


def test_check_lacking_conflicts_raises_issue():
    issues = check([{"obligation_type": "open_opportunity"}] * 9 + [{"obligation_type": "rising_conflict"}])
    assert any(issue.issue_type == "lacking_conflicts" for issue in issues)


def test_check_pacing_too_fast_raises_issue():
    issues = check([{"phase": "setup"}, {"phase": "rising"}, {"phase": "pressure"}, {"phase": "resolution"}, {"phase": "aftermath"}, {"phase": "setup"}, {"phase": "rising"}])
    assert any(issue.issue_type == "pacing_too_fast" for issue in issues)


def test_check_repetitive_obligations_raises_issue():
    issues = check([{"obligation_type": "open_opportunity"}] * 7 + [{"obligation_type": "rising_conflict"}] * 3)
    assert any(issue.issue_type == "repetitive_obligations" for issue in issues)


def test_conflict_ratio_ignores_other_marker_types():
    issues = check([{"obligation_type": "rising_conflict"}, {"obligation_type": "unresolved_reveal"}] * 5)
    assert any(issue.issue_type == "too_many_conflicts" for issue in issues)
