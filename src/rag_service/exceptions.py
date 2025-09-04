"""Custom exceptions used across the package."""


class OutOfScopeError(Exception):
    pass


class RetrievalError(Exception):
    pass


class TimeoutExceeded(Exception):
    pass
