import logging
import httpx
from infra_monitor.models import CheckResult

logger = logging.getLogger(__name__)

class AlertManager:
    def __init__(self, webhook_url: str | None, failure_threshold: int = 3) -> None:
        self.webhook_url = webhook_url
        self.failure_threshold = failure_threshold
        self._consecutive_failures: dict[str, int] = {}
        self._active_alerts: set[str] = set()

    def evaluate(self, result: CheckResult) -> str | None:
        # TODO 1: Реализуйте подсчет сбоев и возврат [FIRING] / [RECOVERY]
        pass

    async def process_results(self, results: list[CheckResult], client: httpx.AsyncClient) -> list[str]:
        # TODO 2: Отправьте POST-запрос на self.webhook_url при наличии сообщения
        return []
