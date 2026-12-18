from eval.run_eval import evaluate_case
from stayguard.cases import case_dirs


def test_labeled_cases_match_expected_levels():
    rows = [evaluate_case(path) for path in case_dirs()]
    failed = [row for row in rows if not row["ok"]]
    assert not failed, failed
