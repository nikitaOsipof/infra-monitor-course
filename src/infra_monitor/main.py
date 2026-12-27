import argparse
import asyncio
from pathlib import Path
import signal
from infra_monitor.alerting import AlertManager
from infra_monitor.config_loader import load_valid_targets
from infra_monitor.db import create_engine_and_session, get_recent_failures, init_db
from infra_monitor.logger import setup_logging
from infra_monitor.models import AppSettings
from infra_monitor.runner import run_scheduler

def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Infra Monitor")
    p.add_argument("--config", type=Path, default=Path("configs/targets.yaml"))
    p.add_argument("--tag", type=str, default=None)
    p.add_argument("--once", action="store_true")
    p.add_argument("--failures", type=int, default=None)
    return p.parse_args()

async def async_main() -> None:
    settings = AppSettings()
    logger = setup_logging(settings.log_level)
    args = parse_args()
    engine, session_factory = create_engine_and_session(settings.database_url)
    try:
        await init_db(engine)
        if args.failures is not None:
            for rec in await get_recent_failures(session_factory, limit=args.failures):
                logger.warning("[%s] %s — %s", rec.checked_at, rec.target_name, rec.details)
            return
        targets = load_valid_targets(args.config, tag=args.tag)
        if not targets:
            return
        stop_event = asyncio.Event()
        loop = asyncio.get_running_loop()
        for sig in (signal.SIGINT, signal.SIGTERM):
            try:
                loop.add_signal_handler(sig, stop_event.set)
            except NotImplementedError:
                pass
        am = AlertManager(settings.webhook_url, settings.failure_threshold)
        await run_scheduler(targets, settings.check_interval_sec, settings.max_concurrency, stop_event, session_factory, am, once=args.once)
    finally:
        await engine.dispose()

def main() -> None:
    try:
        asyncio.run(async_main())
    except KeyboardInterrupt:
        pass

if __name__ == "__main__":
    main()
