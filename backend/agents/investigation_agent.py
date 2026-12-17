
from backend.services.investigation_service import InvestigationService
from backend.memory.memory_retriever import MemoryRetriever
from backend.memory.memory_organizer import MemoryOrganizer
from backend.agents.incident_agent import IncidentAgent


class InvestigationAgent:
    """
    Coordinates the complete incident investigation workflow.

    Responsibilities:
    1. Investigate incoming logs.
    2. Retrieve historical incidents.
    3. Organize and deduplicate historical memories.
    4. Compare current incidents with historical memories.
    5. Rank related failures and resolutions.
    """

    def __init__(self):
        self.investigation_service = InvestigationService()
        self.memory_retriever = MemoryRetriever()
        self.memory_organizer = MemoryOrganizer()
        self.incident_agent = IncidentAgent()

    def investigate(self, logs):
        """
        Execute the complete investigation workflow.
        """

        if not isinstance(logs, list):
            raise TypeError(
                "Logs must be provided as a list."
            )

        if not logs:
            raise ValueError(
                "At least one log entry is required."
            )

        # Step 1: Analyze the current incident.
        investigation = self.investigation_service.investigate(
            logs
        )

        # Step 2: Extract error and warning messages.
        incident_description = " ".join(
            item.get("message", "")
            for item in (
                investigation["log_analysis"]["errors"]
                + investigation["log_analysis"]["warnings"]
            )
        )

        # Step 3: Retrieve and organize historical memories.
        if incident_description.strip():

            historical_response = (
                self.memory_retriever.retrieve_similar_incidents(
                    incident_description
                )
            )

            organized_result = self.memory_organizer.process(
                historical_response
            )

            historical_summary = organized_result["summary"]
            historical_memories = organized_result["memories"]

        else:

            # No errors or warnings: skip historical retrieval.
            historical_summary = {
                "total_results": 0,
                "unique_grouped_facts": 0,
                "possible_failures": 0,
                "possible_resolutions": 0,
                "other_memories": 0
            }

            historical_memories = []

        # Step 4: Prepare the current incident for comparison.
        classification = investigation["classification"]

        current_incident = {
            "category": classification["category"],
            "description": incident_description
        }

        # Step 5: Validate the complete investigation data.
        comparison_input = {
            "current_investigation": investigation,
            "historical_summary": historical_summary,
            "historical_memories": historical_memories
        }

        self.incident_agent.validate_input(
            comparison_input
        )

        # Step 6: Compare and rank historical memories.
        historical_comparison = (
            self.incident_agent.compare_historical_memories(
                current_incident,
                historical_memories
            )
        )

        # Step 7: Return the complete investigation.
        return {
            "current_investigation": investigation,
            "historical_summary": historical_summary,
            "historical_memories": historical_memories,
            "historical_comparison": historical_comparison
        }

    def close(self):
        """
        Close the resources used by the investigation workflow.
        """

        self.memory_retriever.close()
