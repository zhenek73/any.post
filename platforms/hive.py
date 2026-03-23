"""
Постинг в Hive blockchain (hive.blog, peakd.com, ecency.com)
Использует библиотеку beem с нодами Hive.
"""
import re
import time
import json
import logging
from typing import Optional

logger = logging.getLogger(__name__)

HIVE_NODES = [
    "https://api.hive.blog",
    "https://api.hivekings.com",
    "https://anyx.io",
    "https://api.openhive.network",
]


def slugify(text: str, max_len: int = 128) -> str:
    """Превращает заголовок в permlink-совместимую строку."""
    text = text.lower()
    text = re.sub(r"[^a-z0-9\-а-яё ]", "", text)
    text = re.sub(r"[\s]+", "-", text.strip())
    text = re.sub(r"-+", "-", text)
    ts = str(int(time.time()))
    slug = f"{text[:max_len - len(ts) - 1]}-{ts}"
    return slug


def post_to_hive(
    account_name: str,
    posting_key: str,
    title: str,
    body: str,
    tags: list[str],
    image_urls: Optional[list[str]] = None,
) -> dict:
    """
    Публикует пост в Hive blockchain.
    Возвращает dict с ключами: success, url, permlink, error.
    """
    try:
        try:
            from beem import Hive
            from beem.account import Account
        except ImportError:
            return {
                "success": False,
                "error": "beem library not installed. For Hive support on Windows, install with: pip install beem"
            }

        hive = Hive(
            node=HIVE_NODES,
            keys=[posting_key],
            nobroadcast=False,
        )

        if not tags:
            tags = ["blog"]

        permlink = slugify(title)
        parent_permlink = tags[0]  # первый тег — категория

        json_metadata = {
            "tags": tags,
            "app": "socialpost/1.0",
            "format": "markdown",
        }
        if image_urls:
            json_metadata["image"] = image_urls

        account = Account(account_name, blockchain_instance=hive)
        tx = hive.post(
            title=title,
            body=body,
            author=account_name,
            permlink=permlink,
            tags=tags,
            json_metadata=json_metadata,
        )

        url = f"https://hive.blog/@{account_name}/{permlink}"
        logger.info(f"[Hive] Опубликовано: {url}")
        return {"success": True, "url": url, "permlink": permlink, "tx": str(tx)}

    except Exception as e:
        logger.error(f"[Hive] Ошибка: {e}")
        return {"success": False, "error": str(e)}
