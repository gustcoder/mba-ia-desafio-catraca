from typing import Annotated

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, StringConstraints
from pydantic.alias_generators import to_camel

from app.api.validators import Email

Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)]
Venue = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]


class CamelModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)


# --- contas ----------------------------------------------------------------------------------
class SignupIn(BaseModel):
    name: Name
    email: Email
    password: str = Field(min_length=6, max_length=128)


class LoginIn(BaseModel):
    email: str = Field(min_length=1, max_length=254)
    password: str = Field(min_length=1, max_length=128)


class UserOut(BaseModel):
    id: str
    name: str
    email: str
    role: str


# --- eventos ---------------------------------------------------------------------------------
class EventCreateIn(CamelModel):
    name: Name
    starts_at: AwareDatetime
    venue: Venue
    capacity: int = Field(ge=1)
    price_cents: int = Field(gt=0)


class EventUpdateIn(CamelModel):
    name: Name | None = None
    starts_at: AwareDatetime | None = None
    venue: Venue | None = None
    capacity: int | None = Field(default=None, ge=1)
    price_cents: int | None = Field(default=None, gt=0)


class OrganizerEventOut(CamelModel):
    id: str
    name: str
    starts_at: str
    venue: str
    capacity: int
    price_cents: int
    status: str
    occupied_seats: int
    available_seats: int


class PublicEventOut(CamelModel):
    id: str
    name: str
    starts_at: str
    venue: str
    price_cents: int
    available_seats: int


# --- compra ----------------------------------------------------------------------------------
class StorefrontPurchaseIn(CamelModel):
    card_number: str = Field(max_length=32)


class PurchaseOut(CamelModel):
    ticket_id: str
    code: str
    status: str


class HistoryEntryOut(CamelModel):
    type: str
    at: str | None


class MyTicketOut(CamelModel):
    ticket_id: str
    code: str
    status: str
    checked_in: bool
    event_id: str
    event_name: str
    starts_at: str
    price_cents: int
    card_last4: str | None
    history: list[HistoryEntryOut]


# --- API de parceiros (contrato fixo) --------------------------------------------------------
class PartnerEventOut(CamelModel):
    id: str
    name: str
    starts_at: str
    price_cents: int
    available_seats: int


class PartnerPurchaseIn(CamelModel):
    buyer_email: Email
    card_number: str  # formato (16 dígitos) validado no PurchaseService


class PartnerTicketOut(CamelModel):
    ticket_id: str
    code: str
    event_id: str
    status: str
    checked_in: bool


# --- operação do evento ------------------------------------------------------------------------
class CheckinIn(CamelModel):
    code: str = Field(max_length=64)


class CheckinOut(CamelModel):
    result: str
    message: str


class DashboardOut(CamelModel):
    confirmed: int
    pending: int
    check_ins: int
    available_seats: int
    revenue_cents: int
    refunded: int
