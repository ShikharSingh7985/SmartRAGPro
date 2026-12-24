import json
import logging
from uuid import UUID, uuid4

import pytest
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import SimpleSpanProcessor
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter
from sqlalchemy import select

from backend.app.core import telemetry
from backend.app.models.entities import IngestionJob
from tests.conftest import authenticate, ingest


def test_private_text_never_enters_traces_and_jobs_continue_trace(stack, monkeypatch, pdf):
    client, factory, resources = stack
    exporter = InMemorySpanExporter()
    provider = TracerProvider()
    provider.add_span_processor(SimpleSpanProcessor(exporter))
    monkeypatch.setattr(telemetry, "_provider", provider)
    private = "PRIVATE_PROMPT_MUST_NOT_LEAK"
    with telemetry.operation("test.root", details={"prompt": private, "authorization": private}):
        root = telemetry.trace.get_current_span().get_span_context().trace_id
        headers = authenticate(client)
        response = client.post(
            "/api/v1/documents",
            headers=headers,
            files={"file": ("report.pdf", pdf, "application/pdf")},
        )
        identifier = response.json()["id"]
        with factory() as db:
            job = db.scalar(
                select(IngestionJob).where(IngestionJob.document_id == UUID(identifier))
            )
            assert job.trace_parent
        with pytest.raises(ValueError), telemetry.operation("test.error"):
            raise ValueError(private)
    from backend.app.workers.ingestion import process_one

    with factory() as db:
        assert process_one(db, resources, job.id)
    spans = exporter.get_finished_spans()
    serialized = json.dumps([dict(span.attributes) for span in spans])
    assert private not in serialized
    assert "report.pdf" not in serialized and "Alpha revenue" not in serialized
    assert any(s.name == "ingestion.job" and s.context.trace_id == root for s in spans)
    assert any(s.name == "ingestion.chunk" for s in spans)
    provider.shutdown()


def test_safe_logs_drop_messages_arguments_and_exception_text():
    record = logging.LogRecord(
        "provider", logging.ERROR, "private-path", 1, "key=%s", ("PRIVATE_SECRET",), None
    )
    encoded = telemetry.SafeJSON().format(record)
    assert "PRIVATE_SECRET" not in encoded and "private-path" not in encoded
    assert set(json.loads(encoded)) >= {
        "timestamp",
        "severity",
        "operation",
        "request_id",
        "trace_id",
    }


def test_correlation_and_trace_use_route_templates(stack, monkeypatch):
    client, _, _ = stack
    exporter = InMemorySpanExporter()
    provider = TracerProvider()
    provider.add_span_processor(SimpleSpanProcessor(exporter))
    monkeypatch.setattr(telemetry, "_provider", provider)
    response = client.get("/api/v1/documents/00000000-0000-0000-0000-000000000000")
    UUID(response.headers["x-request-id"])
    spans = exporter.get_finished_spans()
    assert any(span.name == "http.request" for span in spans)
    assert response.headers["x-trace-id"] == f"{spans[-1].context.trace_id:032x}"
    assert "00000000-0000-0000-0000-000000000000" not in str([s.attributes for s in spans])
    assert client.get("/metrics").status_code == 404
    provider.shutdown()


def test_export_failure_does_not_break_core_request(stack, monkeypatch):
    class BrokenExporter(InMemorySpanExporter):
        def export(self, spans):
            raise RuntimeError("PRIVATE_EXPORT_ERROR")

    provider = TracerProvider()
    provider.add_span_processor(SimpleSpanProcessor(BrokenExporter()))
    monkeypatch.setattr(telemetry, "_provider", provider)
    assert stack[0].get("/health/live").status_code == 200
    provider.shutdown()


def test_external_export_requires_explicit_consent_and_empty_prices_are_unavailable(stack):
    from pydantic import ValidationError

    from backend.app.core.config import get_settings

    settings_type = type(get_settings())
    settings = settings_type(llm_input_price_per_million="", llm_output_price_per_million="")
    assert settings.llm_input_price_per_million is None
    with pytest.raises(ValidationError):
        settings_type(langfuse_enabled=True, langfuse_export_consent=False)


