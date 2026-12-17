
from backend.memory.memory_manager import MemoryManager


class MemoryRetriever:
    """
    Retrieves historical incident memories
    that may help investigate a new incident.
    """

    def __init__(self):
        self.memory_manager = MemoryManager()

    def retrieve_similar_incidents(self, incident_description):
        """
        Search Hindsight for incidents related
        to the current incident.
        """

        if not isinstance(incident_description, str):
            raise TypeError("Incident description must be a string.")

        if not incident_description.strip():
            raise ValueError("Incident description cannot be empty.")

        memories = self.memory_manager.retrieve_incidents(
            incident_description
        )

        return memories

    def close(self):
        """
        Close the underlying Hindsight connection.
        """

        self.memory_manager.close()
