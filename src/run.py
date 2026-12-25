"""Build the database, run every query and the model, and save the results."""
from database import ROOT, build
from model import evaluate


def main():
    out = ROOT / "results"
    out.mkdir(exist_ok=True)
    con = build()
    tables = {p.stem: con.execute(p.read_text(encoding="utf-8")).df()
              for p in sorted((ROOT / "sql").glob("*.sql"))}
    tables["06_model_metrics"], tables["07_risk_groups"], tables["08_fairness"] = evaluate(con)
    for name, df in tables.items():
        df.to_csv(out / f"{name}.csv", index=False)
        print(f"\n{name}\n{df.to_string(index=False)}")


if __name__ == "__main__":
    main()
