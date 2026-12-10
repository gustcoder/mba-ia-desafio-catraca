"""Integração com o gateway de pagamento (ADR-0003).

O modo padrão é o `SimulatedGateway`, que decide pelo final do cartão e não usa chave nenhuma.
"""

import random
from typing import Literal, NamedTuple, Protocol

from app.config import get_settings
from app.models.charge import OUTCOME_APPROVED, OUTCOME_DECLINED

Outcome = Literal["approved", "declined"]

# Faixas de atraso (segundos). A rápida fica dentro dos 2–5 s do gateway com folga para a varredura
# do worker, de modo que a confirmação de ponta a ponta saia em até 5 s.
FAST_DELAY = (2.0, 4.5)
SLOW_DELAY = (30.0, 40.0)

# Tabela do gateway simulado: final do cartão → (resultado, faixa de atraso).
SIMULATED_TABLE: dict[str, tuple[Outcome, tuple[float, float]]] = {
    "0001": (OUTCOME_APPROVED, FAST_DELAY),
    "0002": (OUTCOME_DECLINED, FAST_DELAY),
    "0003": (OUTCOME_APPROVED, SLOW_DELAY),
    "0004": (OUTCOME_DECLINED, SLOW_DELAY),
}
DEFAULT_RULE: tuple[Outcome, tuple[float, float]] = (OUTCOME_DECLINED, FAST_DELAY)


class GatewayDecision(NamedTuple):
    outcome: Outcome
    delay_seconds: float


class PaymentGateway(Protocol):
    def authorize(self, card_last4: str) -> GatewayDecision: ...


class SimulatedGateway:
    """Gateway simulado: resultado pela tabela de finais; atraso uniforme na faixa, vezes a escala."""

    def __init__(self, delay_scale: float | None = None, rng: random.Random | None = None) -> None:
        self.delay_scale = get_settings().gateway_delay_scale if delay_scale is None else delay_scale
        self.rng = rng or random.Random()

    def authorize(self, card_last4: str) -> GatewayDecision:
        outcome, (low, high) = SIMULATED_TABLE.get(card_last4, DEFAULT_RULE)
        return GatewayDecision(outcome, self.rng.uniform(low, high) * self.delay_scale)
