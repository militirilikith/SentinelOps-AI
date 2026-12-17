
from collections import Counter
from datetime import datetime


class LogAnalyzer:
    """
    Analyzes application logs and extracts
    useful information about system events.
    """

    VALID_SEVERITIES = {
        "DEBUG",
        "INFO",
        "WARNING",
        "ERROR",
        "CRITICAL"
    }

    def __init__(self, logs):
        self.logs = logs

    def analyze(self):

        if not isinstance(self.logs, list):
            raise TypeError("Logs must be provided as a list.")

        severity_counts = Counter()
        errors = []
        warnings = []

        for log in self.logs:

            if not isinstance(log, str):
                continue

            parts = log.split(maxsplit=2)

            if len(parts) < 3:
                continue

            timestamp = parts[0] + " " + parts[1]

            severity_and_message = parts[2].split(
                maxsplit=1
            )

            severity = severity_and_message[0]

            # Validate timestamp format.
            try:
                datetime.strptime(
                    timestamp,
                    "%Y-%m-%d %H:%M:%S"
                )
            except ValueError:
                continue

            # Validate severity.
            if severity not in self.VALID_SEVERITIES:
                continue

            # Count valid log severity.
            severity_counts[severity] += 1

            # Extract error messages.
            if severity == "ERROR" or severity == "CRITICAL":

                message = (
                    severity_and_message[1]
                    if len(severity_and_message) > 1
                    else ""
                )

                errors.append({
                    "timestamp": timestamp,
                    "message": message.strip()
                })

            # Extract warning messages.
            elif severity == "WARNING":

                message = (
                    severity_and_message[1]
                    if len(severity_and_message) > 1
                    else ""
                )

                warnings.append({
                    "timestamp": timestamp,
                    "message": message.strip()
                })

        return {
            "total_logs": len(self.logs),
            "severity_counts": dict(severity_counts),
            "errors": errors,
            "warnings": warnings
        }
