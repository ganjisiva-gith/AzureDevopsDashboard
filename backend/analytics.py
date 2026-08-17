"""
analytics.py
Transforms raw Azure DevOps work item field data into the shape the
frontend dashboard needs:
  - Normalized item dicts (hours, assignee, state, etc.)
  - Priority bucketing (high / medium / low / unspecified)
  - PBI -> child Task hierarchy with hour rollups
  - A simple, transparent rule-based risk flag per item (NOT a trained
    model — just thresholds a project manager could sanity-check at a
    glance: over-budget hours, stalled "in progress" work, blocked tags).
"""
from typing import List, Dict, Optional

PBI_TYPE_NAMES = {"Product Backlog Item", "User Story", "Requirement", "Bug"}
TASK_TYPE_NAMES = {"Task"}


def priority_bucket(priority: Optional[int]) -> str:
    """ADO Priority field: 1 = highest ... 4 = lowest (process-dependent)."""
    if priority is None:
        return "unspecified"
    if priority <= 1:
        return "high"
    if priority == 2:
        return "medium"
    return "low"


def _round1(n: float) -> float:
    return round(n, 1)


def _assignee_name(raw_assignee) -> str:
    if isinstance(raw_assignee, dict):
        return raw_assignee.get("displayName", "Unassigned")
    return raw_assignee or "Unassigned"


def normalize_work_item(raw: Dict, client) -> Dict:
    fields = raw.get("fields", {})
    wi_id = raw.get("id")

    estimated = float(fields.get("Microsoft.VSTS.Scheduling.OriginalEstimate") or 0)
    completed = float(fields.get("Microsoft.VSTS.Scheduling.CompletedWork") or 0)
    remaining = float(fields.get("Microsoft.VSTS.Scheduling.RemainingWork") or 0)
    effort = float(fields.get("Microsoft.VSTS.Scheduling.Effort") or 0)

    total_tracked = completed + remaining
    percent_complete = _round1((completed / total_tracked) * 100) if total_tracked > 0 else (
        100.0 if fields.get("System.State") in ("Done", "Closed", "Resolved") else 0.0
    )

    tags = [t.strip() for t in (fields.get("System.Tags") or "").split(";") if t.strip()]

    return {
        "id": wi_id,
        "title": fields.get("System.Title", "Untitled"),
        "type": fields.get("System.WorkItemType", "Unknown"),
        "state": fields.get("System.State", "Unknown"),
        "assignee": _assignee_name(fields.get("System.AssignedTo")),
        "iteration_path": fields.get("System.IterationPath", ""),
        "area_path": fields.get("System.AreaPath", ""),
        "tags": tags,
        "parent_id": fields.get("System.Parent"),
        "priority": fields.get("Microsoft.VSTS.Common.Priority"),
        "priority_bucket": priority_bucket(fields.get("Microsoft.VSTS.Common.Priority")),
        "estimated_hours": _round1(estimated),
        "completed_hours": _round1(completed),
        "remaining_hours": _round1(remaining),
        "effort_points": _round1(effort) if effort else None,
        "percent_complete": percent_complete,
        "url": client.work_item_url(wi_id),
        "children": [],
    }


def compute_risk(item: Dict, children: Optional[List[Dict]] = None) -> Dict:
    """Rule-based risk flag. Transparent thresholds, not a trained model."""
    reasons = []
    score = 0

    est, comp, rem = item["estimated_hours"], item["completed_hours"], item["remaining_hours"]
    state = (item["state"] or "").lower()
    tags_lower = [t.lower() for t in item["tags"]]

    if est > 0 and rem > est:
        score += 2
        reasons.append("Remaining hours exceed original estimate")

    if state == "in progress" and comp == 0 and rem > 0:
        score += 1
        reasons.append("Marked in progress with no completed work logged")

    if any("block" in t for t in tags_lower):
        score += 3
        reasons.append("Tagged as blocked")

    if state in ("done", "closed", "resolved") and rem > 0:
        score += 1
        reasons.append("Marked done/closed but still has remaining hours logged")

    if children:
        child_levels = [c.get("risk_level") for c in children]
        if "high" in child_levels:
            score += 2
            reasons.append("Contains a high-risk child task")
        elif "medium" in child_levels:
            score += 1
            reasons.append("Contains a medium-risk child task")

    if score >= 3:
        level = "high"
    elif score >= 1:
        level = "medium"
    else:
        level = "low"

    return {"risk_level": level, "risk_score": score, "risk_reasons": reasons}