def test_langfuse_v4_export_configuration(stack, monkeypatch):
    from unittest.mock import Mock

    from backend.app.core.config import get_settings

    settings = type(get_settings())(
        telemetry_enabled=True,
        langfuse_enabled=True,
        langfuse_export_consent=True,
        langfuse_project_id="test-project",
        langfuse_public_key="test-public",
        langfuse_secret_key="test-secret",
        langfuse_base_url="https://us.cloud.langfuse.com/",
    )
    constructor = Mock(return_value=InMemorySpanExporter())
    monkeypatch.setattr(telemetry, "OTLPSpanExporter", constructor)
    monkeypatch.setattr(telemetry, "_configured", False)
    monkeypatch.setattr(telemetry, "_provider", None)
    telemetry.configure(settings)
    constructor.assert_called_once_with(
        endpoint="https://us.cloud.langfuse.com/api/public/otel/v1/traces",
        timeout=2,
        headers={
            "Authorization": "Bearer test-secret",
            "langfuse-project-id": "test-project",
            "x-langfuse-ingestion-version": "4",
        },
    )
    telemetry.shutdown()


@pytest.mark.parametrize("enabled", [False, True])
def test_chat_content_capture_is_opt_in_scoped_and_redacted(stack, monkeypatch, pdf, enabled):
    from pydantic import SecretStr

    client, _, resources = stack
    headers = authenticate(client)
    foreign = authenticate(client, "foreign@example.com")
    document_id = ingest(stack, pdf, headers)
    conversation_id = client.post(
        "/api/v1/conversations", headers=headers, json={"document_ids": [document_id]}
    ).json()["id"]
    resources.settings = resources.settings.model_copy(
        update={
            "telemetry_enabled": True,
            "langfuse_enabled": True,
            "langfuse_export_consent": True,
            "langfuse_capture_content": enabled,
            "langfuse_secret_key": SecretStr("private-test-langfuse-secret"),
        }
    )
    exporter = InMemorySpanExporter()
    provider = TracerProvider()
    provider.add_span_processor(SimpleSpanProcessor(exporter))
    monkeypatch.setattr(telemetry, "_provider", provider)
    question = "What is Alpha revenue? private-test-langfuse-secret"
    path = f"/api/v1/conversations/{conversation_id}/messages"
    denied = client.post(
        path, headers=foreign, json={"content": question, "request_id": str(uuid4())}
    )
    assert denied.status_code == 404
    assert not any(
        "langfuse.observation.input" in s.attributes for s in exporter.get_finished_spans()
    )
    exporter.clear()
    response = client.post(
        path, headers=headers, json={"content": question, "request_id": str(uuid4())}
    )
    assert response.status_code == 201
    spans = exporter.get_finished_spans()
    serialized = json.dumps([dict(s.attributes) for s in spans])
    assert "private-test-langfuse-secret" not in serialized
    assert headers["Authorization"] not in serialized
    chat = next(s for s in spans if s.name == "chat.end_to_end")
    if enabled:
        assert (
            json.loads(chat.attributes["langfuse.observation.input"])
            == "What is Alpha revenue? [REDACTED]"
        )
        assert (
            json.loads(chat.attributes["langfuse.observation.output"]) == response.json()["content"]
        )
        assert chat.attributes["langfuse.session.id"] == conversation_id
        selected = next(s for s in spans if s.name == "graph.select")
        assert "Alpha revenue" in json.loads(selected.attributes["langfuse.observation.output"])
        assert selected.attributes["langfuse.session.id"] == conversation_id
        assert any(
            s.name == "graph.rewrite" and "langfuse.observation.output" in s.attributes
            for s in spans
        )
    else:
        assert "Alpha revenue" not in serialized
        assert "langfuse.observation.input" not in serialized
        assert "langfuse.observation.output" not in serialized
        assert "langfuse.session.id" not in serialized
    provider.shutdown()


def test_unexpected_error_keeps_safe_body_correlation_and_actual_status(monkeypatch):
    from fastapi.testclient import TestClient

    from backend.app.core.telemetry_http import TelemetryHTTP

    async def crash(scope, receive, send):
        raise RuntimeError("PRIVATE_PROVIDER_SECRET")

    exporter = InMemorySpanExporter()
    provider = TracerProvider()
    provider.add_span_processor(SimpleSpanProcessor(exporter))
    monkeypatch.setattr(telemetry, "_provider", provider)
    response = TestClient(TelemetryHTTP(crash)).get("/")
    assert response.status_code == 503
    assert response.headers["x-request-id"] == response.json()["request_id"]
    UUID(response.json()["request_id"])
    assert "PRIVATE_PROVIDER_SECRET" not in response.text
    span = exporter.get_finished_spans()[0]
    assert span.attributes["http.response.status_code"] == 503
    assert span.status.status_code == telemetry.trace.StatusCode.ERROR
    provider.shutdown()
