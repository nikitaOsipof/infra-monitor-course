import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path

def setup_logging(level_name: str = "INFO", log_file: Path | None = Path("logs/monitor.log")) -> logging.Logger:
    logger = logging.getLogger("infra_monitor")
    logger.setLevel(getattr(logging, level_name.upper(), logging.INFO))
    if logger.handlers:
        return logger
    fmt = logging.Formatter("%(asctime)s | %(levelname)-8s | %(name)s | %(message)s", "%Y-%m-%d %H:%M:%S")
    ch = logging.StreamHandler()
    ch.setFormatter(fmt)
    logger.addHandler(ch)
    if log_file:
        log_file.parent.mkdir(parents=True, exist_ok=True)
        fh = RotatingFileHandler(log_file, maxBytes=1_048_576, backupCount=3, encoding="utf-8")
        fh.setFormatter(fmt)
        logger.addHandler(fh)
    return logger
