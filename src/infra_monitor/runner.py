import asyncio
import logging
import httpx
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker
from infra_monitor.alerting import AlertManager
from infra_monitor.checkers import create_checker
from infra_monitor.db import save_check_results
from infra_monitor.models import CheckResult, TargetConfig

logger = logging.getLogger(__name__)

async def _check_sem(target: TargetConfig, client: httpx.AsyncClient, sem: asyncio.Semaphore) -> CheckResult:
    async with sem:
        return await create_checker(target, client=client).check()

async def run_all_checks(targets: list[TargetConfig], max_concurrency: int = 10) -> list[CheckResult]:
    sem = asyncio.Semaphore(max_concurrency)
    async with httpx.AsyncClient(follow_redirects=True) as client:
        return list(await asyncio.gather(*[_check_sem(t, client, sem) for t in targets]))

async def run_scheduler(targets: list[TargetConfig], interval_sec: int, max_concurrency: int, stop_event: asyncio.Event, session_factory: async_sessionmaker[AsyncSession], alert_manager: AlertManager, once: bool = False) -> None:
    async with httpx.AsyncClient() as wh_client:
        while not stop_event.is_set():
            results = await run_all_checks(targets, max_concurrency=max_concurrency)
            for r in results:
                logger.info("[%s] %s — %s (%.2f ms)", "OK" if r.is_healthy else "FAIL", r.target_name, r.details, r.latency_ms)
            await save_check_results(session_factory, results)
            await alert_manager.process_results(results, wh_client)
            if once:
                break
            try:
                await asyncio.wait_for(stop_event.wait(), timeout=interval_sec)
            except TimeoutError:
                pass
