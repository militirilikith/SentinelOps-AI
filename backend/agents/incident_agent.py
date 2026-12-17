
import re


class IncidentAgent:
    """
    Analyzes current incidents using historical
    organizational memory.

    Responsibilities:
    1. Validate investigation results.
    2. Calculate similarity between incidents.
    3. Compare and rank historical memories.
    4. Separate related failures and resolutions.
    """

    CATEGORY_KEYWORDS = {
        "DATABASE": [
            "database", "sql", "query",
            "connection", "postgres"
        ],
        "NETWORK": [
            "network", "timeout", "dns",
            "socket", "connectivity"
        ],
        "APPLICATION": [
            "application", "exception",
            "crash", "process", "server"
        ],
        "AUTHENTICATION": [
            "authentication", "unauthorized",
            "credentials", "access", "login"
        ],
        "PERFORMANCE": [
            "latency", "slow", "cpu",
            "memory", "performance"
        ]
    }

    STOP_WORDS = {
        "the", "was", "were", "is", "are",
        "a", "an", "and", "or", "but",
        "to", "of", "in", "on", "at",
        "for", "from", "with", "by",
        "due", "failed", "failure",
        "error", "errors", "issue",
        "problem", "problems", "restored",
        "resolved", "recovered", "fixed"
    }

    MINIMUM_RELEVANCE_SCORE = 30

    def __init__(self):
        """Initialize the IncidentAgent."""
        pass

    def validate_input(self, investigation_result):
        """
        Validate the output received from InvestigationAgent.
        """

        if not isinstance(investigation_result, dict):
            raise TypeError(
                "Investigation result must be a dictionary."
            )

        required_fields = [
            "current_investigation",
            "historical_summary",
            "historical_memories"
        ]

        for field in required_fields:
            if field not in investigation_result:
                raise ValueError(
                    f"Missing required field: {field}"
                )

        current = investigation_result["current_investigation"]

        if not isinstance(current, dict):
            raise TypeError(
                "Current investigation must be a dictionary."
            )

        if "classification" not in current:
            raise ValueError(
                "Current investigation must contain classification."
            )

        classification = current["classification"]

        if not isinstance(classification, dict):
            raise TypeError(
                "Classification must be a dictionary."
            )

        if "category" not in classification:
            raise ValueError(
                "Classification must contain a category."
            )

        summary = investigation_result["historical_summary"]

        if not isinstance(summary, dict):
            raise TypeError(
                "Historical summary must be a dictionary."
            )

        memories = investigation_result["historical_memories"]

        if not isinstance(memories, list):
            raise TypeError(
                "Historical memories must be a list."
            )

        for memory in memories:

            if not isinstance(memory, dict):
                raise TypeError(
                    "Every historical memory must be a dictionary."
                )

            for field in ["category", "text"]:
                if field not in memory:
                    raise ValueError(
                        f"Historical memory is missing: {field}"
                    )

            if not isinstance(memory["text"], str):
                raise TypeError(
                    "Historical memory text must be a string."
                )

        return True

    def _extract_keywords(self, text):
        """
        Extract meaningful keywords while removing
        common words that do not indicate similarity.
        """

        words = re.findall(
            r"\b[a-z0-9_]+\b",
            text.lower()
        )

        return {
            word
            for word in words
            if word not in self.STOP_WORDS
            and len(word) > 2
        }

    def calculate_similarity(
        self,
        current_incident,
        historical_memory
    ):
        """
        Calculate a heuristic similarity score
        between a current incident and a historical memory.
        """

        if not isinstance(current_incident, dict):
            raise TypeError(
                "Current incident must be a dictionary."
            )

        if not isinstance(historical_memory, dict):
            raise TypeError(
                "Historical memory must be a dictionary."
            )

        current_category = current_incident.get("category")
        historical_text = historical_memory.get("text", "")

        if not isinstance(current_category, str):
            raise TypeError(
                "Current incident category must be a string."
            )

        if not isinstance(historical_text, str):
            raise TypeError(
                "Historical memory text must be a string."
            )

        current_category = current_category.upper()

        # Signal 1: Category compatibility.
        category_score = 0

        historical_keywords = self._extract_keywords(
            historical_text
        )

        if current_category in self.CATEGORY_KEYWORDS:

            category_terms = self.CATEGORY_KEYWORDS[
                current_category
            ]

            if any(
                term in historical_keywords
                for term in category_terms
            ):
                category_score = 40

        # Signal 2: Shared technical keywords.
        current_text = current_incident.get("description", "")

        if not isinstance(current_text, str):
            raise TypeError(
                "Current incident description must be a string."
            )

        current_keywords = self._extract_keywords(current_text)

        shared_keywords = current_keywords.intersection(
            historical_keywords
        )

        keyword_score = min(
            len(shared_keywords) * 10,
            30
        )

        # Signal 3: Hindsight relevance.
        relevance = historical_memory.get(
            "relevance_score", 0
        )

        if relevance is None:
            relevance = 0

        if (
            isinstance(relevance, bool)
            or not isinstance(relevance, (int, float))
            or not 0 <= relevance <= 1
        ):
            raise ValueError(
                "Relevance score must be between 0 and 1."
            )

        hindsight_score = round(relevance * 30)

        total_score = (
            category_score
            + keyword_score
            + hindsight_score
        )

        return {
            "total_score": total_score,
            "category_score": category_score,
            "keyword_score": keyword_score,
            "hindsight_score": hindsight_score,
            "shared_keywords": sorted(shared_keywords)
        }

    def compare_historical_memories(
        self,
        current_incident,
        historical_memories
    ):
        """
        Compare the current incident against all
        historical memories and rank the results.
        """

        if not isinstance(historical_memories, list):
            raise TypeError(
                "Historical memories must be a list."
            )

        comparisons = []

        for memory in historical_memories:

            similarity = self.calculate_similarity(
                current_incident,
                memory
            )

            comparisons.append({
                "memory": memory,
                "similarity": similarity
            })

        # Sort by descending similarity.
        comparisons.sort(
            key=lambda item: item["similarity"]["total_score"],
            reverse=True
        )

        # Filter relevant memories.
        relevant_memories = [
            item
            for item in comparisons
            if item["similarity"]["total_score"]
            >= self.MINIMUM_RELEVANCE_SCORE
        ]

        # Separate failures.
        failures = [
            item
            for item in relevant_memories
            if item["memory"]["category"] == "POSSIBLE_FAILURE"
        ]

        # Separate resolutions.
        resolutions = [
            item
            for item in relevant_memories
            if item["memory"]["category"] == "POSSIBLE_RESOLUTION"
        ]

        return {
            "total_compared": len(comparisons),
            "relevant_count": len(relevant_memories),
            "related_failures": failures,
            "historical_resolutions": resolutions,
            "ranked_memories": relevant_memories
        }
