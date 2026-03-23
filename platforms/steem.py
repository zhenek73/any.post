"""
Постинг в Steem blockchain (steemit.com)
Использует библиотеку beem с нодами Steem.
"""
import re
import time
import logging
from typing import Optional

logger = logging.getLogger(__name__)

STEEM_NODES = [
    "https://api.steemit.com",
    "https://api.steem.house",
    "https://rpc.ecency.com",
]


def slugify(text: str, max_len: int = 128) -> str:
    text = text.lower()
    text = re.sub(r"[^a-z0-9\-а-яё ]", "", text)
    text = re.sub(r"[\s]+", "-", text.strip())
    text = re.sub(r"-+", "-", text)
    ts = str(int(time.time()))
    return f"{text[:max_len - len(ts) - 1]}-{ts}"


def post_to_steem(
    account_name: str,
    posting_key: str,
    title: str,
    body: str,
    tags: list[str],
    image_urls: Optional[list[str]] = None,
) -> dict:
    """
    Публикует пост в Steem blockchain.
    Возвращает dict с ключами: success, url, permlink, error.
    """
    try:
        try:
            from beem import Steem
        except ImportError:
            return {
                "success": False,
                "error": "beem library not installed. For Steem support on Windows, install with: pip install beem"
            }

        steem = Steem(
            node=STEEM_NODES,
            keys=[posting_key],
            nobroadcast=False,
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

        tx = steem.post(
            title=title,
            body=body,
            author=account_name,
            permlink=permlink,
            tags=tags,
            json_metadata=json_metadata,
        )

        url = f"https://steemit.com/@{account_name}/{permlink}"
        logger.info(f"[Steem] Опубликовано: {url}")
        return {"success": True, "url": url, "permlink": permlink, "tx": str(tx)}

    except Exception as e:
        logger.error(f"[Steem] Ошибка: {e}")
        return {"success": False, "error": str(e)}
