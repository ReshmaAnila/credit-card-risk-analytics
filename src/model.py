"""Predict next-month default with a simple, explainable model."""
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import brier_score_loss, roc_auc_score, roc_curve
from sklearn.model_selection import cross_val_score, train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import KBinsDiscretizer, OneHotEncoder, StandardScaler
from sklearn.compose import make_column_transformer

FEATURES = """
SELECT c.client_id, c.defaulted, c.sex, c.credit_limit,
       MAX(m.months_late) FILTER (WHERE m.month = 9) AS late_now,
       MAX(m.months_late) AS worst_late,
       COUNT(*) FILTER (WHERE m.months_late > 0) AS late_months,
       MAX(GREATEST(m.bill, 0)) FILTER (WHERE m.month = 9) AS balance,
       MAX(GREATEST(m.bill, 0)) FILTER (WHERE m.month = 9) / c.credit_limit AS utilisation,
       SUM(m.paid) / 6.0 AS average_payment
FROM clients c
JOIN monthly_accounts m USING (client_id)
GROUP BY c.client_id, c.defaulted, c.sex, c.credit_limit
ORDER BY c.client_id
"""
# Sex, age and marital status are left out on purpose. Sex is only used to check fairness.
LATE = ["late_now", "worst_late", "late_months"]
AMOUNTS = ["credit_limit", "utilisation", "average_payment"]


def make_model():
    prepare = make_column_transformer(
        (OneHotEncoder(handle_unknown="ignore"), LATE),
        (KBinsDiscretizer(n_bins=8, encode="onehot", quantile_method="averaged_inverted_cdf"),
         AMOUNTS),
    )
    return make_pipeline(prepare, LogisticRegression(C=0.1, max_iter=2000))


def cap(df):
    """Group rare, very late values so each group has enough clients."""
    df = df.copy()
    df["late_now"] = df["late_now"].clip(upper=3)
    df["worst_late"] = df["worst_late"].clip(upper=4)
    return df


def score_test_clients(con):
    """Train on 70% of clients and score the other 30%, which the model has not seen."""
    df = cap(con.execute(FEATURES).df())
    train, test = train_test_split(df, test_size=0.3, random_state=42, stratify=df["defaulted"])
    model = make_model()
    cv = cross_val_score(model, train[LATE + AMOUNTS], train["defaulted"], cv=5, scoring="roc_auc")
    model.fit(train[LATE + AMOUNTS], train["defaulted"])
    test = test.assign(risk=model.predict_proba(test[LATE + AMOUNTS])[:, 1])
    return train, test, cv


def evaluate(con):
    train, test, cv = score_test_clients(con)

    auc = roc_auc_score(test["defaulted"], test["risk"])
    fpr, tpr, _ = roc_curve(test["defaulted"], test["risk"])
    base = train["defaulted"].mean()
    metrics = pd.DataFrame([
        ("AUC (test)", auc), ("Gini (test)", 2 * auc - 1), ("KS (test)", (tpr - fpr).max()),
        ("AUC (5-fold, training)", cv.mean()),
        ("AUC using only 'late in September'", roc_auc_score(test["defaulted"], test["late_now"])),
        ("Brier score (lower is better)", brier_score_loss(test["defaulted"], test["risk"])),
        ("Brier score if everyone gets the average", ((test["defaulted"] - base) ** 2).mean()),
    ], columns=["measure", "value"]).round(3)

    ranked = test.sort_values(["risk", "client_id"], ascending=[False, True]).reset_index(drop=True)
    ranked["risk_group"] = ranked.index * 10 // len(ranked) + 1
    groups = ranked.groupby("risk_group").agg(
        clients=("defaulted", "size"), predicted_pct=("risk", "mean"),
        actual_pct=("defaulted", "mean"), defaults=("defaulted", "sum")).reset_index()
    groups["cumulative_share_of_defaults_pct"] = groups["defaults"].cumsum() / groups["defaults"].sum()
    pct = ["predicted_pct", "actual_pct", "cumulative_share_of_defaults_pct"]
    groups[pct] = (groups[pct] * 100).round(1)

    fairness = test.groupby("sex").agg(clients=("defaulted", "size"), predicted_pct=("risk", "mean"),
                                       actual_pct=("defaulted", "mean")).reset_index()
    fairness[["predicted_pct", "actual_pct"]] = (fairness[["predicted_pct", "actual_pct"]] * 100).round(1)
    return metrics, groups, fairness
