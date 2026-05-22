"""Langfuse observability with graceful degradation.

If Langfuse is unconfigured or unreachable, every helper degrades to a no-op so
the agent keeps working — telemetry must never take down compliance answers.
"""
from __future__ import annotations

import contextlib

from . import config

_client = None
_initialized = False


def get_client():
    global _client, _initialized
    if _initialized:
        return _client
    _initialized = True
    if not config.LANGFUSE_ENABLED:
        _client = None
        return None
    try:
        from langfuse import Langfuse
        _client = Langfuse(
            public_key=config.LANGFUSE_PUBLIC_KEY,
            secret_key=config.LANGFUSE_SECRET_KEY,
            host=config.LANGFUSE_HOST,
        )
    except Exception:
        _client = None
    return _client


def enabled() -> bool:
    return get_client() is not None


class _NoopSpan:
    trace_id = None
    id = None
    def update(self, **kwargs):  # noqa: D401
        return self
    def score(self, **kwargs):
        return self


@contextlib.contextmanager
def observation(as_type: str, name: str, **kwargs):
    """Yield a Langfuse observation (span/generation) or a no-op equivalent."""
    lf = get_client()
    if lf is None:
        yield _NoopSpan()
        return
    try:
        with lf.start_as_current_observation(as_type=as_type, name=name, **kwargs) as obs:
            yield obs
    except Exception:
        yield _NoopSpan()


def score_trace(name: str, value, comment: str = "", data_type: str = "NUMERIC") -> None:
    lf = get_client()
    if lf is None:
        return
    try:
        lf.score_current_trace(name=name, value=value, comment=comment, data_type=data_type)
    except Exception:
        pass


def create_score(trace_id: str, name: str, value, comment: str = "", data_type: str = "NUMERIC") -> None:
    lf = get_client()
    if lf is None or not trace_id:
        return
    try:
        lf.create_score(trace_id=trace_id, name=name, value=value, comment=comment, data_type=data_type)
    except Exception:
        pass


def flush() -> None:
    lf = get_client()
    if lf is not None:
        try:
            lf.flush()
        except Exception:
            pass
