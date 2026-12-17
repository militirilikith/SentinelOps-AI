
import pytest

from backend.incident_engine.incident_classifier import IncidentClassifier


def test_database_classification():
    classifier = IncidentClassifier()

    result = classifier.classify(
        "Database query failed. Postgres connection problem."
    )

    assert result["category"] == "DATABASE"
    assert result["confidence"] == 1.0
    assert result["scores"]["DATABASE"] == 3


def test_network_classification():
    classifier = IncidentClassifier()

    result = classifier.classify(
        "Network timeout occurred because DNS failed."
    )

    assert result["category"] == "NETWORK"
    assert result["confidence"] == 1.0


def test_unknown_classification():
    classifier = IncidentClassifier()

    result = classifier.classify(
        "The user opened the dashboard successfully."
    )

    assert result["category"] == "UNKNOWN"
    assert result["confidence"] == 0.0


def test_ambiguous_classification():
    classifier = IncidentClassifier()

    result = classifier.classify(
        "Database network."
    )

    assert result["category"] == "AMBIGUOUS"
    assert result["confidence"] == 0.0

    assert result["scores"]["DATABASE"] == 1
    assert result["scores"]["NETWORK"] == 1


def test_confidence_calculation():
    classifier = IncidentClassifier()

    result = classifier.classify(
        "Database SQL query failed. Network timeout."
    )

    assert result["category"] == "DATABASE"
    assert result["scores"]["DATABASE"] == 3
    assert result["scores"]["NETWORK"] == 2
    assert result["confidence"] == 0.6


def test_invalid_input_type():
    classifier = IncidentClassifier()

    with pytest.raises(TypeError):
        classifier.classify(123)


def test_empty_input():
    classifier = IncidentClassifier()

    with pytest.raises(ValueError):
        classifier.classify("   ")
