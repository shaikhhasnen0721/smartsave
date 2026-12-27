import os

from flask import Blueprint, current_app, jsonify, redirect, render_template, request, send_from_directory, url_for
from flask_login import current_user, login_required

from smartsave.utils.analytics import get_dashboard_data
from smartsave.utils.dates import format_date_ist, get_date_range_preset

dashboard_bp = Blueprint("dashboard", __name__)


@dashboard_bp.route("/manifest.webmanifest")
def manifest():
    return send_from_directory(
        os.path.join(current_app.root_path, "static"),
        "manifest.webmanifest",
        mimetype="application/manifest+json",
    )


@dashboard_bp.route("/sw.js")
def service_worker():
    return send_from_directory(
        os.path.join(current_app.root_path, "static"),
        "sw.js",
        mimetype="application/javascript",
    )


@dashboard_bp.route("/")
def landing():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard.index"))
    return redirect(url_for("auth.login"))


@dashboard_bp.route("/dashboard")
@login_required
def index():
    preset = request.args.get("range", "this_month")
    custom_start = request.args.get("start_date")
    custom_end = request.args.get("end_date")
    start_date, end_date, range_label = get_date_range_preset(preset, custom_start, custom_end)

    data = get_dashboard_data(current_user, start_date, end_date)
    return render_template(
        "dashboard/index.html",
        data=data,
        active_range=preset,
        range_label=range_label,
        start_date=start_date,
        end_date=end_date,
        start_date_str=format_date_ist(start_date),
        end_date_str=format_date_ist(end_date),
    )


@dashboard_bp.route("/api/dashboard-data")
@login_required
def dashboard_api():
    preset = request.args.get("range", "this_month")
    custom_start = request.args.get("start_date")
    custom_end = request.args.get("end_date")
    start_date, end_date, range_label = get_date_range_preset(preset, custom_start, custom_end)
    data = get_dashboard_data(current_user, start_date, end_date)
    return jsonify({
        "range_label": range_label,
        "charts": data["charts"],
        "health_score": data["cards"]["health_score"],
    })
