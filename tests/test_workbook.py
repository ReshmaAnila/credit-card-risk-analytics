import sys
from pathlib import Path

import pytest
from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
from database import build
from model import score_test_clients


@pytest.fixture(scope="module")
def saved():
    return load_workbook(ROOT / "excel" / "credit_risk_workbook.xlsx", data_only=True)


def test_every_figure_matches_sql(saved):
    checks = [row[4] for row in saved["Reconciliation"].iter_rows(min_row=5, max_row=21, values_only=True)]
    assert checks == ["OK"] * 17


def test_contact_level_matches_python(saved):
    planner = saved["Contact planner"]
    _, test, _ = score_test_clients(build())
    average = test.loc[test["defaulted"] == 1, "balance"].mean()
    level = planner["B4"].value / (planner["B5"].value * planner["B6"].value * average)
    assert planner["B9"].value == pytest.approx(level)
    assert planner["B10"].value == pytest.approx((test["risk"] > level).sum(), abs=2)
