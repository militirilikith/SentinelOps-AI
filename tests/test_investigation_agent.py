
from unittest.mock import Mock

import pytest

from backend.agents.investigation_agent import InvestigationAgent


@pytest.fixture
def agent():

    instance = InvestigationAgent()

    instance.investigation_service = Mock()
    instance.memory_retriever = Mock()
    instance.memory_organizer = Mock()

    return instance


def test_investigate_with_historical_memories(agent):

    agent.investigation_service.investigate.return_value = {
        "log_analysis": {
            "errors": [
                {"message": "Database connection timeout"}
            ],
            "warnings": []
        },
        "classification": {
            "category": "DATABASE",
            "confidence": 1.0
        }
    }

    agent.memory_retriever.retrieve_similar_incidents.return_value = {
        "results": []
    }

    agent.memory_organizer.process.return_value = {
        "summary": {
            "total_results": 1,
            "unique_grouped_facts": 1,
            "possible_failures": 1,
            "possible_resolutions": 0,
            "other_memories": 0
        },
        "memories": [
            {
                "category": "POSSIBLE_FAILURE",
                "text": "Database connection failed",
                "relevance_score": 0.9
            }
        ]
    }

    result = agent.investigate(["sample log"])

    assert "current_investigation" in result
    assert "historical_summary" in result
    assert "historical_memories" in result
    assert "historical_comparison" in result

    assert result["historical_comparison"]["total_compared"] == 1

    agent.memory_retriever.retrieve_similar_incidents.assert_called_once()


def test_investigate_without_errors_or_warnings(agent):

    agent.investigation_service.investigate.return_value = {
        "log_analysis": {
            "errors": [],
            "warnings": []
        },
        "classification": {
            "category": "UNKNOWN",
            "confidence": 0.0
        }
    }

    result = agent.investigate(["INFO application started"])

    assert result["historical_memories"] == []
    assert result["historical_comparison"]["total_compared"] == 0

    agent.memory_retriever.retrieve_similar_incidents.assert_not_called()


def test_investigate_rejects_invalid_input(agent):

    with pytest.raises(TypeError):
        agent.investigate("not a list")


def test_investigate_rejects_empty_logs(agent):

    with pytest.raises(ValueError):
        agent.investigate([])


def test_close_closes_memory_retriever(agent):

    agent.close()

    agent.memory_retriever.close.assert_called_once()
