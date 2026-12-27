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
        name = result.target_name
        if not result.is_healthy:
            failures = self._consecutive_failures.get(name, 0) + 1
            self._consecutive_failures[name] = failures
            if failures >= self.failure_threshold and name not in self._active_alerts:
                self._active_alerts.add(name)
                return f"[FIRING] {name} недоступен ({failures} сбоев): {result.details}"
            return None
        self._consecutive_failures[name] = 0
        if name in self._active_alerts:
            self._active_alerts.remove(name)
            return f"[RECOVERY] {name} восстановлен: {result.details}"
        return None

    async def process_results(self, results: list[CheckResult], client: httpx.AsyncClient) -> list[str]:
        sent: list[str] = []
        for res in results:
            msg = self.evaluate(res)
            if msg is None:
                continue
            logger.warning("Алерт: %s", msg)
            sent.append(msg)
            if self.webhook_url:
                try:
                    r = await client.post(self.webhook_url, json={"text": msg}, timeout=5.0)
                    r.raise_for_status()
                except httpx.RequestError as exc:
                    logger.error("Ошибка отправки вебхука: %s", exc)
        return sent
