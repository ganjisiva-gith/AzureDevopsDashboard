"""
main.py
Flask backend for the Azure DevOps Pulse dashboard.
Deliberately built on Flask (not FastAPI) per project requirements.

Run with:
    python main.py
or:
    flask --app main run --port 8000
"""
import os
import time

from dotenv import load_dotenv
load_dotenv()

from flask import Flask, jsonify, request
from flask_cors import CORS

from azure_devops_client import AzureDevOpsClient, AzureDevOpsConfigError, AzureDevOpsAuthError
from analytics import build_priority_report

app = Flask(__name__)
CORS(app)

DEFAULT_WORK_ITEM_TYPES = ["Product Backlog Item", "Task", "Bug"]

# Simple in-memory cache so the dashboard isn't hammering the ADO API on
# every filter change. TTL-based, bypassable with ?refresh=true.
_cache = {"data": None, "fetched_at": 0}
CACHE_TTL_SECONDS = 60


def _get_work_item_types():
    raw = os.environ.get("AZURE_DEVOPS_WORK_ITEM_TYPES", "")
    if raw.strip():
        return [t.strip() for t in raw.split(",") if t.strip()]
    return DEFAULT_WORK_ITEM_TYPES


@app.route("/api/health")
def health():
    return jsonify({"status": "ok"})


@app.route("/api/config")
def config_status():
    """Reports whether ADO is configured, without leaking the PAT."""
    org = os.environ.get("AZURE_DEVOPS_ORG", "")
    project = os.environ.get("AZURE_DEVOPS_PROJECT", "")
    pat = os.environ.get("AZURE_DEVOPS_PAT", "")
    return jsonify({
        "configured": bool(org and project and pat),
        "organization": org or None,
        "project": project or None,
        "work_item_types": _get_work_item_types(),
    })


@app.route("/api/workitems")
def workitems():
    refresh = request.args.get("refresh", "false").lower() == "true"
    now = time.time()

    if not refresh and _cache["data"] is not None and (now - _cache["fetched_at"]) < CACHE_TTL_SECONDS:
        payload = _cache["data"]
        payload = {**payload, "cached": True}
        return jsonify(payload)

    try:
        client = AzureDevOpsClient()
    except AzureDevOpsConfigError as e:
        return jsonify({"error": "config_missing", "detail": str(e)}), 400

    try:
        raw_items = client.get_work_items(_get_work_item_types())
    except AzureDevOpsAuthError as e:
        return jsonify({"error": "auth_failed", "detail": str(e)}), 401
    except Exception as e:
        return jsonify({"error": "fetch_failed", "detail": f"Failed to reach Azure DevOps: {e}"}), 502

    report = build_priority_report(raw_items, client)
    report["cached"] = False
    report["fetched_at"] = now

    _cache["data"] = report
    _cache["fetched_at"] = now

    return jsonify(report)


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8000))
    app.run(host="0.0.0.0", port=port, debug=True)
