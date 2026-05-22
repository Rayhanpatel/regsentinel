"""Central configuration. Loads secrets from the repo-root .env regardless of cwd."""
from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

# repo root = parent of the package directory (this file lives in <repo>/regsentinel/config.py)
REPO_ROOT = Path(__file__).resolve().parent.parent
ENV_PATH = REPO_ROOT / ".env"

# Load .env from the repo root explicitly so behaviour is independent of cwd.
load_dotenv(ENV_PATH, override=False)

# --- paths ---------------------------------------------------------------
DATA_DIR = REPO_ROOT / "data"
CORPUS_DIR = DATA_DIR / "corpus"          # regulation text docs for RAG
SUBSTANCES_PATH = DATA_DIR / "substances.json"
CHROMA_DIR = REPO_ROOT / ".chroma"
CHROMA_COLLECTION = "reg_text"

# --- models --------------------------------------------------------------
# Generation model drives the agent loop; the judge is a *distinct* model to
# avoid self-evaluation bias (see eval/run_eval.py).
AGENT_MODEL = os.getenv("REGSENTINEL_AGENT_MODEL", "claude-sonnet-4-6")
JUDGE_MODEL = os.getenv("REGSENTINEL_JUDGE_MODEL", "claude-opus-4-7")

# --- secrets -------------------------------------------------------------
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")
LANGFUSE_PUBLIC_KEY = os.getenv("LANGFUSE_PUBLIC_KEY", "")
LANGFUSE_SECRET_KEY = os.getenv("LANGFUSE_SECRET_KEY", "")
LANGFUSE_HOST = os.getenv("LANGFUSE_HOST", "https://us.cloud.langfuse.com")

LANGFUSE_ENABLED = bool(LANGFUSE_PUBLIC_KEY and LANGFUSE_SECRET_KEY)

# --- guardrail policy ----------------------------------------------------
# A compliance verdict at or above this risk tier is never returned directly;
# it is escalated for human ("over-the-loop") review.
HUMAN_REVIEW_RISK_TIERS = {"high"}

# Tool namespace exposed to the agent. Anything outside this prefix is denied
# by the PreToolUse guardrail hook.
MCP_NAMESPACE = "mcp__regintel__"


def require_anthropic_key() -> str:
    if not ANTHROPIC_API_KEY:
        raise RuntimeError(
            "ANTHROPIC_API_KEY is not set. Copy .env.example to .env and fill it in."
        )
    return ANTHROPIC_API_KEY
