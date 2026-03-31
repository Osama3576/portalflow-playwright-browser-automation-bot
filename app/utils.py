from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any


def ensure_directories(paths: list[Path]) -> None:
    """Create directories if they do not exist."""
    for path in paths:
        path.mkdir(parents=True, exist_ok=True)



def setup_logger(log_path: Path) -> logging.Logger:
    """Configure and return the project logger."""
    logger = logging.getLogger('portalflow')
    logger.setLevel(logging.INFO)
    logger.handlers.clear()

    formatter = logging.Formatter('%(asctime)s | %(levelname)s | %(message)s', '%Y-%m-%d %H:%M:%S')

    file_handler = logging.FileHandler(log_path, encoding='utf-8')
    file_handler.setFormatter(formatter)

    stream_handler = logging.StreamHandler()
    stream_handler.setFormatter(formatter)

    logger.addHandler(file_handler)
    logger.addHandler(stream_handler)
    return logger



def write_json(path: Path, payload: Any) -> None:
    """Write JSON data with UTF-8 encoding."""
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding='utf-8')
