
from backend.incident_engine.log_analyzer import LogAnalyzer


def test_log_severity_counts():
    logs = [
        "2026-12-17 10:00:00 INFO Application started",
        "2026-12-17 10:01:00 WARNING Database response delayed",
        "2026-12-17 10:02:00 ERROR Database connection failed",
        "2026-12-17 10:03:00 ERROR Request processing failed"
    ]

    analyzer = LogAnalyzer(logs)
    result = analyzer.analyze()

    assert result["total_logs"] == 4

    assert result["severity_counts"] == {
        "INFO": 1,
        "WARNING": 1,
        "ERROR": 2
    }


def test_error_extraction():
    logs = [
        "2026-12-17 10:02:00 ERROR Database connection failed"
    ]

    analyzer = LogAnalyzer(logs)
    result = analyzer.analyze()

    assert len(result["errors"]) == 1

    assert result["errors"][0]["message"] == (
        "Database connection failed"
    )

    assert result["errors"][0]["timestamp"] == (
        "2026-12-17 10:02:00"
    )


def test_warning_extraction():
    logs = [
        "2026-12-17 10:01:00 WARNING Database response delayed"
    ]

    analyzer = LogAnalyzer(logs)
    result = analyzer.analyze()

    assert len(result["warnings"]) == 1

    assert result["warnings"][0]["message"] == (
        "Database response delayed"
    )


def test_malformed_logs_are_ignored():
    logs = [
        "2026-12-17 10:00:00 INFO Application started",
        "Malformed log entry",
        "",
        "2026-12-17"
    ]

    analyzer = LogAnalyzer(logs)
    result = analyzer.analyze()

    assert result["total_logs"] == 4
    assert result["severity_counts"] == {
        "INFO": 1
    }


def test_non_string_logs_are_ignored():
    logs = [
        "2026-12-17 10:00:00 INFO Application started",
        123,
        None
    ]

    analyzer = LogAnalyzer(logs)
    result = analyzer.analyze()

    assert result["total_logs"] == 3
    assert result["severity_counts"] == {
        "INFO": 1
    }


def test_invalid_log_input():
    analyzer = LogAnalyzer("not a list")

    try:
        analyzer.analyze()
    except TypeError as error:
        assert str(error) == "Logs must be provided as a list."
    else:
        assert False, "Expected TypeError was not raised."
