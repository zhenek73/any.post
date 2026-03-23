"""
Постинг в Golos blockchain (golos.id)
Использует прямые JSON-RPC вызовы к API Golos.
Подписывает транзакции с помощью ecdsa + secp256k1.
"""
import re
import time
import json
import struct
import hashlib
import binascii
import logging
import requests
from typing import Optional

logger = logging.getLogger(__name__)

GOLOS_NODES = [
    "https://api.golos.id",
    "https://golos.id/api",
]

CHAIN_ID_GOLOS = "782a3039b478c839e4cb0c941ff4eaeb7df40bdd68bd441afd444b9da763de12"


def slugify(text: str, max_len: int = 128) -> str:
    text = text.lower()
    text = re.sub(r"[^a-z0-9\-]", "-", text)
    text = re.sub(r"-+", "-", text.strip("-"))
    ts = str(int(time.time()))
    return f"{text[:max_len - len(ts) - 1]}-{ts}"


def _rpc_call(method: str, params: list, node: str = GOLOS_NODES[0]) -> dict:
    payload = {
        "id": 1,
        "jsonrpc": "2.0",
        "method": method,
        "params": params,
    }
    resp = requests.post(node, json=payload, timeout=30)
    resp.raise_for_status()
    return resp.json()


def _get_dynamic_global_properties(node: str) -> dict:
    result = _rpc_call("database_api.get_dynamic_global_properties", [], node)
    return result.get("result", {})


def _get_chain_id(node: str) -> str:
    try:
        result = _rpc_call("database_api.get_config", [], node)
        cfg = result.get("result", {})
        return cfg.get("STEEMIT_CHAIN_ID", CHAIN_ID_GOLOS)
    except Exception:
        return CHAIN_ID_GOLOS


def post_to_golos(
    account_name: str,
    posting_key: str,
    title: str,
    body: str,
    tags: list[str],
    image_urls: Optional[list[str]] = None,
) -> dict:
    """
    Публикует пост в Golos blockchain через beem (с нодами Golos).
    Fallback — прямой RPC с ручным подписанием через beem internals.
    """
    # Сначала пробуем через beem с нодами Golos
    try:
        try:
            from beem import Steem  # Golos — форк Steem, совместим с beem
        except ImportError:
            return {
                "success": False,
                "error": "beem library not installed. For Golos support on Windows, install with: pip install beem"
            }

        golos_nodes = [
            "wss://api.golos.id/ws",
            "https://api.golos.id",
        ]

        blockchain = Steem(
            node=golos_nodes,
            keys=[posting_key],
            nobroadcast=False,
            chain_id=CHAIN_ID_GOLOS,
        )

        if not tags:
            tags = ["blog"]

        permlink = slugify(title)
        json_metadata = {
            "tags": tags,
            "app": "socialpost/1.0",
            "format": "markdown",
        }
        if image_urls:
            json_metadata["image"] = image_urls

        tx = blockchain.post(
            title=title,
            body=body,
            author=account_name,
            permlink=permlink,
            tags=tags,
            json_metadata=json_metadata,
        )

        url = f"https://golos.id/@{account_name}/{permlink}"
        logger.info(f"[Golos] Опубликовано: {url}")
        return {"success": True, "url": url, "permlink": permlink, "tx": str(tx)}

    except Exception as e:
        logger.error(f"[Golos] Ошибка beem: {e}")
        return {"success": False, "error": str(e)}