def _rollup_children(item: Dict) -> None:
    """Sum child task hours into a PBI's own hour totals (in place)."""
    if not item["children"]:
        return
    child_est = sum(c["estimated_hours"] for c in item["children"])
    child_comp = sum(c["completed_hours"] for c in item["children"])
    child_rem = sum(c["remaining_hours"] for c in item["children"])

    item["estimated_hours"] = _round1(item["estimated_hours"] + child_est)
    item["completed_hours"] = _round1(item["completed_hours"] + child_comp)
    item["remaining_hours"] = _round1(item["remaining_hours"] + child_rem)

    total = item["completed_hours"] + item["remaining_hours"]
    item["percent_complete"] = _round1((item["completed_hours"] / total) * 100) if total > 0 else item["percent_complete"]


def build_priority_report(raw_work_items: List[Dict], client) -> Dict:
    items = [normalize_work_item(w, client) for w in raw_work_items]
    by_id = {i["id"]: i for i in items}

    pbis: List[Dict] = []
    standalone_tasks: List[Dict] = []

    # Attach tasks to their parent PBI when the parent is in our result set;
    # otherwise treat the task as a standalone top-level item.
    for item in items:
        if item["type"] in TASK_TYPE_NAMES:
            parent_id = item["parent_id"]
            parent = by_id.get(parent_id) if parent_id else None
            if parent and parent["type"] in PBI_TYPE_NAMES:
                parent["children"].append(item)
            else:
                standalone_tasks.append(item)
        else:
            pbis.append(item)

    for pbi in pbis:
        pbi["children"].sort(key=lambda c: c["title"])
        _rollup_children(pbi)

    top_level_items = pbis + standalone_tasks

    # Attach risk after rollups so PBI risk reflects rolled-up hours, and
    # bubble child risk up into the parent PBI's own risk assessment.
    for item in top_level_items:
        for child in item["children"]:
            child.update(compute_risk(child))
        item.update(compute_risk(item, children=item["children"]))

    buckets: Dict[str, List[Dict]] = {"high": [], "medium": [], "low": [], "unspecified": []}
    for item in top_level_items:
        buckets[item["priority_bucket"]].append(item)

    for bucket_items in buckets.values():
        bucket_items.sort(key=lambda i: (-i["risk_score"], -i["remaining_hours"]))

    summary = _build_summary(top_level_items, buckets)

    return {"summary": summary, "priorities": buckets}


def _build_summary(top_level_items: List[Dict], buckets: Dict[str, List[Dict]]) -> Dict:
    def totals(items: List[Dict]) -> Dict:
        est = sum(i["estimated_hours"] for i in items)
        comp = sum(i["completed_hours"] for i in items)
        rem = sum(i["remaining_hours"] for i in items)
        total_tracked = comp + rem
        pct = _round1((comp / total_tracked) * 100) if total_tracked > 0 else 0.0
        return {
            "count": len(items),
            "estimated_hours": _round1(est),
            "completed_hours": _round1(comp),
            "remaining_hours": _round1(rem),
            "percent_complete": pct,
            "at_risk_count": sum(1 for i in items if i["risk_level"] in ("high", "medium")),
        }

    overall = totals(top_level_items)
    by_priority = {bucket: totals(items) for bucket, items in buckets.items()}

    return {**overall, "by_priority": by_priority}
