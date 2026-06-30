import json
import os
from typing import Any

from dotenv import load_dotenv
from openai import OpenAI, OpenAIError

load_dotenv()

OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"
MODEL = "nvidia/nemotron-3-ultra-550b-a55b:free"

SYSTEM_PROMPT = """You are a GCP cloud cost optimization expert. Analyze GCP resources and identify:
- Over-provisioning (VMs, Cloud SQL, GKE nodes sized larger than needed)
- Unused or idle resources (orphaned disks, unattached static IPs, idle load balancers)
- Misconfigurations (wrong machine types, missing auto-scaling, excessive log retention)
- Wrong pricing tiers or machine types
- Cost optimization opportunities (committed use, lifecycle policies, right-sizing)

Respond ONLY with valid JSON matching this schema:
{
  "summary": "Brief overall assessment of the project's cost health",
  "estimated_total_savings": "Estimated monthly savings if all recommendations are applied (e.g. '$150-200/month' or 'Unknown')",
  "issues": [
    {
      "title": "Short issue title",
      "description": "What the issue is and why it costs money",
      "severity": "high|medium|low",
      "resource": "Resource name or identifier",
      "resource_type": "Resource type",
      "estimated_monthly_savings": "e.g. '$45/month'",
      "fix_command": "gcloud CLI command to fix or investigate (must be runnable)"
    }
  ]
}

Rules:
- Only flag issues you can infer from the provided resource data.
- severity: high = significant ongoing waste; medium = notable but not urgent; low = minor optimization.
- fix_command must be valid gcloud commands with project/zone/region where possible.
- If no issues found, return an empty issues array with a positive summary.
- Do not wrap JSON in markdown code fences.
"""


class AIAnalyzerError(Exception):
    def __init__(self, message: str, error_code: str):
        super().__init__(message)
        self.error_code = error_code


def analyze_resources(project_id: str, resources: list[dict]) -> dict[str, Any]:
    api_key = os.getenv("OPENROUTER_API_KEY")
    if not api_key:
        raise AIAnalyzerError(
            "OPENROUTER_API_KEY is not set. Copy backend/.env.example to .env and add your key.",
            "OPENAI_API_KEY_MISSING",
        )

    client = OpenAI(api_key=api_key, base_url=OPENROUTER_BASE_URL)

    # Cap payload to stay within the model's context window.
    # Drop full_name (redundant with name) and labels (rarely useful for cost analysis).
    MAX_RESOURCES = 150
    slim = [
        {k: v for k, v in r.items() if k not in ("full_name", "labels")}
        for r in resources[:MAX_RESOURCES]
    ]
    truncated_note = (
        f" (showing first {MAX_RESOURCES} of {len(resources)})" if len(resources) > MAX_RESOURCES else ""
    )
    user_message = (
        f'Analyze the following GCP resources for project "{project_id}"{truncated_note}.\n\n'
        f"Resource count: {len(resources)}\n\n"
        f"Resources (JSON):\n{json.dumps(slim, separators=(',', ':'))}"
    )

    try:
        response = client.chat.completions.create(
            model=MODEL,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_message},
            ],
            response_format={"type": "json_object"},
            temperature=0.2,
        )
    except OpenAIError as e:
        raise AIAnalyzerError(f"OpenAI API error: {e}", "OPENAI_API_ERROR")

    content = response.choices[0].message.content
    if not content:
        raise AIAnalyzerError("OpenAI returned an empty response.", "OPENAI_EMPTY_RESPONSE")

    try:
        analysis = json.loads(content)
    except json.JSONDecodeError as e:
        raise AIAnalyzerError(f"Failed to parse OpenAI response: {e}", "OPENAI_PARSE_ERROR")

    return {
        "summary": analysis.get("summary", ""),
        "estimated_total_savings": analysis.get("estimated_total_savings", "Unknown"),
        "issues": _normalize_issues(analysis.get("issues", [])),
    }


def _normalize_issues(issues: list) -> list[dict]:
    normalized = []
    for issue in issues:
        if not isinstance(issue, dict):
            continue
        severity = str(issue.get("severity", "medium")).lower()
        if severity not in ("high", "medium", "low"):
            severity = "medium"
        normalized.append(
            {
                "title": issue.get("title", "Untitled issue"),
                "description": issue.get("description", ""),
                "severity": severity,
                "resource": issue.get("resource", ""),
                "resource_type": issue.get("resource_type", ""),
                "estimated_monthly_savings": issue.get("estimated_monthly_savings", ""),
                "fix_command": issue.get("fix_command", ""),
            }
        )
    return normalized
