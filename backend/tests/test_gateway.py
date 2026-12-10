"""Tabela do gateway simulado: resultado e faixa de atraso por final de cartão (sem dormir)."""

import random

import pytest

from app.payments.gateway import GatewayDecision, PaymentGateway, SimulatedGateway


class EdgeRng(random.Random):
    """Sorteio forçado num dos limites da faixa."""

    def __init__(self, edge: str) -> None:
        super().__init__()
        self.edge = edge

    def uniform(self, a: float, b: float) -> float:
        return a if self.edge == "low" else b


CASES = [
    ("0001", "approved", 2.0, 4.5),
    ("0002", "declined", 2.0, 4.5),
    ("0003", "approved", 30.0, 40.0),
    ("0004", "declined", 30.0, 40.0),
    ("0009", "declined", 2.0, 4.5),
    ("1234", "declined", 2.0, 4.5),
]


@pytest.mark.parametrize(("last4", "outcome", "low", "high"), CASES)
def test_table_outcome_and_delay_edges(last4: str, outcome: str, low: float, high: float) -> None:
    assert SimulatedGateway(1.0, EdgeRng("low")).authorize(last4) == GatewayDecision(outcome, low)
    assert SimulatedGateway(1.0, EdgeRng("high")).authorize(last4) == GatewayDecision(outcome, high)


@pytest.mark.parametrize(("last4", "outcome", "low", "high"), CASES)
def test_random_delay_stays_in_range(last4: str, outcome: str, low: float, high: float) -> None:
    gateway = SimulatedGateway(1.0, random.Random(42))
    for _ in range(200):
        decision = gateway.authorize(last4)
        assert decision.outcome == outcome
        assert low <= decision.delay_seconds <= high


def test_fast_range_fits_five_seconds_with_worker_poll() -> None:
    worst = SimulatedGateway(1.0, EdgeRng("high")).authorize("0001").delay_seconds
    assert worst + 0.25 <= 5.0


def test_delay_scale_multiplies_delay() -> None:
    assert SimulatedGateway(0.01, EdgeRng("high")).authorize("0003").delay_seconds == pytest.approx(0.4)


def test_default_scale_comes_from_settings() -> None:
    # Os gates rodam com GATEWAY_DELAY_SCALE=0.01.
    assert SimulatedGateway().delay_scale == pytest.approx(0.01)


def test_simulated_gateway_satisfies_protocol() -> None:
    gateway: PaymentGateway = SimulatedGateway()
    assert isinstance(gateway.authorize("0001"), GatewayDecision)
