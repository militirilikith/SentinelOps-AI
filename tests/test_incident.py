
from unittest.mock import MagicMock

from backend.agents.investigation_agent import InvestigationAgent


def test_investigation_agent_integration():

    # Arrange: create the agent.
    agent = InvestigationAgent()

    # Simulate a Hindsight response.
    fake_memory_response = {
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

    # Replace real memory retrieval with a mock.
    agent.memory_retriever.retrieve_similar_incidents = (
        MagicMock(return_value=fake_memory_response)
    )

    # Sample incident logs.
    logs = [
        "2026-12-17 10:00:00 INFO Application started",
        "2026-12-17 10:01:00 ERROR Database connection failed",
        "2026-12-17 10:02:00 WARNING Database response delayed"
    ]

    try:
        # Act: run the investigation.
        result = agent.investigate(logs)

        # Verify current investigation.
        assert "current_investigation" in result

        # Verify historical summary.
        summary = result["historical_summary"]

        assert summary["total_results"] == 3
        assert summary["unique_grouped_facts"] == 2
        assert summary["possible_failures"] == 1
        assert summary["possible_resolutions"] == 1

        # Verify duplicate grouping.
        memories = result["historical_memories"]

        assert len(memories) == 2

        failure = next(
            memory for memory in memories
            if memory["category"] == "POSSIBLE_FAILURE"
        )

        assert len(failure["sources"]) == 2

        # Verify historical retrieval was called.
        agent.memory_retriever.retrieve_similar_incidents.assert_called_once()

    finally:
        agent.close()


def test_info_only_logs_skip_memory_retrieval():

    agent = InvestigationAgent()

    agent.memory_retriever.retrieve_similar_incidents = MagicMock()

    logs = [
        "2026-12-17 10:00:00 INFO Application started",
        "2026-12-17 10:01:00 INFO Server running normally"
    ]

    try:
        result = agent.investigate(logs)

        assert (
            result["current_investigation"]["classification"]["category"]
            == "UNKNOWN"
        )

        assert result["historical_summary"]["total_results"] == 0
        assert result["historical_memories"] == []

        agent.memory_retriever.retrieve_similar_incidents.assert_not_called()

    finally:
        agent.close()


def test_info_only_logs_return_empty_historical_memories():

    agent = InvestigationAgent()

    agent.memory_retriever.retrieve_similar_incidents = MagicMock()

    logs = [
        "2026-12-17 10:00:00 INFO Application started"
    ]

    try:
        result = agent.investigate(logs)

        assert result["historical_memories"] == []

        assert (
            result["historical_summary"]["unique_grouped_facts"]
            == 0
        )

    finally:
        agent.close()
