"""Worker do gateway (ADR-0003): laço curto que processa a fila de cobranças.

Só orquestra e registra; as regras ficam em PaymentProcessingService. A cada volta grava o heartbeat
usado pelo healthcheck do compose.
"""

import logging
import signal
import time
from pathlib import Path
from types import FrameType

from app.config import get_settings
from app.db import SessionLocal
from app.payments.gateway import SimulatedGateway
from app.services.payment_processing_service import PaymentProcessingService

POLL_INTERVAL_SECONDS = 0.2
HEARTBEAT_FILE = Path("/tmp/worker-heartbeat")  # lido pelo healthcheck do docker-compose.yml

log = logging.getLogger("catraca.worker")


class _Stop:
    requested = False

    def __call__(self, signum: int, frame: FrameType | None) -> None:
        log.info("sinal %s recebido; encerrando após a volta atual", signum)
        self.requested = True


def run_once(gateway: SimulatedGateway) -> None:
    with SessionLocal() as db:
        scheduled, applied = PaymentProcessingService(db, gateway).process()
    for s in scheduled:
        log.info(
            "cobrança %s agendada: ingresso=%s resultado=%s resposta_em=%s",
            s.charge_id,
            s.ticket_id,
            s.outcome,
            s.respond_at.isoformat(),
        )
    for a in applied:
        log.info("cobrança %s %s: ingresso=%s resultado=%s", a.charge_id, a.status, a.ticket_id, a.outcome)


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    stop = _Stop()
    signal.signal(signal.SIGTERM, stop)
    signal.signal(signal.SIGINT, stop)
    gateway = SimulatedGateway()
    log.info(
        "worker no ar (varredura %.1f s, GATEWAY_DELAY_SCALE=%s)",
        POLL_INTERVAL_SECONDS,
        get_settings().gateway_delay_scale,
    )
    while not stop.requested:
        started = time.monotonic()
        try:
            run_once(gateway)
            HEARTBEAT_FILE.touch()
        except Exception:
            # Falha transitória (ex.: banco reiniciando): registra e tenta de novo na próxima volta.
            log.exception("erro ao processar a fila de cobranças")
        time.sleep(max(0.0, POLL_INTERVAL_SECONDS - (time.monotonic() - started)))
    log.info("worker encerrado")


if __name__ == "__main__":
    main()
