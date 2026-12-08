from typing import Annotated

from email_validator import EmailNotValidError, validate_email
from pydantic import AfterValidator, StringConstraints


def _valid_email(value: str) -> str:
    # test_environment=True aceita domínios reservados como .test (usados pela seed);
    # sem consulta de DNS: o produto não envia e-mail.
    try:
        return validate_email(value, check_deliverability=False, test_environment=True).normalized
    except EmailNotValidError as exc:
        raise ValueError("invalid email") from exc


Email = Annotated[str, StringConstraints(strip_whitespace=True, max_length=254), AfterValidator(_valid_email)]
