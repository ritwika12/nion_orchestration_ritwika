"""Orchestration errors, including visibility violations."""


class NionOrchestrationError(Exception):
    """Base error for the Nion engine."""


class VisibilityViolationError(NionOrchestrationError):
    """Raised when a layer attempts to access a component outside its visibility rules."""


class UnknownAgentError(NionOrchestrationError):
    """Raised when a referenced agent is not registered."""


class L1AnalysisError(NionOrchestrationError):
    """Raised when L1 message analysis or LLM output parsing fails."""
