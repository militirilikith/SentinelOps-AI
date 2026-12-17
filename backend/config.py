
import os
from dotenv import load_dotenv

# Load environment variables from .env
load_dotenv()

class Settings:
    APP_NAME = "SentinelOps-AI"
    APP_VERSION = "1.0.0"

    # Groq configuration
    GROQ_API_KEY = os.getenv("GROQ_API_KEY")
    GROQ_MODEL = os.getenv(
        "GROQ_MODEL",
        "llama-3.3-70b-versatile"
    )

    # Hindsight configuration
    HINDSIGHT_API_URL = os.getenv(
        "HINDSIGHT_API_URL",
        "http://localhost:8888"
    )

    HINDSIGHT_BANK_ID = os.getenv(
        "HINDSIGHT_BANK_ID",
        "sentinelops"
    )

settings = Settings()
