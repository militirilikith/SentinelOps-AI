from backend.incident_engine.log_analyzer import LogAnalyzer
from backend.incident_engine.incident_classifier import IncidentClassifier
from backend.incident_engine.root_cause_analyzer import RootCauseAnalyzer


class InvestigationService:
    """
    Coordinates the complete incident investigation workflow.
    """

    def __init__(self):
        self.log_analyzer = LogAnalyzer([])
        self.incident_classifier = IncidentClassifier()
        self.root_cause_analyzer = RootCauseAnalyzer()

    def investigate(self, logs):
        """
        Analyze logs, classify the incident,
        and generate a possible root-cause explanation.
        """

        if not isinstance(logs, list):
            raise TypeError("Logs must be provided as a list.")

        if not logs:
            raise ValueError("At least one log entry is required.")

        # Step 1: Analyze logs.
        self.log_analyzer = LogAnalyzer(logs)
        log_analysis = self.log_analyzer.analyze()

        # Step 2: Prepare incident description.
        incident_description = " ".join(
            item.get("message", "")
            for item in (
                log_analysis["errors"] + log_analysis["warnings"]
            )
        )

        # Step 3: Classify incident.
        if incident_description.strip():
            classification = self.incident_classifier.classify(
                incident_description
            )
        else:
            classification = {
                "category": "UNKNOWN",
                "confidence": 0.0,
                "scores": {
                    category: 0
                    for category in self.incident_classifier.CATEGORY_KEYWORDS
                }
            }

        # Step 4: Analyze possible root cause.
        root_cause = self.root_cause_analyzer.analyze(
            log_analysis,
            classification["category"]
        )

        # Step 5: Return complete investigation.
        return {
            "log_analysis": log_analysis,
            "classification": classification,
            "root_cause_analysis": root_cause
        }
