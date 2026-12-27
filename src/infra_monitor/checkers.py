from abc import ABC, abstractmethod
import asyncio
from datetime import datetime, timezone
import time
import httpx
from infra_monitor.models import CheckResult, TargetConfig

class BaseChecker(ABC):
    def __init__(self, target: TargetConfig) -> None:
        self.target = target
    @abstractmethod
    async def check(self) -> CheckResult:
        raise NotImplementedError

class HttpChecker(BaseChecker):
    def __init__(self, target: TargetConfig, client: httpx.AsyncClient) -> None:
        super().__init__(target)
        self.client = client
    async def check(self) -> CheckResult:
        t0 = time.perf_counter()
        now = datetime.now(timezone.utc)
        try:
            r = await self.client.get(self.target.host, timeout=self.target.timeout)
            ms = round((time.perf_counter() - t0) * 1000, 2)
            ok = r.status_code == self.target.expected_status
            return CheckResult(self.target.name, ok, ms, f"HTTP {r.status_code}", now)
        except httpx.TimeoutException:
            return CheckResult(self.target.name, False, round((time.perf_counter() - t0) * 1000, 2), "Таймаут HTTP", now)
        except httpx.RequestError as exc:
            return CheckResult(self.target.name, False, round((time.perf_counter() - t0) * 1000, 2), f"Ошибка HTTP: {exc}", now)

class TcpChecker(BaseChecker):
    async def check(self) -> CheckResult:
        now = datetime.now(timezone.utc)
        if self.target.port is None:
            return CheckResult(self.target.name, False, 0.0, "Не указан порт", now)
        t0 = time.perf_counter()
        try:
            conn = asyncio.open_connection(self.target.host, self.target.port)
            _, writer = await asyncio.wait_for(conn, timeout=self.target.timeout)
            writer.close()
            await writer.wait_closed()
            return CheckResult(self.target.name, True, round((time.perf_counter() - t0) * 1000, 2), f"TCP {self.target.host}:{self.target.port} OK", now)
        except (TimeoutError, OSError) as exc:
            return CheckResult(self.target.name, False, round((time.perf_counter() - t0) * 1000, 2), f"Ошибка TCP: {exc}", now)

def create_checker(target: TargetConfig, client: httpx.AsyncClient) -> BaseChecker:
    if target.type == "http":
        return HttpChecker(target, client=client)
    if target.type == "tcp":
        return TcpChecker(target)
    raise ValueError(f"Unknown type: {target.type}")
