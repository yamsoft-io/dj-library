class DomainError(Exception):
    """Base class for errors that can be translated by inbound adapters."""


class NotFoundError(DomainError):
    pass


class ValidationError(DomainError):
    pass


class AdapterNotFoundError(DomainError):
    pass
