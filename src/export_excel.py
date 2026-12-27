"""Build the Excel workbook. Every figure outside the data sheets is a live formula."""
import pandas as pd
from openpyxl import Workbook
from openpyxl.chart import BarChart, LineChart, Reference
from openpyxl.formatting.rule import CellIsRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.worksheet.table import Table, TableStyleInfo

from database import ROOT, build
from model import score_test_clients

INK, BLUE, GREY = "191919", "1F5FB0", "666666"
FONT = "Arial"
HEAD = PatternFill("solid", fgColor="E8EEF7")
INPUT = PatternFill("solid", fgColor="FFFF00")
LINE = Border(bottom=Side(style="thin", color="D9D9D9"))
MONEY, COUNT, PCT = '#,##0;(#,##0);"-"', '#,##0;(#,##0);"-"', '0.0%;(0.0%);"-"'

CLIENTS = """
SELECT c.client_id, c.credit_limit, m.months_late AS months_late,
       CASE WHEN m.months_late = 0 THEN 'Not late' WHEN m.months_late = 1 THEN '1 month late'
            WHEN m.months_late = 2 THEN '2 months late' ELSE '3+ months late' END AS status,
       GREATEST(m.bill, 0) AS balance, h.late_before, c.defaulted
FROM clients c
JOIN monthly_accounts m ON m.client_id = c.client_id AND m.month = 9
JOIN (SELECT client_id, COUNT(*) FILTER (WHERE month < 9 AND months_late > 0) AS late_before
      FROM monthly_accounts GROUP BY client_id) h ON h.client_id = c.client_id
ORDER BY c.client_id
"""


def put(ws, ref, value, fmt=None, bold=False, color=INK, fill=None, size=10, wrap=False, align=None):
    cell = ws[ref]
    cell.value = value
    cell.font = Font(name=FONT, bold=bold, color=color, size=size)
    if fmt:
        cell.number_format = fmt
    if fill:
        cell.fill = fill
    cell.alignment = Alignment(wrap_text=wrap, vertical="top" if wrap else "center", horizontal=align,
                               indent=1 if color == GREY and ref[0] != "A" else 0)
    return cell


def title(ws, text, note):
    ws.sheet_view.showGridLines = False
    put(ws, "A1", text, bold=True, size=15)
    put(ws, "A2", note, color=GREY)


def header(ws, row, names):
    for i, name in enumerate(names):
        put(ws, f"{chr(65 + i)}{row}", name, bold=True, fill=HEAD, wrap=True, align="left" if i == 0 else "right")
    ws.row_dimensions[row].height = 30


def widths(ws, sizes):
    for i, size in enumerate(sizes):
        ws.column_dimensions[chr(65 + i)].width = size


def style_chart(chart, name, x_title, y_title, fmt):
    chart.title, chart.x_axis.title, chart.y_axis.title = name, x_title, y_title
    for t in (chart.title, chart.x_axis.title, chart.y_axis.title):
        t.overlay = False
    chart.roundedCorners, chart.legend = False, None
    chart.x_axis.delete = chart.y_axis.delete = False
    chart.y_axis.number_format = fmt
    chart.series[0].graphicalProperties.solidFill = "257DE0"
    chart.series[0].graphicalProperties.line.solidFill = "257DE0"
    chart.width, chart.height = 17, 8


def data_sheet(wb, name, df, table, formats):
    ws = wb.create_sheet(name)
    ws.append(list(df.columns))
    for row in df.itertuples(index=False):
        ws.append(list(row))
    for row in ws.iter_rows():
        for cell in row:
            cell.font = Font(name=FONT, size=10, bold=cell.row == 1)
            if cell.row > 1 and cell.column_letter in formats:
                cell.number_format = formats[cell.column_letter]
    tab = Table(displayName=table, ref=ws.dimensions)
    tab.tableStyleInfo = TableStyleInfo(name="TableStyleLight1", showRowStripes=False)
    ws.add_table(tab)
    ws.freeze_panes = "A2"
    widths(ws, [16] * len(df.columns))


