"""Custom exceptions for git-auto."""


class GitAutoException(Exception):
    """Base exception for git-auto."""

    pass


class ConfigurationError(GitAutoException):
    """Configuration related errors."""

    pass


class GitOperationError(GitAutoException):
    """Git operation failures."""

    pass


class LLMError(GitAutoException):
    """LLM generation failures."""

    pass


class ValidationError(GitAutoException):
    """Validation failures."""

    pass


class PRCreationError(GitAutoException):
    """Pull request creation failures."""

    pass
