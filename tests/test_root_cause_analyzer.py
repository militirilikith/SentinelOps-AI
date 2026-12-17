
import pytest

from backend.incident_engine.root_cause_analyzer import RootCauseAnalyzer


def test_database_possible_cause():
    analyzer = RootCauseAnalyzer()

    log_analysis = {
        "errors": [
            {
                "timestamp": "2026-12-17 10:05:00",
                "message": "Database connection failed"
            }
        ],
        "warnings": []
    }

    result = analyzer.analyze(log_analysis, "DATABASE")

    assert result["category"] == "DATABASE"
    assert "database-related failure" in result["possible_cause"]
    assert result["confidence"] == "MODERATE"


def test_network_possible_cause():
    analyzer = RootCauseAnalyzer()

    log_analysis = {
        "errors": [
            {
                "timestamp": "2026-12-17 10:05:00",
                "message": "Network timeout"
            }
        ],
        "warnings": []
    }

    result = analyzer.analyze(log_analysis, "NETWORK")

    assert result["category"] == "NETWORK"
    assert "network connectivity issue" in result["possible_cause"]


def test_insufficient_evidence():
    analyzer = RootCauseAnalyzer()

    log_analysis = {
        "errors": [],
        "warnings": []
    }

    result = analyzer.analyze(log_analysis, "DATABASE")

    assert result["possible_cause"] == "Insufficient evidence"
    assert result["supporting_evidence"] == []
    assert result["confidence"] == "LOW"


def test_evidence_chronological_order():
    analyzer = RootCauseAnalyzer()

    log_analysis = {
        "errors": [
            {
                "timestamp": "2026-12-17 10:05:00",
                "message": "Database connection failed"
            }
        ],
        "warnings": [
            {
                "timestamp": "2026-12-17 10:02:00",
                "message": "Connection pool warning"
            },
            {
                "timestamp": "2026-12-17 10:03:00",
                "message": "Database response delayed"
            }
        ]
    }

    result = analyzer.analyze(log_analysis, "DATABASE")

    timestamps = [
        item["timestamp"]
        for item in result["supporting_evidence"]
    ]

    assert timestamps == [
        "2026-12-17 10:02:00",
        "2026-12-17 10:03:00",
        "2026-12-17 10:05:00"
    ]


def test_earliest_error_added_to_possible_cause():
    analyzer = RootCauseAnalyzer()

    log_analysis = {
        "errors": [
            {
                "timestamp": "2026-12-17 10:05:00",
                "message": "Second error"
            },
            {
                "timestamp": "2026-12-17 10:02:00",
                "message": "First error"
            }
        ],
        "warnings": []
    }

    result = analyzer.analyze(log_analysis, "DATABASE")

    assert "First error" in result["possible_cause"]
    assert "Second error" not in result["possible_cause"]


def test_ambiguous_category_has_low_confidence():
    analyzer = RootCauseAnalyzer()

    log_analysis = {
        "errors": [
            {
                "timestamp": "2026-12-17 10:05:00",
                "message": "Multiple system failures"
            }
        ],
        "warnings": []
    }

    result = analyzer.analyze(log_analysis, "AMBIGUOUS")

    assert result["confidence"] == "LOW"


def test_invalid_log_analysis_type():
    analyzer = RootCauseAnalyzer()

    with pytest.raises(TypeError):
        analyzer.analyze([], "DATABASE")


def test_invalid_category_type():
    analyzer = RootCauseAnalyzer()

    with pytest.raises(TypeError):
        analyzer.analyze({}, 123)


def test_invalid_evidence_structure():
    analyzer = RootCauseAnalyzer()

    log_analysis = {
        "errors": "not a list",
        "warnings": []
    }

    with pytest.raises(ValueError):
        analyzer.analyze(log_analysis, "DATABASE")
