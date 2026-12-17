
class RootCauseAnalyzer:
    """
    Analyzes incident evidence and generates
    possible root-cause explanations.
    """

    def analyze(self, log_analysis, incident_category):
        """
        Analyze log findings and incident category.
        """

        if not isinstance(log_analysis, dict):
            raise TypeError("Log analysis must be a dictionary.")

        if not isinstance(incident_category, str):
            raise TypeError("Incident category must be a string.")

        errors = log_analysis.get("errors", [])
        warnings = log_analysis.get("warnings", [])

        if not isinstance(errors, list) or not isinstance(warnings, list):
            raise ValueError("Errors and warnings must be lists.")

        if not errors and not warnings:
            return {
                "possible_cause": "Insufficient evidence",
                "category": incident_category,
                "supporting_evidence": [],
                "confidence": "LOW"
            }

        evidence = []

        for warning in warnings:
            evidence.append({
                "type": "WARNING",
                "timestamp": warning.get("timestamp"),
                "message": warning.get("message")
            })

        for error in errors:
            evidence.append({
                "type": "ERROR",
                "timestamp": error.get("timestamp"),
                "message": error.get("message")
            })

        evidence.sort(
            key=lambda item: item.get("timestamp") or ""
        )

        first_error = next(
            (item for item in evidence if item["type"] == "ERROR"),
            None
        )

        if incident_category == "DATABASE":
            possible_cause = (
                "A database-related failure may have contributed "
                "to the incident."
            )

        elif incident_category == "NETWORK":
            possible_cause = (
                "A network connectivity issue may have contributed "
                "to the incident."
            )

        elif incident_category == "APPLICATION":
            possible_cause = (
                "An application-level failure may have contributed "
                "to the incident."
            )

        elif incident_category == "AUTHENTICATION":
            possible_cause = (
                "An authentication or authorization problem may "
                "have contributed to the incident."
            )

        elif incident_category == "PERFORMANCE":
            possible_cause = (
                "A performance degradation may have contributed "
                "to the incident."
            )

        else:
            possible_cause = (
                "The available evidence is insufficient to identify "
                "a specific cause."
            )

        if first_error:
            possible_cause += (
                " The earliest recorded error was: "
                + str(first_error.get("message"))
            )

        return {
            "possible_cause": possible_cause,
            "category": incident_category,
            "supporting_evidence": evidence,
            "confidence": (
                "LOW" 
                if incident_category in("UNKNOWN","AMBIGUOUS") 
                else "MODERATE"
            )
        }
