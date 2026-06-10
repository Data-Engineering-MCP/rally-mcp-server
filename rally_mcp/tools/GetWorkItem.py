import logging

logger = logging.getLogger(__name__)


class GetWorkItem:
    """Mixin for retrieving a Rally work item by its FormattedID."""

    def get_work_item(self, formatted_id: str) -> dict:
        """
        Fetch a Rally work item (User Story, Defect, Task, etc.) by its
        FormattedID (e.g. US12345, DE6789, TA111).

        Args:
            formatted_id: The Rally FormattedID of the work item.

        Returns:
            A dict containing the work item fields, or an error dict.
        """
        formatted_id = formatted_id.strip().upper()

        # Map FormattedID prefix to Rally artifact type
        type_map = {
            "US": "hierarchicalrequirement",
            "DE": "defect",
            "TA": "task",
            "TC": "testcase",
            "DS": "defectsuite",
        }

        prefix = "".join(filter(str.isalpha, formatted_id))
        artifact_type = type_map.get(prefix)

        if not artifact_type:
            return {
                "error": f"Unrecognised FormattedID prefix '{prefix}'. "
                         f"Supported prefixes: {list(type_map.keys())}"
            }

        params = {
            "query": f'(FormattedID = "{formatted_id}")',
            "fetch": (
                "FormattedID,Name,Description,ScheduleState,State,"
                "Priority,Severity,Owner,Project,Iteration,Release,"
                "PlanEstimate,TaskEstimateTotal,TaskActualTotal,"
                "CreationDate,LastUpdateDate,Tags,Notes,Blocked,"
                "BlockedReason,Parent"
            ),
            "pagesize": 1,
        }

        data = self.rally_request("GET", artifact_type, params=params)

        query_result = data.get("QueryResult", {})
        errors = query_result.get("Errors", [])
        if errors:
            return {"error": errors}

        results = query_result.get("Results", [])
        if not results:
            return {"error": f"No work item found with FormattedID '{formatted_id}'"}

        item = results[0]
        return self._format_work_item(item)

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def _format_work_item(self, item: dict) -> dict:
        """Flatten a Rally work-item object into a clean dict."""

        def ref_name(field):
            """Return the _refObjectName of a reference field, or None."""
            if isinstance(field, dict):
                return field.get("_refObjectName")
            return None

        return {
            "formatted_id": item.get("FormattedID"),
            "name": item.get("Name"),
            "description": item.get("Description") or "",
            "schedule_state": item.get("ScheduleState") or item.get("State"),
            "priority": item.get("Priority"),
            "severity": item.get("Severity"),
            "owner": ref_name(item.get("Owner")),
            "project": ref_name(item.get("Project")),
            "iteration": ref_name(item.get("Iteration")),
            "release": ref_name(item.get("Release")),
            "plan_estimate": item.get("PlanEstimate"),
            "task_estimate_total": item.get("TaskEstimateTotal"),
            "task_actual_total": item.get("TaskActualTotal"),
            "blocked": item.get("Blocked"),
            "blocked_reason": item.get("BlockedReason") or "",
            "parent": ref_name(item.get("Parent")),
            "tags": self._extract_tags(item.get("Tags")),
            "notes": item.get("Notes") or "",
            "created": item.get("CreationDate"),
            "last_updated": item.get("LastUpdateDate"),
        }

    def _extract_tags(self, tags_field) -> list:
        if not tags_field:
            return []
        if isinstance(tags_field, dict):
            items = tags_field.get("_tagsNameArray") or tags_field.get("Results", [])
            return [t.get("Name") for t in items if isinstance(t, dict) and t.get("Name")]
        return []
