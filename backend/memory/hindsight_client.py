
from hindsight_client import Hindsight

from backend.config import settings


class HindsightMemoryClient:
    """
    Handles communication between SentinelOps-AI
    and the Hindsight persistent memory service.
    """

    def __init__(self):
        self.client = Hindsight(
            base_url=settings.HINDSIGHT_API_URL
        )

        self.bank_id = settings.HINDSIGHT_BANK_ID

    def create_memory_bank(self):
        """
        Creates the organizational memory bank.
        """

        return self.client.create_bank(
            bank_id=self.bank_id,
            name="SentinelOps Organizational Memory",
            mission=(
                "Remember incident causes, investigation evidence, "
                "failed remediation attempts, successful resolutions, "
                "and lessons that improve future incident response."
            )
        )

    def store_incident(self, incident_content, metadata=None):
        """
        Stores an incident experience in persistent memory.
        """

        return self.client.retain(
            bank_id=self.bank_id,
            content=incident_content,
            context="SentinelOps-AI incident investigation",
            metadata=metadata or {},
            tags=["incident", "sentinelops"]
        )

    def search_incidents(self, query):
        """
        Retrieves relevant historical incident memories.
        """

        return self.client.recall(
            bank_id=self.bank_id,
            query=query,
            max_tokens=2000
        )

    def reflect_on_incidents(self, query):
        """
        Uses Hindsight to reason over organizational memories.
        """

        return self.client.reflect(
            bank_id=self.bank_id,
            query=query,
            budget="mid"
        )

    def close(self):
        """
        Closes the Hindsight client connection.
        """

        self.client.close()
