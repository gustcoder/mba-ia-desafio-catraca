class DomainError(Exception):
    """Erro de regra de negócio, traduzido para HTTP pelo handler global."""

    status_code = 400

    def __init__(self, code: str, status_code: int | None = None) -> None:
        super().__init__(code)
        self.code = code
        if status_code is not None:
            self.status_code = status_code


class NotFound(DomainError):
    status_code = 404


class Conflict(DomainError):
    status_code = 409


class Unauthorized(DomainError):
    status_code = 401


class Forbidden(DomainError):
    status_code = 403


class InvalidRequest(DomainError):
    status_code = 422

    def __init__(self, code: str = "invalid_request") -> None:
        super().__init__(code)
