"""
Заглушки для социальных сетей — Instagram, Facebook, ВКонтакте, Яндекс Дзен,
Telegram Channel, Twitter/X и других.

Каждая функция содержит каркас для будущей интеграции через официальные API.
Статус: "coming_soon" — отображаются в UI, но реальная отправка недоступна
       до добавления OAuth-токенов и реализации логики.
"""
import logging
from typing import Optional

logger = logging.getLogger(__name__)


# ──────────────────────────────────────────────────────────────────────────────
# ВКонтакте
# API: https://dev.vk.com/method/wall.post
# Требует: access_token (от имени пользователя или группы)
# ──────────────────────────────────────────────────────────────────────────────

def post_to_vk(
    access_token: str,
    owner_id: str,   # user_id или -group_id
    title: str,
    body: str,
    tags: list[str],
    image_urls: Optional[list[str]] = None,
) -> dict:
    """
    Публикует запись на стену ВКонтакте.
    TODO: реализовать через https://api.vk.com/method/wall.post
    """
    try:
        import requests as req

        text = f"**{title}**\n\n{body}"
        if tags:
            text += "\n\n" + " ".join(f"#{t}" for t in tags)

        params = {
            "access_token": access_token,
            "owner_id": owner_id,
            "message": text,
            "v": "5.199",
        }

        # Загрузка фото (если есть)
        # TODO: добавить загрузку attachments через VK Photos API

        resp = req.post("https://api.vk.com/method/wall.post", data=params, timeout=30)
        resp.raise_for_status()
        data = resp.json()

        if "error" in data:
            raise ValueError(data["error"].get("error_msg", "VK API error"))

        post_id = data["response"]["post_id"]
        url = f"https://vk.com/wall{owner_id}_{post_id}"
        logger.info(f"[VK] Опубликовано: {url}")
        return {"success": True, "url": url, "post_id": post_id}

    except Exception as e:
        logger.error(f"[VK] Ошибка: {e}")
        return {"success": False, "error": str(e)}


# ──────────────────────────────────────────────────────────────────────────────
# Яндекс Дзен (Дзен)
# API: https://dzen.ru/api/
# Требует: OAuth токен Яндекса
# ──────────────────────────────────────────────────────────────────────────────

def post_to_dzen(
    oauth_token: str,
    channel_id: str,
    title: str,
    body: str,
    tags: list[str],
    image_urls: Optional[list[str]] = None,
) -> dict:
    """
    Публикует статью в Яндекс Дзен.
    TODO: реализовать через Zen Publisher API
    """
    try:
        import requests as req

        headers = {
            "Authorization": f"OAuth {oauth_token}",
            "Content-Type": "application/json",
        }

        # Формируем ATOM/JSON контент для Дзен
        content_blocks = [
            {"type": "text", "text": body}
        ]
        if image_urls:
            for img in image_urls:
                content_blocks.insert(0, {"type": "image", "image": {"url": img}})

        payload = {
            "channel_id": channel_id,
            "title": title,
            "content": content_blocks,
            "tags": tags,
        }

        # Примерный эндпоинт (уточнить по документации)
        resp = req.post(
            "https://api.dzen.ru/v1/articles",
            json=payload,
            headers=headers,
            timeout=30,
        )
        resp.raise_for_status()
        data = resp.json()

        url = data.get("url", "https://dzen.ru")
        logger.info(f"[Dzen] Опубликовано: {url}")
        return {"success": True, "url": url}

    except Exception as e:
        logger.error(f"[Dzen] Ошибка: {e}")
        return {"success": False, "error": str(e)}


# ──────────────────────────────────────────────────────────────────────────────
# Facebook / Meta
# API: https://developers.facebook.com/docs/pages/publishing/
# Требует: Page Access Token
# ──────────────────────────────────────────────────────────────────────────────

def post_to_facebook(
    page_access_token: str,
    page_id: str,
    title: str,
    body: str,
    tags: list[str],
    image_urls: Optional[list[str]] = None,
) -> dict:
    """
    Публикует пост на страницу Facebook.
    TODO: реализовать загрузку фото через /photos endpoint если нужны картинки
    """
    try:
        import requests as req

        message = f"{title}\n\n{body}"
        if tags:
            message += "\n\n" + " ".join(f"#{t}" for t in tags)

        if image_urls:
            # Публикуем с картинкой (первой)
            resp = req.post(
                f"https://graph.facebook.com/v19.0/{page_id}/photos",
                data={
                    "url": image_urls[0],
                    "caption": message,
                    "access_token": page_access_token,
                },
                timeout=30,
            )
        else:
            resp = req.post(
                f"https://graph.facebook.com/v19.0/{page_id}/feed",
                data={
                    "message": message,
                    "access_token": page_access_token,
                },
                timeout=30,
            )

        resp.raise_for_status()
        data = resp.json()

        if "error" in data:
            raise ValueError(data["error"].get("message", "FB API error"))

        post_id = data.get("id", "")
        url = f"https://www.facebook.com/{post_id}" if post_id else "https://www.facebook.com"
        logger.info(f"[Facebook] Опубликовано: {url}")
        return {"success": True, "url": url, "post_id": post_id}

    except Exception as e:
        logger.error(f"[Facebook] Ошибка: {e}")
        return {"success": False, "error": str(e)}


