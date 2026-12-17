
import pytest

from backend.services.investigation_service import InvestigationService


def test_database_investigation_pipeline():
    service = InvestigationService()

    logs = [
        "2026-12-17 10:00:00 WARNING Database connection pool exhausted",
        "2026-12-17 10:02:00 ERROR Database query failed",
        "2026-12-17 10:03:00 INFO Retrying operation"
    ]

    result = service.investigate(logs)

    assert result["log_analysis"]["total_logs"] == 3
    assert result["classification"]["category"] == "DATABASE"
    assert result["root_cause_analysis"]["category"] == "DATABASE"
    assert result["root_cause_analysis"]["confidence"] == "MODERATE"


def test_network_investigation_pipeline():
    service = InvestigationService()

    logs = [
        "2026-12-17 10:00:00 ERROR Network timeout occurred"
    ]

    result = service.investigate(logs)

    assert result["classification"]["category"] == "NETWORK"
    assert result["root_cause_analysis"]["category"] == "NETWORK"


def test_info_only_logs_produce_unknown_category():
    service = InvestigationService()

    logs = [
        "2026-12-17 10:00:00 INFO Application started successfully"
    ]

    result = service.investigate(logs)

    assert result["classification"]["category"] == "UNKNOWN"
    assert result["root_cause_analysis"]["confidence"] == "LOW"


def test_invalid_input_type():
    service = InvestigationService()

    with pytest.raises(TypeError):
        service.investigate("not a list")


def test_empty_logs():
    service = InvestigationService()

    with pytest.raises(ValueError):
        service.investigate([])


def test_all_components_are_called(monkeypatch):
    service = InvestigationService()

    calls = {"classifier": False, "root_cause": False}

    original_classify = service.incident_classifier.classify
    original_analyze = service.root_cause_analyzer.analyze

    def classify_spy(description):
        calls["classifier"] = True
        return original_classify(description)

    def root_cause_spy(log_analysis, category):
        calls["root_cause"] = True
        return original_analyze(log_analysis, category)

    monkeypatch.setattr(
        service.incident_classifier, "classify", classify_spy
    )

    monkeypatch.setattr(
        service.root_cause_analyzer, "analyze", root_cause_spy
    )

    service.investigate([
        "2026-12-17 10:00:00 ERROR Database connection failed"
    ])

    assert calls["classifier"] is True
    assert calls["root_cause"] is True
