from pathlib import Path
import yaml
from pydantic import ValidationError
from infra_monitor.models import TargetConfig

def load_valid_targets(config_path: Path, tag: str | None = None) -> list[TargetConfig]:
    if not config_path.exists():
        raise FileNotFoundError(f"Конфиг не найден: {config_path}")
    with config_path.open(encoding="utf-8") as f:
        raw = yaml.safe_load(f) or {}
    valid: list[TargetConfig] = []
    for item in raw.get("targets", []):
        try:
            t = TargetConfig(**item)
            if t.enabled and (tag is None or tag in t.tags):
                valid.append(t)
        except ValidationError as exc:
            print(f"[CONFIG ERROR] {item.get('name')}: {exc.errors()[0]['msg']}")
    return valid
