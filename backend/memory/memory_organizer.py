
import re


class MemoryOrganizer:
    """
    Converts raw Hindsight search results into
    organized, categorized, deduplicated memories.

    Also identifies possible relationships between
    historical failures and resolutions.
    """

    RESOLUTION_KEYWORDS = [
        "restored",
        "resolved",
        "recovered",
        "restart",
        "restarted",
        "fixed",
        "corrected",
        "repaired",
        "reconfigured"
    ]

    FAILURE_KEYWORDS = [
        "failed",
        "failure",
        "crashed",
        "error",
        "unavailable",
        "exhausted",
        "timeout",
        "timed out"
    ]

    STOP_WORDS = {
        "the", "was", "were", "is", "are",
        "a", "an", "and", "or", "but",
        "to", "of", "in", "on", "at",
        "for", "from", "with", "by",
        "due", "after", "before",
        "has", "have", "had", "been",
        "this", "that", "it", "its",
        "during", "when", "then",
        "successfully", "possible"
    }

    MINIMUM_SHARED_KEYWORDS = 2

    def _get_response_data(self, memory_response):
        """
        Convert supported response objects into dictionaries.
        """

        if hasattr(memory_response, "model_dump"):
            return memory_response.model_dump()

        if isinstance(memory_response, dict):
            return memory_response

        raise TypeError(
            "Memory response must be a dictionary "
            "or a compatible Pydantic model."
        )

    def _categorize_memory(self, text):
        """
        Categorize a memory based on its content.
        """

        text_lower = text.lower()

        if any(
            word in text_lower
            for word in self.RESOLUTION_KEYWORDS
        ):
            return "POSSIBLE_RESOLUTION"

        if any(
            word in text_lower
            for word in self.FAILURE_KEYWORDS
        ):
            return "POSSIBLE_FAILURE"

        return "OTHER"

    def _normalize_memory(self, text):
        """
        Normalize text for deduplication.
        """

        text = text.lower().strip()

        date_match = re.search(
            r"\b\d{4}-\d{2}-\d{2}\b",
            text
        )

        memory_date = (
            date_match.group(0)
            if date_match
            else None
        )

        text = text.split("|")[0]

        text = re.sub(
            r"\b\d{4}-\d{2}-\d{2}\b",
            "",
            text
        )

        text = re.sub(
            r"\b\d{2}:\d{2}(?::\d{2})?\b",
            "",
            text
        )

        text = re.sub(
            r"\b(?:utc|gmt)\b",
            "",
            text
        )

        text = re.sub(r"^(a|an|the)\s+", "", text)
        text = re.sub(r"[^\w\s]", "", text)
        text = re.sub(r"\bat\b", "", text)
        text = re.sub(r"\bon\s*$", "", text)

        text = " ".join(text.split())

        return text, memory_date

    def _extract_keywords(self, text):
        """
        Extract meaningful words for memory comparison.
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

    def organize(self, memory_response):
        """
        Organize raw Hindsight results.
        """

        response_data = self._get_response_data(
            memory_response
        )

        if "results" not in response_data:
            raise ValueError(
                "Memory response does not contain results."
            )

        results = response_data["results"]

        if not isinstance(results, list):
            raise ValueError(
                "Memory results must be a list."
            )

        organized = []

        for memory in results:

            if not isinstance(memory, dict):
                continue

            text = memory.get("text", "")

            if not isinstance(text, str) or not text.strip():
                continue

            scores = memory.get("scores") or {}

            if not isinstance(scores, dict):
                scores = {}

            metadata = memory.get("metadata") or {}

            if not isinstance(metadata, dict):
                metadata = {}

            organized.append({
                "id": memory.get("id"),
                "text": text,
                "category": self._categorize_memory(text),
                "memory_type": memory.get("type"),
                "context": memory.get("context"),
                "metadata": metadata,
                "relevance_score": scores.get("final"),
                "document_id": memory.get("document_id")
            })

        return organized

    def deduplicate(self, memories):
        """
        Group duplicate memories while preserving source IDs.
        """

        grouped = {}

        for memory in memories:

            normalized_text, memory_date = (
                self._normalize_memory(memory["text"])
            )

            key = (
                memory["category"],
                normalized_text,
                memory_date
            )

            if key not in grouped:

                grouped[key] = {
                    "category": memory["category"],
                    "text": memory["text"].split("|")[0].strip(),
                    "date": memory_date,
                    "relevance_score": memory["relevance_score"],
                    "metadata": memory.get("metadata") or {},
                    "sources": []
                }

            grouped[key]["sources"].append({
                "id": memory["id"],
                "memory_type": memory["memory_type"],
                "document_id": memory["document_id"]
            })

            score = memory.get("relevance_score")
            current_score = grouped[key]["relevance_score"]

            if (
                score is not None
                and (
                    current_score is None
                    or score > current_score
                )
            ):
                grouped[key]["relevance_score"] = score

        return list(grouped.values())

    def correlate_failures_and_resolutions(self, memories):
        """
        Identify possible relationships between failures
        and resolutions using shared technical keywords.

        A keyword match is not proof of causation.
        """

        if not isinstance(memories, list):
            raise TypeError(
                "Memories must be provided as a list."
            )

        failures = [
            memory
            for memory in memories
            if memory.get("category") == "POSSIBLE_FAILURE"
        ]

        resolutions = [
            memory
            for memory in memories
            if memory.get("category") == "POSSIBLE_RESOLUTION"
        ]

        correlations = []

        for failure in failures:

            failure_keywords = self._extract_keywords(
                failure.get("text", "")
            )

            for resolution in resolutions:

                resolution_keywords = self._extract_keywords(
                    resolution.get("text", "")
                )

                shared_keywords = sorted(
                    failure_keywords.intersection(
                        resolution_keywords
                    )
                )

                # Require at least two shared keywords.
                if len(shared_keywords) < self.MINIMUM_SHARED_KEYWORDS:
                    continue

                correlations.append({
                    "failure": failure,
                    "possible_resolution": resolution,
                    "shared_keywords": shared_keywords,
                    "shared_keyword_count": len(shared_keywords),
                    "relationship": "POSSIBLE_FAILURE_RESOLUTION_LINK",
                    "confidence": "LOW",
                    "causation_verified": False
                })

        return correlations

    def summarize(self, memories, total_results):
        """
        Generate memory organization statistics.
        """

        return {
            "total_results": total_results,
            "unique_grouped_facts": len(memories),
            "possible_failures": sum(
                memory["category"] == "POSSIBLE_FAILURE"
                for memory in memories
            ),
            "possible_resolutions": sum(
                memory["category"] == "POSSIBLE_RESOLUTION"
                for memory in memories
            ),
            "other_memories": sum(
                memory["category"] == "OTHER"
                for memory in memories
            )
        }

    def process(self, memory_response):
        """
        Execute the complete memory organization workflow.
        """

        organized = self.organize(memory_response)

        grouped = self.deduplicate(organized)

        summary = self.summarize(
            grouped,
            total_results=len(organized)
        )

        correlations = (
            self.correlate_failures_and_resolutions(
                grouped
            )
        )

        return {
            "summary": summary,
            "memories": grouped,
            "correlations": correlations
        }
