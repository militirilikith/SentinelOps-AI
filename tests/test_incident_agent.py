
import pytest

from backend.agents.incident_agent import IncidentAgent


def test_valid_investigation_result():

    agent = IncidentAgent()

    result = {
        "current_investigation": {
            "classification": {
                "category": "DATABASE",
                "confidence": 0.8
            }
        },
        "historical_summary": {
            "total_results": 1
        },
        "historical_memories": [
            {
                "category": "POSSIBLE_FAILURE",
                "text": "Database connection failed."
            }
        ]
    }

    assert agent.validate_input(result) is True


def test_invalid_input_type():

    agent = IncidentAgent()

    with pytest.raises(TypeError):
        agent.validate_input([])


def test_missing_required_field():

    agent = IncidentAgent()

    with pytest.raises(ValueError):
        agent.validate_input({
            "current_investigation": {},
            "historical_summary": {}
        })


def test_invalid_historical_memories():

    agent = IncidentAgent()

    result = {
        "current_investigation": {
            "classification": {
                "category": "DATABASE"
            }
        },
        "historical_summary": {},
        "historical_memories": "not a list"
    }

    with pytest.raises(TypeError):
        agent.validate_input(result)


def test_similarity_scoring():

    agent = IncidentAgent()

    current = {
        "category": "DATABASE",
        "description": "Database connection timeout"
    }

    historical = {
        "text": "Database connection failed due to timeout",
        "relevance_score": 0.9
    }

    result = agent.calculate_similarity(
        current,
        historical
    )

    assert result["category_score"] == 40
    assert result["keyword_score"] == 30
    assert result["hindsight_score"] == 27
    assert result["total_score"] == 97


def test_invalid_relevance_score():

    agent = IncidentAgent()

    current = {
        "category": "DATABASE",
        "description": "Database connection timeout"
    }

    historical = {
        "text": "Database connection failed",
        "relevance_score": 1.5
    }

    with pytest.raises(ValueError):
        agent.calculate_similarity(
            current,
            historical
        )


def test_common_words_do_not_increase_similarity():

    agent = IncidentAgent()

    current = {
        "category": "DATABASE",
        "description": "Database connection failed"
    }

    historical = {
        "text": "Database connection was restored",
        "relevance_score": 0
    }

    result = agent.calculate_similarity(
        current,
        historical
    )

    assert result["shared_keywords"] == [
        "connection",
        "database"
    ]

    assert result["keyword_score"] == 20


def test_compare_historical_memories():

    agent = IncidentAgent()

    current = {
        "category": "DATABASE",
        "description": "Database connection timeout"
    }

    memories = [
        {
            "category": "POSSIBLE_FAILURE",
            "text": "Database connection failed",
            "relevance_score": 0.9
        },
        {
            "category": "POSSIBLE_RESOLUTION",
            "text": "Database connection restored",
            "relevance_score": 0.8
        },
        {
            "category": "OTHER",
            "text": "Weather conditions were normal",
            "relevance_score": 0.1
        }
    ]

    result = agent.compare_historical_memories(
        current,
        memories
    )

    assert result["total_compared"] == 3
    assert result["relevant_count"] == 2

    assert len(result["related_failures"]) == 1
    assert len(result["historical_resolutions"]) == 1

    scores = [
        item["similarity"]["total_score"]
        for item in result["ranked_memories"]
    ]

    assert scores == sorted(scores, reverse=True)


def test_compare_empty_historical_memories():

    agent = IncidentAgent()

    current = {
        "category": "DATABASE",
        "description": "Database connection timeout"
    }

    result = agent.compare_historical_memories(
        current,
        []
    )

    assert result["total_compared"] == 0
    assert result["relevant_count"] == 0
    assert result["related_failures"] == []
    assert result["historical_resolutions"] == []
