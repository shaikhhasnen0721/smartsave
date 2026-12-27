import csv
import io

import pandas as pd
from flask import Blueprint, Response, render_template, request, send_file
from flask_login import current_user, login_required

from smartsave.utils.analytics import build_financial_dataframes
from smartsave.utils.dates import format_date_ist, get_date_range_preset, today_ist

reports_bp = Blueprint("reports", __name__, url_prefix="/reports")


@reports_bp.route("/")
@login_required
def index():
    preset = request.args.get("range", "this_month")
    custom_start = request.args.get("start_date")
    custom_end = request.args.get("end_date")
    start_date, end_date, range_label = get_date_range_preset(preset, custom_start, custom_end)

    report_data = build_financial_dataframes(current_user.id, start_date, end_date)
    return render_template(
        "reports/index.html",
        habits=report_data["habits"],
        income_rows=report_data["income_df"].to_dict(orient="records"),
        expense_rows=report_data["expense_df"].to_dict(orient="records"),
        saving_rows=report_data["saving_df"].to_dict(orient="records"),
        active_range=preset,
        range_label=range_label,
        start_date_str=format_date_ist(start_date),
        end_date_str=format_date_ist(end_date),
    )


@reports_bp.route("/export/csv")
@login_required
def export_csv():
    preset = request.args.get("range", "this_month")
    custom_start = request.args.get("start_date")
    custom_end = request.args.get("end_date")
    start_date, end_date, _ = get_date_range_preset(preset, custom_start, custom_end)

    report_data = build_financial_dataframes(current_user.id, start_date, end_date)

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["SmartSave Financial Report (INR)"])
    writer.writerow(["Date Range", f"{format_date_ist(start_date)} to {format_date_ist(end_date)}"])
    writer.writerow([])

    writer.writerow(["--- EXPENSES ---"])
    exp_df = report_data["expense_df"]
    if not exp_df.empty:
        writer.writerow(list(exp_df.columns))
        for _, row in exp_df.iterrows():
            writer.writerow(list(row.values))
    else:
        writer.writerow(["No expenses recorded for this range."])

    writer.writerow([])
    writer.writerow(["--- INCOME ---"])
    inc_df = report_data["income_df"]
    if not inc_df.empty:
        writer.writerow(list(inc_df.columns))
        for _, row in inc_df.iterrows():
            writer.writerow(list(row.values))
    else:
        writer.writerow(["No income recorded for this range."])

    writer.writerow([])
    writer.writerow(["--- DAILY SAVINGS ---"])
    sav_df = report_data["saving_df"]
    if not sav_df.empty:
        writer.writerow(list(sav_df.columns))
        for _, row in sav_df.iterrows():
            writer.writerow(list(row.values))
    else:
        writer.writerow(["No savings recorded for this range."])

    filename = f"smartsave_report_{today_ist().strftime('%d-%m-%Y')}.csv"
    return Response(
        output.getvalue().encode("utf-8-sig"),
        mimetype="text/csv",
        headers={"Content-Disposition": f"attachment; filename={filename}"},
    )


@reports_bp.route("/export/excel")
@login_required
def export_excel():
    preset = request.args.get("range", "this_month")
    custom_start = request.args.get("start_date")
    custom_end = request.args.get("end_date")
    start_date, end_date, _ = get_date_range_preset(preset, custom_start, custom_end)

    report_data = build_financial_dataframes(current_user.id, start_date, end_date)
    habits = report_data["habits"]

    summary_df = pd.DataFrame([
        {"Metric": "Total Income (INR)", "Value": habits["total_income"]},
        {"Metric": "Total Expenses (INR)", "Value": habits["total_expense"]},
        {"Metric": "Total Savings (INR)", "Value": habits["total_savings"]},
        {"Metric": "Expense Count", "Value": habits["expense_count"]},
        {"Metric": "Average Expense (INR)", "Value": round(habits["avg_expense"], 2)},
        {"Metric": "Top Expense Category", "Value": habits["top_category"] or "N/A"},
    ])

    output = io.BytesIO()
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        summary_df.to_excel(writer, sheet_name="Summary", index=False)
        exp_df = report_data["expense_df"]
        inc_df = report_data["income_df"]
        sav_df = report_data["saving_df"]

        (exp_df if not exp_df.empty else pd.DataFrame(columns=["Date", "Title", "Category", "Payment Method", "Amount (INR)", "Description"])).to_excel(
            writer, sheet_name="Expenses", index=False
        )
        (inc_df if not inc_df.empty else pd.DataFrame(columns=["Date", "Category", "Description", "Payment Method", "Amount (INR)", "Notes"])).to_excel(
            writer, sheet_name="Income", index=False
        )
        (sav_df if not sav_df.empty else pd.DataFrame(columns=["Date", "Method", "Amount (INR)", "Notes"])).to_excel(
            writer, sheet_name="Daily Savings", index=False
        )

    output.seek(0)
    filename = f"smartsave_report_{today_ist().strftime('%d-%m-%Y')}.xlsx"
    return send_file(
        output,
        as_attachment=True,
        download_name=filename,
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )
