"""Domain exceptions mapped to HTTP responses by the API layer."""


class VoiceGuardError(Exception):
    """Base class for expected application errors."""

    status_code = 400

    def __init__(self, message: str, *, code: str = "bad_request") -> None:
        super().__init__(message)
        self.message = message
        self.code = code


class NotFoundError(VoiceGuardError):
    status_code = 404

    def __init__(self, message: str = "Resource not found") -> None:
        super().__init__(message, code="not_found")


class ConflictError(VoiceGuardError):
    status_code = 409

    def __init__(self, message: str, *, code: str = "conflict") -> None:
        super().__init__(message, code=code)


class PayloadTooLargeError(VoiceGuardError):
    status_code = 413

    def __init__(self, message: str = "Request payload exceeds the configured limit") -> None:
        super().__init__(message, code="payload_too_large")


class ServiceUnavailableError(VoiceGuardError):
    status_code = 503

    def __init__(self, message: str = "The service is not ready to evaluate transcripts") -> None:
        super().__init__(message, code="service_unavailable")
