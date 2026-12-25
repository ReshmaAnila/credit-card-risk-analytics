import sys
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
from database import build
from model import AMOUNTS, LATE, evaluate

MONTHS = ["apr", "may", "jun", "jul", "aug", "sep"]


def client(id, status, default=0, limit=1000, bill=500):
    row = dict(id=id, limit_bal=limit, sex="female", education="university", marriage="single",
               age=30, default=default)
    for month, s in zip(MONTHS, status):
        row.update({f"pay_{month}": s, f"bill_amt_{month}": bill, f"pay_amt_{month}": 100})
    return row


def query(rows, name):
    con = build(pd.DataFrame(rows))
    return con.execute((ROOT / "sql" / f"{name}.sql").read_text(encoding="utf-8")).df()


def test_credit_balance_is_not_exposure():
    result = query([client(1, [0] * 6), client(2, [0] * 6, bill=-300)], "01_portfolio").iloc[0]
    assert result["total_balance"] == 500
    assert result["utilisation_pct"] == 25


def test_early_warning_ignores_clients_late_now():
    rows = [client(1, [0] * 6), client(2, [2, 0, 0, 0, 0, 0], default=1),
            client(3, [2, 2, 0, 0, 0, 0]), client(4, [2] * 6, default=1)]
    result = query(rows, "05_early_warning").set_index("april_to_august")["clients"]
    assert result.to_dict() == {"Never late": 1, "Late once": 1, "Late 2+ times": 1}


def test_roll_rates_use_april_to_august():
    # Moves: 0->0, 0->2, 2->0, 0->0. The September change to 3 must not count.
    result = query([client(1, [0, 0, 2, 0, 0, 3])], "04_roll_rates").set_index("from_stage")
    assert result.loc["Not late", "client_months"] == 3
    assert result.loc["Not late", "worse_pct"] == pytest.approx(33.3)
    assert result.loc["2 months late", "not_late_next_month_pct"] == 100


def test_model_does_not_use_personal_characteristics():
    assert not {"sex", "age", "marriage", "education"} & set(LATE + AMOUNTS)


def test_model_beats_the_simple_rule_and_is_calibrated():
    metrics, groups, _ = evaluate(build())
    value = metrics.set_index("measure")["value"]
    assert value["AUC (test)"] > value["AUC using only 'late in September'"] + 0.05
    assert (groups["predicted_pct"] - groups["actual_pct"]).abs().max() < 6