# ──────────────────────────────────────────────────────────────────────────────
# Instagram (через Meta Graph API)
# Требует: Instagram Business Account + Facebook Page Access Token
# ──────────────────────────────────────────────────────────────────────────────

def post_to_instagram(
    access_token: str,
    ig_user_id: str,
    title: str,
    body: str,
    tags: list[str],
    image_urls: Optional[list[str]] = None,
) -> dict:
    """
    Публикует пост в Instagram через Meta Graph API (Business/Creator аккаунт).
    Требуется хотя бы одно изображение для поста.
    """
    try:
        import requests as req

        caption = f"{title}\n\n{body}"
        if tags:
            caption += "\n\n" + " ".join(f"#{t}" for t in tags)

        if not image_urls:
            return {"success": False, "error": "Instagram требует хотя бы одно изображение"}

        # Шаг 1: Создаём media container
        media_resp = req.post(
            f"https://graph.facebook.com/v19.0/{ig_user_id}/media",
            data={
                "image_url": image_urls[0],
                "caption": caption,
                "access_token": access_token,
            },
            timeout=30,
        )
        media_resp.raise_for_status()
        media_data = media_resp.json()

        if "error" in media_data:
            raise ValueError(media_data["error"].get("message", "IG API error"))

        creation_id = media_data["id"]

        # Шаг 2: Публикуем container
        publish_resp = req.post(
            f"https://graph.facebook.com/v19.0/{ig_user_id}/media_publish",
            data={
                "creation_id": creation_id,
                "access_token": access_token,
            },
            timeout=30,
        )
        publish_resp.raise_for_status()
        pub_data = publish_resp.json()

        if "error" in pub_data:
            raise ValueError(pub_data["error"].get("message", "IG publish error"))

        media_id = pub_data.get("id", "")
        url = f"https://www.instagram.com/p/{media_id}/"
        logger.info(f"[Instagram] Опубликовано: {url}")
        return {"success": True, "url": url, "media_id": media_id}

    except Exception as e:
        logger.error(f"[Instagram] Ошибка: {e}")
        return {"success": False, "error": str(e)}


# ──────────────────────────────────────────────────────────────────────────────
# Telegram Channel
# Требует: Bot Token + Channel ID/username
# ──────────────────────────────────────────────────────────────────────────────

def post_to_telegram(
    bot_token: str,
    channel_id: str,   # например "@mychannel" или "-100xxxxxxxxxx"
    title: str,
    body: str,
    tags: list[str],
    image_urls: Optional[list[str]] = None,
) -> dict:
    """
    Публикует сообщение в Telegram-канал через Bot API.
    """
    try:
        import requests as req

        text = f"<b>{title}</b>\n\n{body}"
        if tags:
            text += "\n\n" + " ".join(f"#{t}" for t in tags)

        base_url = f"https://api.telegram.org/bot{bot_token}"

        if image_urls:
            resp = req.post(
                f"{base_url}/sendPhoto",
                data={
                    "chat_id": channel_id,
                    "photo": image_urls[0],
                    "caption": text[:1024],
                    "parse_mode": "HTML",
                },
                timeout=30,
            )
        else:
            resp = req.post(
                f"{base_url}/sendMessage",
                data={
                    "chat_id": channel_id,
                    "text": text[:4096],
                    "parse_mode": "HTML",
                },
                timeout=30,
            )

        resp.raise_for_status()
        data = resp.json()

        if not data.get("ok"):
            raise ValueError(data.get("description", "Telegram API error"))

        msg_id = data["result"]["message_id"]
        channel_clean = channel_id.lstrip("@")
        url = f"https://t.me/{channel_clean}/{msg_id}"
        logger.info(f"[Telegram] Опубликовано: {url}")
        return {"success": True, "url": url, "message_id": msg_id}

    except Exception as e:
        logger.error(f"[Telegram] Ошибка: {e}")
        return {"success": False, "error": str(e)}


# ──────────────────────────────────────────────────────────────────────────────
# Twitter / X
# API v2: https://developer.twitter.com/en/docs/twitter-api
# Требует: Bearer Token + OAuth 2.0 PKCE
# ──────────────────────────────────────────────────────────────────────────────

def post_to_twitter(
    bearer_token: str,
    title: str,
    body: str,
    tags: list[str],
    image_urls: Optional[list[str]] = None,
) -> dict:
    """
    Публикует твит через Twitter API v2.
    TODO: добавить загрузку медиа через v1.1 media/upload
    """
    try:
        import requests as req

        text = f"{title}\n\n{body}"
        hashtags = " ".join(f"#{t}" for t in tags)
        full_text = f"{text}\n\n{hashtags}"[:280]

        headers = {
            "Authorization": f"Bearer {bearer_token}",
            "Content-Type": "application/json",
        }

        payload = {"text": full_text}

        resp = req.post(
            "https://api.twitter.com/2/tweets",
            json=payload,
            headers=headers,
            timeout=30,
        )
        resp.raise_for_status()
        data = resp.json()

        if "errors" in data:
            raise ValueError(str(data["errors"]))

        tweet_id = data["data"]["id"]
        url = f"https://twitter.com/i/web/status/{tweet_id}"
        logger.info(f"[Twitter] Опубликовано: {url}")
        return {"success": True, "url": url, "tweet_id": tweet_id}

    except Exception as e:
        logger.error(f"[Twitter] Ошибка: {e}")
        return {"success": False, "error": str(e)}
