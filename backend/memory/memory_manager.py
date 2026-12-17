
from backend.memory.hindsight_client import HindsightMemoryClient


class MemoryManager:
    """
    Manages SentinelOps-AI's persistent organizational memory.

    Responsibilities:
    1. Store incident information.
    2. Retrieve relevant historical incidents.
    3. Generate investigation insights using Hindsight.
    """

    def __init__(self):
        self.memory_client = HindsightMemoryClient()

    def store_incident(self, incident_content, metadata=None):
        """
        Store an incident and its investigation details.

        Args:
            incident_content (str): Information about the incident.
            metadata (dict): Additional incident information.

        Returns:
            Hindsight retain response.
        """

        if not isinstance(incident_content, str):
            raise TypeError("Incident content must be a string.")

        if not incident_content.strip():
            raise ValueError("Incident content cannot be empty.")

        return self.memory_client.store_incident(
            incident_content=incident_content,
            metadata=metadata
        )

    def retrieve_incidents(self, query):
        """
        Search historical incidents relevant to a query.

        Args:
            query (str): What information we want to retrieve.

        Returns:
            Relevant memories from Hindsight.
        """

        if not isinstance(query, str):
            raise TypeError("Query must be a string.")

        if not query.strip():
            raise ValueError("Query cannot be empty.")

        return self.memory_client.search_incidents(query)

    def investigate_from_memory(self, query):
        """
        Ask Hindsight to reason over stored incident experiences.

        Note:
            This requires the configured LLM provider to be available.
        """

        if not isinstance(query, str):
            raise TypeError("Query must be a string.")

        if not query.strip():
            raise ValueError("Query cannot be empty.")

        return self.memory_client.reflect_on_incidents(query)

    def close(self):
        """
        Release the Hindsight client connection.
        """

        self.memory_client.close()
