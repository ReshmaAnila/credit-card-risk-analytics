"""Load the raw file into DuckDB as two tables: clients and monthly_accounts."""
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "credit_card_clients.csv.gz"
MONTHS = [("apr", 4), ("may", 5), ("jun", 6), ("jul", 7), ("aug", 8), ("sep", 9)]


def build(source=RAW):
    """source can be a file path or a pandas DataFrame."""
    con = duckdb.connect()
    if isinstance(source, Path):
        con.execute("CREATE TABLE raw AS SELECT * FROM read_csv(?)", [str(source)])
    else:
        con.register("source_df", source)
        con.execute("CREATE TABLE raw AS SELECT * FROM source_df")

    con.execute("""
        CREATE TABLE clients AS
        SELECT id AS client_id, limit_bal AS credit_limit, sex, education, marriage, age,
               "default" AS defaulted
        FROM raw
    """)
    # One row per client per month is easier to query than six sets of columns.
    con.execute("CREATE TABLE monthly_accounts AS " + " UNION ALL ".join(
        f"""SELECT id AS client_id, {number} AS month, pay_{name} AS repayment_status,
                   GREATEST(pay_{name}, 0) AS months_late,
                   bill_amt_{name} AS bill, pay_amt_{name} AS paid
            FROM raw"""
        for name, number in MONTHS))
    return con
