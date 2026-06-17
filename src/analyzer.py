import json
import os
from typing import Any

import anthropic

SYSTEM_PROMPT = """You are a senior Site Reliability Engineer analyzing container telemetry from a production environment.
Your job is to identify real incidents, their root causes, and actionable remediation steps.
Be precise, technical, and prioritize correctly. Think like an on-call engineer who needs to act fast."""

ANALYSIS_PROMPT = """Analyze the following container metrics and logs from a production cluster.

CLUSTER DATA:
{data}

Respond with a JSON object matching this exact schema:
{{
  "overall_severity": "CRITICAL | HIGH | MEDIUM | LOW | HEALTHY",
  "incident_title": "short title of the primary incident",
  "executive_summary": "2-3 sentences for a non-technical stakeholder",
  "root_cause": "technical root cause analysis",
  "blast_radius": "what services/users are affected and how",
  "anomalies": [
    {{
      "container": "container name",
      "type": "OOM | CPU_SPIKE | CONNECTION_EXHAUSTION | TIMEOUT_CASCADE | SLOW_QUERY | RESTART_LOOP | OTHER",
      "severity": "CRITICAL | HIGH | MEDIUM | LOW",
      "detail": "specific finding"
    }}
  ],
  "remediation_steps": [
    {{
      "priority": 1,
      "action": "immediate action to take",
      "command": "optional kubectl/docker/psql command to run"
    }}
  ],
  "preventive_measures": ["long-term fix 1", "long-term fix 2"],
  "estimated_impact_duration": "how long the incident has been or will be ongoing"
}}

Return only valid JSON, no markdown fencing."""


def analyze(data: dict[str, Any]) -> dict[str, Any]:
    api_key = os.getenv("ANTHROPIC_API_KEY")
    if not api_key:
        raise ValueError("ANTHROPIC_API_KEY not set. Copy .env.example to .env and add your key.")

    client = anthropic.Anthropic(api_key=api_key)

    compact = json.dumps(data, separators=(",", ":"))

    message = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=4096,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": ANALYSIS_PROMPT.format(data=compact)}],
    )

    raw = message.content[0].text.strip()
    # Strip markdown fencing if present
    if raw.startswith("```"):
        raw = raw.split("\n", 1)[1]
        raw = raw.rsplit("```", 1)[0]
    return json.loads(raw.strip())
