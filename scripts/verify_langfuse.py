"""Emit a public synthetic trace and verify delivery through Langfuse's v2 API."""

import argparse
import json
import time
from datetime import UTC, datetime
from pathlib import Path

import httpx

from backend.app.core import telemetry
from backend.app.core.config import get_settings


class VerificationError(RuntimeError):
    """Expected verification failures contain only safe diagnostic text."""


def observation_names(
    trace_id: str, timeout: int = 90, expected: set[str] | None = None
) -> set[str]:
    settings = get_settings()
    deadline = time.monotonic() + timeout
    remaining = set(expected or ())
    names: set[str] = set()
    with httpx.Client(
        base_url=settings.langfuse_base_url.rstrip("/"),
        headers={
            "Authorization": "Bearer " + settings.langfuse_secret_key.get_secret_value(),
            "langfuse-project-id": settings.langfuse_project_id,
        },
        timeout=10,
    ) as client:
        while time.monotonic() < deadline:
            # A long document trace may contain hundreds of database/page spans.
            # Filter each required operation at the server so it cannot be hidden
            # beyond the first page of observations.
            for name in list(remaining) if expected else [None]:
                params = {"traceId": trace_id, "fields": "core,basic", "limit": 100}
                if name:
                    params["name"] = name
                response = client.get("/api/public/v2/observations", params=params)
                if response.status_code != 200:
                    raise VerificationError(
                        f"Langfuse observation API returned HTTP {response.status_code}"
                    )
                names.update(
                    row["name"]
                    for row in response.json().get("data", [])
                    if row.get("traceId") == trace_id
                )
            remaining.difference_update(names)
            if names and not remaining:
                return names
            time.sleep(3)
    return names


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=Path("evaluation/release/langfuse.json"))
    args = parser.parse_args()
    settings = get_settings().model_copy(update={"telemetry_sample_ratio": 1.0})
    result = {
        "executed_at": datetime.now(UTC).isoformat(),
        "scope": "synthetic metadata-only trace; no Gemini call or private data",
        "status": "failed",
    }
    try:
        if not settings.telemetry_enabled or not settings.langfuse_enabled:
            raise VerificationError("Enable Langfuse before running verification")
        telemetry.configure(settings)
        with telemetry.operation("smartrag.verification") as span:
            context = span.get_span_context()
            if not context.is_valid:
                raise VerificationError("Trace provider is unavailable")
            trace_id = f"{context.trace_id:032x}"
        telemetry.shutdown()
        if "smartrag.verification" not in observation_names(trace_id):
            raise VerificationError("Verification trace did not arrive before the deadline")
        result["status"] = "passed"
    except VerificationError as exc:
        result["failure"] = str(exc)
    except Exception as exc:
        result["failure"] = type(exc).__name__
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result))
    if result["status"] != "passed":
        raise SystemExit(1)


if __name__ == "__main__":
    main()
