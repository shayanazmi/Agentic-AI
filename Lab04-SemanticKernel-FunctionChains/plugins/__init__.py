"""Shared plugin package and lightweight JSON envelope helper."""

import json


def parse_json_payload(payload_json: str, required_keys: list[str] | None = None) -> dict:
    """Safely parse an upstream JSON string and verify expected keys exist."""
    if not isinstance(payload_json, str) or not payload_json.strip():
        raise ValueError("Input payload must be a non-empty JSON string.")

    try:
        data = json.loads(payload_json)
    except json.JSONDecodeError as exc:
        raise ValueError(f"Malformed JSON payload: {exc.msg}") from exc

    if not isinstance(data, dict):
        raise ValueError("Expected JSON object (dictionary) in payload.")

    # Verify required upstream keys so schema mismatches fail loudly with clear messages
    for key in required_keys or []:
        if key not in data:
            raise ValueError(f"Missing required field '{key}' in upstream payload.")

    return data


from plugins.data_plugin import DataPlugin
from plugins.analysis_plugin import AnalysisPlugin
from plugins.report_plugin import ReportPlugin

__all__ = ["DataPlugin", "AnalysisPlugin", "ReportPlugin", "parse_json_payload"]
