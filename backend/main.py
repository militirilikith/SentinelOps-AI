
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from backend.config import settings
from backend.agents.investigation_agent import InvestigationAgent
from backend.memory.memory_manager import MemoryManager
from backend.code_intelligence.scanner import CodebaseScanner


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description=(
        "AI-powered incident investigation, "
        "organizational memory, and code intelligence platform."
    )
)


# -----------------------------
# REQUEST MODELS
# -----------------------------

class InvestigationRequest(BaseModel):
    logs: list[str]


class MemoryRequest(BaseModel):
    incident_content: str
    metadata: dict = Field(default_factory=dict)


class MemorySearchRequest(BaseModel):
    query: str


class CodebaseScanRequest(BaseModel):
    project_path: str = Field(
        min_length=1,
        max_length=1000
    )


# -----------------------------
# ROOT AND HEALTH
# -----------------------------

@app.get("/")
def root():
    return {
        "application": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "status": "running",
        "message": "Welcome to SentinelOps-AI"
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "application": settings.APP_NAME
    }


# -----------------------------
# INCIDENT INVESTIGATION
# -----------------------------

@app.post("/investigate")
def investigate_incident(request: InvestigationRequest):

    if not request.logs:
        raise HTTPException(
            status_code=400,
            detail="At least one log entry is required."
        )

    agent = None

    try:
        agent = InvestigationAgent()

        result = agent.investigate(request.logs)

        return result

    except (TypeError, ValueError) as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="An unexpected error occurred during investigation."
        )

    finally:
        if agent is not None:
            agent.close()


# -----------------------------
# HINDSIGHT MEMORY STORAGE
# -----------------------------

@app.post("/memories")
def store_memory(request: MemoryRequest):

    if not request.incident_content.strip():
        raise HTTPException(
            status_code=400,
            detail="Incident content cannot be empty."
        )

    manager = None

    try:
        manager = MemoryManager()

        result = manager.store_incident(
            incident_content=request.incident_content,
            metadata=request.metadata
        )

        if hasattr(result, "model_dump"):
            result = result.model_dump()

        return {
            "status": "success",
            "message": "Incident memory stored successfully.",
            "result": result
        }

    except (TypeError, ValueError) as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="An unexpected error occurred while storing memory."
        )

    finally:
        if manager is not None:
            manager.close()


# -----------------------------
# HINDSIGHT MEMORY SEARCH
# -----------------------------

@app.post("/memories/search")
def search_memories(request: MemorySearchRequest):

    if not request.query.strip():
        raise HTTPException(
            status_code=400,
            detail="Search query cannot be empty."
        )

    manager = None

    try:
        manager = MemoryManager()

        result = manager.retrieve_incidents(
            query=request.query
        )

        if hasattr(result, "model_dump"):
            result = result.model_dump()

        return {
            "status": "success",
            "query": request.query,
            "results": result
        }

    except (TypeError, ValueError) as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="An unexpected error occurred while searching memories."
        )

    finally:
        if manager is not None:
            manager.close()


# -----------------------------
# CODEBASE INTELLIGENCE
# -----------------------------

@app.post("/codebase/scan")
def scan_codebase(request: CodebaseScanRequest):
    """
    Scans a selected project directory.

    Features:
    - Folder and file discovery
    - Python class and function extraction
    - Import extraction
    - Syntax error detection
    - File metadata and SHA256 hashes

    This operation is read-only.
    """

    try:
        scanner = CodebaseScanner()

        result = scanner.scan(
            request.project_path
        )

        return result

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="An unexpected error occurred while scanning the project."
        )
