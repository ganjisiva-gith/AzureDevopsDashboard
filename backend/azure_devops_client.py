"""
azure_devops_client.py
Thin wrapper around the Azure DevOps REST API (v7.1) for:
  - Running WIQL queries to find work item IDs
  - Fetching full work item details in batches
Auth: Personal Access Token (PAT) via HTTP Basic auth (empty username).
Docs: https://learn.microsoft.com/en-us/rest/api/azure/devops/wit/
"""
import os
from typing import List, Dict, Optional

import requests

API_VERSION = "7.1"
BATCH_SIZE = 200  # ADO's workitemsbatch endpoint max per request

FIELDS = [
    "System.Id",
    "System.Title",
    "System.WorkItemType",
    "System.State",
    "System.AssignedTo",
    "System.IterationPath",
    "System.AreaPath",
    "System.Tags",
    "System.Parent",
    "System.CreatedDate",
    "System.ChangedDate",
    "Microsoft.VSTS.Common.Priority",
    "Microsoft.VSTS.Scheduling.OriginalEstimate",
    "Microsoft.VSTS.Scheduling.CompletedWork",
    "Microsoft.VSTS.Scheduling.RemainingWork",
    "Microsoft.VSTS.Scheduling.Effort",
]


class AzureDevOpsConfigError(Exception):
    """Raised when required ADO configuration is missing."""


class AzureDevOpsAuthError(Exception):
    """Raised when ADO rejects the PAT (401/403)."""


class AzureDevOpsClient:
    def __init__(
        self,
        organization: Optional[str] = None,
        project: Optional[str] = None,
        pat: Optional[str] = None,
    ):
        self.organization = organization or os.environ.get("AZURE_DEVOPS_ORG", "")
        self.project = project or os.environ.get("AZURE_DEVOPS_PROJECT", "")
        self.pat = pat or os.environ.get("AZURE_DEVOPS_PAT", "")

        if not (self.organization and self.project and self.pat):
            raise AzureDevOpsConfigError(
                "Missing Azure DevOps configuration. Set AZURE_DEVOPS_ORG, "
                "AZURE_DEVOPS_PROJECT, and AZURE_DEVOPS_PAT (see backend/.env.example)."
            )

        self.base_url = f"https://dev.azure.com/{self.organization}/{self.project}/_apis"
        self.session = requests.Session()
        self.session.auth = ("", self.pat)
        self.session.headers.update({"Content-Type": "application/json"})

    def is_configured(self) -> bool:
        return bool(self.organization and self.project and self.pat)

    def _handle_response(self, resp: requests.Response) -> dict:
        if resp.status_code in (401, 403):
            raise AzureDevOpsAuthError(
                "Azure DevOps rejected the request (401/403). Check that your "
                "PAT is valid, unexpired, and has 'Work Items (Read)' scope."
            )
        resp.raise_for_status()
        return resp.json()

    def run_wiql(self, query: str) -> List[int]:
        """Run a WIQL query and return the list of matching work item IDs."""
        url = f"{self.base_url}/wit/wiql"
        resp = self.session.post(url, params={"api-version": API_VERSION}, json={"query": query}, timeout=30)
        data = self._handle_response(resp)
        return [wi["id"] for wi in data.get("workItems", [])]

    def get_work_items_batch(self, ids: List[int], fields: Optional[List[str]] = None) -> List[Dict]:
        """Fetch full field data for a list of work item IDs, batching as needed."""
        if not ids:
            return []
        fields = fields or FIELDS
        url = f"{self.base_url}/wit/workitemsbatch"
        results = []
        for i in range(0, len(ids), BATCH_SIZE):
            chunk = ids[i : i + BATCH_SIZE]
            resp = self.session.post(
                url,
                params={"api-version": API_VERSION},
                json={"ids": chunk, "fields": fields},
                timeout=30,
            )
            data = self._handle_response(resp)
            results.extend(data.get("value", []))
        return results

    def get_work_items(self, work_item_types: List[str]) -> List[Dict]:
        """Fetch all non-removed work items of the given types for this project."""
        types_clause = ", ".join(f"'{t}'" for t in work_item_types)
        query = (
            "SELECT [System.Id] FROM WorkItems "
            f"WHERE [System.TeamProject] = '{self.project}' "
            f"AND [System.WorkItemType] IN ({types_clause}) "
            "AND [System.State] <> 'Removed' "
            "ORDER BY [Microsoft.VSTS.Common.Priority] ASC"
        )
        ids = self.run_wiql(query)
        return self.get_work_items_batch(ids)

    def work_item_url(self, work_item_id: int) -> str:
        return f"https://dev.azure.com/{self.organization}/{self.project}/_workitems/edit/{work_item_id}"