def build_workbook(con):
    clients = con.execute(CLIENTS).df()
    _, test, _ = score_test_clients(con)
    scores = test.sort_values(["risk", "client_id"], ascending=[False, True])
    scores = pd.DataFrame({"Rank": range(1, len(scores) + 1), "Client ID": scores["client_id"].values,
                           "Predicted risk": scores["risk"].round(6).values,
                           "Balance": scores["balance"].values, "Defaulted": scores["defaulted"].values})
    clients.columns = ["Client ID", "Credit limit", "Months late", "Status", "Balance",
                       "Late months Apr-Aug", "Defaulted"]
    n, m = len(clients) + 1, len(scores) + 1
    c = {k: f"Clients!${v}$2:${v}${n}" for k, v in
         dict(id="A", limit="B", late="C", status="D", balance="E", before="F", bad="G").items()}
    s = {k: f"Scores!${v}$2:${v}${m}" for k, v in
         dict(rank="A", id="B", risk="C", balance="D", bad="E").items()}

    wb = Workbook()
    ws = wb.active
    ws.title = "Summary"
    title(ws, "Credit card risk: summary", "30,000 clients in Taiwan, September 2005. Amounts are in New Taiwan dollars (NT$).")
    widths(ws, [30, 16, 16, 16, 18, 18])
    kpis = [("Clients", f"=COUNT({c['id']})", COUNT), ("Total credit limit (NT$)", f"=SUM({c['limit']})", MONEY),
            ("Total balance (NT$)", f"=SUM({c['balance']})", MONEY), ("Share of limit in use", "=B6/B5", PCT),
            ("Defaulted the next month", f"=SUM({c['bad']})", COUNT), ("Default rate", "=B8/B4", PCT)]
    for i, (label, formula, fmt) in enumerate(kpis, 4):
        put(ws, f"A{i}", label)
        put(ws, f"B{i}", formula, fmt, bold=True)
    header(ws, 12, ["Status in September", "Clients", "Share of clients", "Defaulted", "Default rate", "Share of defaults"])
    for r, status in enumerate(["Not late", "1 month late", "2 months late", "3+ months late"], 13):
        put(ws, f"A{r}", status)
        put(ws, f"B{r}", f'=COUNTIFS({c["status"]},$A{r})', COUNT)
        put(ws, f"C{r}", f"=B{r}/B$17", PCT)
        put(ws, f"D{r}", f'=SUMIFS({c["bad"]},{c["status"]},$A{r})', COUNT)
        put(ws, f"E{r}", f"=IFERROR(D{r}/B{r},0)", PCT)
        put(ws, f"F{r}", f"=D{r}/D$17", PCT)
    for col, f, fmt in [("A", "Total", None), ("B", "=SUM(B13:B16)", COUNT), ("C", "=SUM(C13:C16)", PCT),
                        ("D", "=SUM(D13:D16)", COUNT), ("E", "=D17/B17", PCT), ("F", "=SUM(F13:F16)", PCT)]:
        put(ws, f"{col}17", f, fmt, bold=True)
    header(ws, 20, ["Not late now, but April to August", "Clients", "Defaulted", "Default rate"])
    for r, (label, rule) in enumerate([("Never late", '"=0"'), ("Late once", '"=1"'), ("Late two or more times", '">=2"')], 21):
        put(ws, f"A{r}", label)
        put(ws, f"B{r}", f'=COUNTIFS({c["late"]},0,{c["before"]},{rule})', COUNT)
        put(ws, f"C{r}", f'=SUMIFS({c["bad"]},{c["late"]},0,{c["before"]},{rule})', COUNT)
        put(ws, f"D{r}", f"=IFERROR(C{r}/B{r},0)", PCT)
    chart = BarChart()
    chart.add_data(Reference(ws, min_col=5, min_row=12, max_row=16), titles_from_data=True)
    chart.set_categories(Reference(ws, min_col=1, min_row=13, max_row=16))
    style_chart(chart, "Default rate by status in September", "Status", "Default rate", "0%")
    chart.gapWidth = 60
    ws.add_chart(chart, "A26")

    ws = wb.create_sheet("Contact planner")
    title(ws, "Who should the bank contact?", "Change the yellow cells. Results come from 9,000 clients the model had not seen.")
    widths(ws, [48, 17, 17, 17, 19, 19, 19])
    inputs = [("Cost of contacting one client (NT$)", 500, MONEY, "Made up for this example"),
              ("Share of defaults that a contact would prevent", 0.05, "0%", "Made up for this example"),
              ("Share of the balance lost in a default", 0.75, "0%", "Made up for this example")]
    for r, (label, value, fmt, note) in enumerate(inputs, 4):
        put(ws, f"A{r}", label, wrap=True)
        put(ws, f"B{r}", value, fmt, color="0000FF", fill=INPUT)
        put(ws, f"C{r}", note, color=GREY)
    put(ws, "A7", "Average balance of clients who defaulted (NT$)", wrap=True)
    put(ws, "B7", f'=AVERAGEIFS({s["balance"]},{s["bad"]},1)', MONEY)
    put(ws, "C7", "From the Scores sheet", color=GREY)
    put(ws, "A9", "Contact a client when their risk is above", bold=True)
    put(ws, "B9", "=IFERROR(MIN(1,B4/(B5*B6*B7)),1)", PCT, bold=True)
    put(ws, "C9", "The point where the expected saving covers the cost", color=GREY)
    rows = [("Clients above that level", f'=COUNTIFS({s["risk"]},">"&B9)', COUNT),
            ("Share of all clients", f"=B10/COUNT({s['id']})", PCT),
            ("Of those, how many defaulted", f'=IFERROR(SUMIFS({s["bad"]},{s["risk"]},">"&B9)/B10,0)', PCT),
            ("Share of all defaults reached", f'=SUMIFS({s["bad"]},{s["risk"]},">"&B9)/SUM({s["bad"]})', PCT)]
    for r, (label, formula, fmt) in enumerate(rows, 10):
        put(ws, f"A{r}", label)
        put(ws, f"B{r}", formula, fmt)
    header(ws, 16, ["Share of clients contacted, riskiest first", "Clients contacted", "Lowest risk contacted",
                    "Defaults reached", "Share of defaults reached", "Defaulted, of those contacted", "Net saving (NT$)"])
    shares = [0.05, 0.10, 0.15, 0.20, 0.25, 0.30, 0.35, 0.40, 0.45, 0.50]
    for r, share in enumerate(shares, 17):
        put(ws, f"A{r}", share, "0%", color="0000FF", align="left")
        put(ws, f"B{r}", f"=ROUND(A{r}*COUNT({s['id']}),0)", COUNT)
        put(ws, f"C{r}", f"=INDEX({s['risk']},B{r})", PCT)
        put(ws, f"D{r}", f'=SUMIFS({s["bad"]},{s["rank"]},"<="&B{r})', COUNT)
        put(ws, f"E{r}", f"=D{r}/SUM({s['bad']})", PCT)
        put(ws, f"F{r}", f"=IFERROR(D{r}/B{r},0)", PCT)
        put(ws, f"G{r}", f"=D{r}*$B$5*$B$6*$B$7-B{r}*$B$4", MONEY)
    last = 16 + len(shares)
    put(ws, f"A{last + 2}", "Best option in this table", bold=True)
    put(ws, f"B{last + 2}", f"=INDEX(A17:A{last},MATCH(MAX(G17:G{last}),G17:G{last},0))", "0%", bold=True)
    put(ws, f"C{last + 2}", "The money figures are only as good as the three yellow assumptions.", color=GREY)
    chart = LineChart()
    chart.add_data(Reference(ws, min_col=7, min_row=16, max_row=last), titles_from_data=True)
    chart.set_categories(Reference(ws, min_col=1, min_row=17, max_row=last))
    style_chart(chart, "Net saving by share of clients contacted", "Share of clients contacted", "NT$", "#,##0")
    chart.x_axis.number_format = "0%"
    chart.x_axis.tickLblPos = "low"
    chart.series[0].smooth = False
    ws.add_chart(chart, f"A{last + 4}")

    ws = wb.create_sheet("Client lookup")
    title(ws, "Look up one client", "Type a client ID from 1 to 30,000 in the yellow cell.")
    widths(ws, [34, 20, 46])
    put(ws, "A4", "Client ID")
    put(ws, "B4", int(scores["Client ID"].iloc[0]), "0", color="0000FF", fill=INPUT)
    check = DataValidation(type="whole", operator="between", formula1="1", formula2=str(len(clients)),
                           showErrorMessage=True, errorTitle="Client ID", error="Type a whole number from 1 to 30000.")
    ws.add_data_validation(check)
    check.add("B4")
    fields = [("Credit limit (NT$)", "limit", MONEY), ("Balance (NT$)", "balance", MONEY), ("Status in September", "status", None),
              ("Months late, April to August", "before", "0")]
    for r, (label, key, fmt) in enumerate(fields, 6):
        put(ws, f"A{r}", label)
        put(ws, f"B{r}", f'=IFERROR(INDEX({c[key]},MATCH($B$4,{c["id"]},0)),"Not found")', fmt, align="right")
    put(ws, "A10", "Share of limit in use")
    put(ws, "B10", '=IFERROR(B7/B6,"Not found")', PCT, align="right")
    put(ws, "A11", "Predicted risk of default")
    put(ws, "B11", f'=IFERROR(INDEX({s["risk"]},MATCH($B$4,{s["id"]},0)),"Not scored")', PCT, bold=True, align="right")
    put(ws, "C11", "Only the 9,000 test clients have a score", color=GREY)
    put(ws, "A12", "Above the contact level?")
    put(ws, "B12", "=IF(ISNUMBER(B11),IF(B11>'Contact planner'!B9,\"Yes, contact\",\"No\"),\"Not scored\")", bold=True, align="right")

    ws = wb.create_sheet("Reconciliation")
    title(ws, "Does Excel agree with SQL?", "The SQL figures are pasted from the results folder. Every row should say OK.")
    widths(ws, [44, 20, 20, 16, 12])
    header(ws, 4, ["Figure", "Excel", "SQL", "Difference", "Check"])
    res = lambda name: pd.read_csv(ROOT / "results" / f"{name}.csv")
    p, late, warn, groups = res("01_portfolio").iloc[0], res("02_default_by_lateness"), res("05_early_warning"), res("07_risk_groups")
    checks = [("Clients", "=Summary!B4", int(p["clients"]), COUNT), ("Total credit limit (NT$)", "=Summary!B5", float(p["total_limit"]), MONEY),
              ("Total balance (NT$)", "=Summary!B6", float(p["total_balance"]), MONEY),
              ("Default rate", "=ROUND(Summary!B9,3)", p["default_rate_pct"] / 100, PCT)]
    checks += [(f"Clients: {row.status_in_september}", f"=Summary!B{r}", int(row.clients), COUNT) for r, row in enumerate(late.itertuples(), 13)]
    checks += [(f"Default rate: {row.status_in_september}", f"=ROUND(Summary!E{r},3)", row.default_rate_pct / 100, PCT) for r, row in enumerate(late.itertuples(), 13)]
    checks += [(f"Default rate, not late now: {row.april_to_august}", f"=ROUND(Summary!D{r},3)", row.default_rate_pct / 100, PCT) for r, row in enumerate(warn.itertuples(), 21)]
    checks += [("Defaults reached by contacting 10%", "='Contact planner'!D18", int(groups["defaults"][:1].sum()), COUNT),
               ("Defaults reached by contacting 20%", "='Contact planner'!D20", int(groups["defaults"][:2].sum()), COUNT)]
    for r, (label, formula, value, fmt) in enumerate(checks, 5):
        put(ws, f"A{r}", label)
        put(ws, f"B{r}", formula, fmt, color="008000")
        put(ws, f"C{r}", value, fmt, color="0000FF")
        put(ws, f"D{r}", f"=B{r}-C{r}", fmt)
        put(ws, f"E{r}", f'=IF(ABS(D{r})<0.0005,"OK","Check")', bold=True, align="right")
    end = 4 + len(checks)
    put(ws, f"A{end + 2}", "Rows that don't match", bold=True)
    put(ws, f"B{end + 2}", f'=COUNTIF(E5:E{end},"Check")', "0", bold=True)
    ws.conditional_formatting.add(f"E5:E{end}", CellIsRule(operator="equal", formula=['"Check"'], fill=PatternFill("solid", bgColor="F8CBAD")))

    data_sheet(wb, "Clients", clients, "tblClients", {"B": "#,##0", "E": "#,##0"})
    data_sheet(wb, "Scores", scores, "tblScores", {"C": "0.0%", "D": "#,##0"})
    for ws in wb.worksheets[:4]:
        ws.page_setup.orientation, ws.page_setup.fitToWidth, ws.page_setup.fitToHeight = "landscape", 1, 1
        ws.sheet_properties.pageSetUpPr.fitToPage = True
    return wb


if __name__ == "__main__":
    path = ROOT / "excel" / "credit_risk_workbook.xlsx"
    path.parent.mkdir(exist_ok=True)
    build_workbook(build()).save(path)
    print(f"Saved {path}")
