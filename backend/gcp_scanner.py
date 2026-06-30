import subprocess
import json
from typing import Any


class GCPError(Exception):
    def __init__(self, message: str, error_code: str):
        super().__init__(message)
        self.error_code = error_code


def _run_gcloud(args: list[str]) -> Any:
    try:
        result = subprocess.run(
            ["gcloud"] + args,
            capture_output=True,
            text=True,
            timeout=60,
        )
    except FileNotFoundError:
        raise GCPError(
            "gcloud CLI not found. Install the Google Cloud SDK: https://cloud.google.com/sdk/docs/install",
            "GCLOUD_NOT_INSTALLED",
        )
    except subprocess.TimeoutExpired:
        raise GCPError("gcloud command timed out after 60 seconds.", "TIMEOUT")

    if result.returncode != 0:
        stderr = result.stderr.strip()
        if "not authenticated" in stderr or "not logged in" in stderr or "no active account" in stderr.lower():
            raise GCPError(
                "Not authenticated with gcloud. Run: gcloud auth login",
                "NOT_AUTHENTICATED",
            )
        if "PERMISSION_DENIED" in stderr or "403" in stderr:
            raise GCPError(
                "Permission denied. Ensure the Cloud Asset API is enabled and you have the required IAM roles.",
                "PERMISSION_DENIED",
            )
        if "PROJECT_NOT_FOUND" in stderr or "not found" in stderr.lower():
            raise GCPError(
                f"Project not found or you do not have access to it.",
                "PROJECT_NOT_FOUND",
            )
        if "cloudasset.googleapis.com" in stderr or "Asset API" in stderr:
            raise GCPError(
                "Cloud Asset API is not enabled for this project. Enable it at: https://console.cloud.google.com/apis/library/cloudasset.googleapis.com",
                "API_NOT_ENABLED",
            )
        raise GCPError(f"gcloud error: {stderr}", "GCLOUD_ERROR")

    if not result.stdout.strip():
        return []

    try:
        return json.loads(result.stdout)
    except json.JSONDecodeError as e:
        raise GCPError(f"Failed to parse gcloud output: {e}", "PARSE_ERROR")


def list_projects() -> list[dict]:
    raw = _run_gcloud(["projects", "list", "--format=json"])
    projects = []
    for p in raw:
        projects.append(
            {
                "project_id": p.get("projectId", ""),
                "name": p.get("name", ""),
                "project_number": p.get("projectNumber", ""),
                "state": p.get("lifecycleState", ""),
            }
        )
    return projects


def scan_project_resources(project_id: str) -> list[dict]:
    raw = _run_gcloud(
        [
            "asset",
            "search-all-resources",
            f"--scope=projects/{project_id}",
            "--format=json",
        ]
    )

    resources = []
    for item in raw:
        asset_type = item.get("assetType", "")
        name = item.get("name", "")
        display_name = item.get("displayName", "") or name.split("/")[-1]
        location = item.get("location", "global")
        labels = item.get("labels", {})

        additional_attrs = item.get("additionalAttributes", {})
        machine_type = (
            additional_attrs.get("machineType", "")
            or additional_attrs.get("skuId", "")
            or additional_attrs.get("tier", "")
            or ""
        )

        resources.append(
            {
                "asset_type": asset_type,
                "resource_type": _friendly_type(asset_type),
                "name": display_name,
                "full_name": name,
                "location": location,
                "machine_type": machine_type,
                "labels": labels,
            }
        )

    return resources


def _friendly_type(asset_type: str) -> str:
    mapping = {
        "compute.googleapis.com/Instance": "Compute Engine VM",
        "compute.googleapis.com/Disk": "Persistent Disk",
        "compute.googleapis.com/Snapshot": "Disk Snapshot",
        "compute.googleapis.com/Address": "Static IP Address",
        "compute.googleapis.com/ForwardingRule": "Load Balancer Forwarding Rule",
        "storage.googleapis.com/Bucket": "Cloud Storage Bucket",
        "sqladmin.googleapis.com/Instance": "Cloud SQL Instance",
        "container.googleapis.com/Cluster": "GKE Cluster",
        "cloudfunctions.googleapis.com/CloudFunction": "Cloud Function",
        "run.googleapis.com/Service": "Cloud Run Service",
        "bigquery.googleapis.com/Dataset": "BigQuery Dataset",
        "bigquery.googleapis.com/Table": "BigQuery Table",
        "pubsub.googleapis.com/Topic": "Pub/Sub Topic",
        "pubsub.googleapis.com/Subscription": "Pub/Sub Subscription",
        "redis.googleapis.com/Instance": "Memorystore Redis",
        "spanner.googleapis.com/Instance": "Cloud Spanner Instance",
        "dataflow.googleapis.com/Job": "Dataflow Job",
    }
    return mapping.get(asset_type, asset_type.split("/")[-1] if "/" in asset_type else asset_type)
