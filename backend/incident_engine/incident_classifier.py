
class IncidentClassifier:
    """
    Classifies incidents using keyword-based rules.
    """

    CATEGORY_KEYWORDS = {
        "DATABASE": [
            "database",
            "sql",
            "query",
            "connection pool",
            "postgres"
        ],

        "NETWORK": [
            "network",
            "timeout",
            "connection refused",
            "dns",
            "socket"
        ],

        "APPLICATION": [
            "application crashed",
            "exception",
            "application error",
            "process failed"
        ],

        "AUTHENTICATION": [
            "unauthorized",
            "invalid credentials",
            "authentication failed",
            "access denied"
        ],

        "PERFORMANCE": [
            "slow response",
            "high latency",
            "response delayed",
            "high cpu",
            "high memory"
        ]
    }

    def classify(self, incident_description):
        """
        Identify the most relevant incident category.
        """

        if not isinstance(incident_description, str):
            raise TypeError("Incident description must be a string.")

        if not incident_description.strip():
            raise ValueError("Incident description cannot be empty.")

        description = incident_description.lower()

        category_scores = {}

        for category, keywords in self.CATEGORY_KEYWORDS.items():

            score = 0

            for keyword in keywords:
                if keyword in description:
                    score += 1

            category_scores[category] = score

        best_category = max(
            category_scores,
            key=category_scores.get
        )

        if category_scores[best_category] == 0:
            return {
                "category": "UNKNOWN",
                "confidence": 0.0,
                "scores": category_scores
            }

        highest_score = category_scores[best_category]

        tied_categories = [
            category
            for category, score in category_scores.items()
            if score == highest_score
        ]

        if len(tied_categories) > 1:
            return {
                "category": "AMBIGUOUS",
                "confidence": 0.0,
                "scores": category_scores
            }

        total_matches = sum(category_scores.values())

        confidence = highest_score / total_matches

        return {
            "category": best_category,
            "confidence": round(confidence, 2),
            "scores": category_scores
        }
