"""Persistent simulation store: Redis when available, else JSON file + memory."""
from __future__ import annotations

import json
import logging
import threading
from pathlib import Path
from typing import Any, Dict, Optional

from backend.config import settings

logger = logging.getLogger(__name__)

_REDIS_PREFIX = "ml:simulator:"
_memory: Dict[str, Dict[str, Any]] = {}
_lock = threading.Lock()
_redis_client = None
_redis_tried = False


def _file_path() -> Path:
    path = Path(settings.RESULTS_DIR) / "simulator_store.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    return path


def _get_redis():
    global _redis_client, _redis_tried
    if _redis_tried:
        return _redis_client
    _redis_tried = True
    try:
        import redis

        kwargs = {
            "host": settings.REDIS_HOST,
            "port": settings.REDIS_PORT,
            "db": settings.REDIS_DB,
            "decode_responses": True,
            "socket_connect_timeout": 0.5,
        }
        if settings.REDIS_PASSWORD:
            kwargs["password"] = settings.REDIS_PASSWORD
        client = redis.Redis(**kwargs)
        client.ping()
        _redis_client = client
        logger.info("Simulator store using Redis at %s:%s", settings.REDIS_HOST, settings.REDIS_PORT)
    except Exception as exc:
        logger.info("Simulator store Redis unavailable (%s) — using file/memory", exc)
        _redis_client = None
    return _redis_client


def _load_file() -> Dict[str, Dict[str, Any]]:
    path = _file_path()
    if not path.exists():
        return {}
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
        return raw if isinstance(raw, dict) else {}
    except Exception:
        return {}


def _save_file(store: Dict[str, Dict[str, Any]]) -> None:
    try:
        _file_path().write_text(json.dumps(store), encoding="utf-8")
    except Exception as exc:
        logger.warning("Failed to persist simulator store: %s", exc)


def get_item(item_id: str) -> Optional[Dict[str, Any]]:
    client = _get_redis()
    if client is not None:
        try:
            raw = client.get(f"{_REDIS_PREFIX}{item_id}")
            if raw:
                return json.loads(raw)
        except Exception as exc:
            logger.debug("Redis get failed: %s", exc)

    with _lock:
        if item_id in _memory:
            return _memory[item_id]
        file_store = _load_file()
        item = file_store.get(item_id)
        if item:
            _memory[item_id] = item
        return item


def set_item(item_id: str, value: Dict[str, Any]) -> None:
    client = _get_redis()
    if client is not None:
        try:
            client.set(f"{_REDIS_PREFIX}{item_id}", json.dumps(value))
        except Exception as exc:
            logger.debug("Redis set failed: %s", exc)

    with _lock:
        _memory[item_id] = value
        file_store = _load_file()
        file_store[item_id] = value
        _save_file(file_store)


def delete_item(item_id: str) -> bool:
    existed = False
    client = _get_redis()
    if client is not None:
        try:
            existed = bool(client.delete(f"{_REDIS_PREFIX}{item_id}"))
        except Exception as exc:
            logger.debug("Redis delete failed: %s", exc)

    with _lock:
        if item_id in _memory:
            del _memory[item_id]
            existed = True
        file_store = _load_file()
        if item_id in file_store:
            del file_store[item_id]
            _save_file(file_store)
            existed = True
    return existed


def list_by_kind(kind: str) -> list:
    client = _get_redis()
    if client is not None:
        try:
            keys = list(client.scan_iter(match=f"{_REDIS_PREFIX}*", count=200))
            items = []
            for key in keys:
                raw = client.get(key)
                if not raw:
                    continue
                item = json.loads(raw)
                if item.get("kind") == kind:
                    items.append(item)
            if items:
                return items
        except Exception as exc:
            logger.debug("Redis list failed: %s", exc)

    with _lock:
        file_store = _load_file()
        merged = {**file_store, **_memory}
        return [v for v in merged.values() if v.get("kind") == kind]


def contains(item_id: str) -> bool:
    return get_item(item_id) is not None


def backend_label() -> str:
    return "redis" if _get_redis() is not None else "file"
