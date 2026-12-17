
from backend.memory.memory_organizer import MemoryOrganizer


def create_sample_response():
    return {
        "results": [
            {
                "id": "memory-001",
                "text": "The database connection failed.",
                "type": "observation",
                "context": "Incident investigation",
                "metadata": {"incident_id": "TEST-001"},
                "scores": {"final": 0.95},
                "document_id": "doc-001"
            },
            {
                "id": "memory-002",
                "text": "The database connection failed.",
                "type": "world",
                "context": "Incident investigation",
                "metadata": {"incident_id": "TEST-001"},
                "scores": {"final": 0.90},
                "document_id": "doc-001"
            },
            {
                "id": "memory-003",
                "text": "Restarting the application restored the connection.",
                "type": "observation",
                "context": "Incident investigation",
                "metadata": {"incident_id": "TEST-002"},
                "scores": {"final": 0.88},
                "document_id": "doc-002"
            }
        ]
    }


def test_memory_categorization():

    organizer = MemoryOrganizer()

    assert organizer._categorize_memory(
        "The database connection failed."
    ) == "POSSIBLE_FAILURE"

    assert organizer._categorize_memory(
        "Restarting the application restored the connection."
    ) == "POSSIBLE_RESOLUTION"

    assert organizer._categorize_memory(
        "The application started successfully."
    ) == "OTHER"


def test_memory_organization():

    organizer = MemoryOrganizer()

    result = organizer.organize(
        create_sample_response()
    )

    assert len(result) == 3


def test_memory_deduplication():

    organizer = MemoryOrganizer()

    organized = organizer.organize(
        create_sample_response()
    )

    grouped = organizer.deduplicate(organized)

    assert len(grouped) == 2

    failure = next(
        memory for memory in grouped
        if memory["category"] == "POSSIBLE_FAILURE"
    )

    assert len(failure["sources"]) == 2


def test_memory_summary():

    organizer = MemoryOrganizer()

    result = organizer.process(
        create_sample_response()
    )

    summary = result["summary"]

    assert summary["total_results"] == 3
    assert summary["unique_grouped_facts"] == 2
    assert summary["possible_failures"] == 1
    assert summary["possible_resolutions"] == 1
    assert summary["other_memories"] == 0


def test_failure_resolution_correlation():

    organizer = MemoryOrganizer()

    memories = [
        {
            "category": "POSSIBLE_FAILURE",
            "text": "Database connection pool exhausted",
            "date": "2026-12-17"
        },
        {
            "category": "POSSIBLE_RESOLUTION",
            "text": "Database connection pool configuration corrected",
            "date": "2026-12-17"
        }
    ]

    result = organizer.correlate_failures_and_resolutions(
        memories
    )

    assert len(result) == 1

    correlation = result[0]

    assert correlation["shared_keywords"] == [
        "connection",
        "database",
        "pool"
    ]

    assert correlation["confidence"] == "LOW"
    assert correlation["causation_verified"] is False


def test_unrelated_failure_and_resolution_are_not_correlated():

    organizer = MemoryOrganizer()

    memories = [
        {
            "category": "POSSIBLE_FAILURE",
            "text": "Database connection pool exhausted"
        },
        {
            "category": "POSSIBLE_RESOLUTION",
            "text": "Restarting the payment application restored service"
        }
    ]

    result = organizer.correlate_failures_and_resolutions(
        memories
    )

    assert result == []


def test_correlation_requires_two_shared_keywords():

    organizer = MemoryOrganizer()

    memories = [
        {
            "category": "POSSIBLE_FAILURE",
            "text": "Database connection failed"
        },
        {
            "category": "POSSIBLE_RESOLUTION",
            "text": "Connection restored"
        }
    ]

    result = organizer.correlate_failures_and_resolutions(
        memories
    )

    assert result == []


def test_empty_memories_produce_no_correlations():

    organizer = MemoryOrganizer()

    result = organizer.correlate_failures_and_resolutions(
        []
    )

    assert result == []


def test_process_returns_correlations():

    organizer = MemoryOrganizer()

    result = organizer.process(
        create_sample_response()
    )

    assert "summary" in result
    assert "memories" in result
    assert "correlations" in result
    assert isinstance(result["correlations"], list)
