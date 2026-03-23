"""
SocialPost — мультиплатформенный сервис для постинга.
Запуск: uvicorn app:app --host 0.0.0.0 --port 8000 --reload
"""
import os
import json
import shutil
import logging
import secrets
import asyncio
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Optional

from fastapi import (
    FastAPI, HTTPException, Depends, UploadFile, File, Form,
    Request, status
)
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, HTMLResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from passlib.context import CryptContext
from jose import JWTError, jwt
import base64
import hashlib
import hmac

import database as db

# ─── Настройки ────────────────────────────────────────────────────────────────

SECRET_KEY = os.getenv("SECRET_KEY", secrets.token_hex(32))
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60 * 24 * 7  # 7 дней

# Ключ шифрования постинг-ключей (чистый Python, без внешних зависимостей)
_app_dir = Path(__file__).parent
_key_file = _app_dir / ".master.key"
try:
    if _key_file.exists():
        MASTER_KEY = _key_file.read_bytes()
    else:
        MASTER_KEY = secrets.token_bytes(32)
        _key_file.write_bytes(MASTER_KEY)
except Exception:
    # Fallback: derive from SECRET_KEY (works but doesn't persist across restarts)
    MASTER_KEY = hashlib.sha256(SECRET_KEY.encode()).digest()


def _derive_keystream(key: bytes, salt: bytes, length: int) -> bytes:
    """PBKDF2-derived keystream для XOR-шифрования (чистый Python)."""
    return hashlib.pbkdf2_hmac("sha256", key, salt, 100_000, dklen=length)


def encrypt_key(value: str) -> str:
    """Шифрует строку (постинг-ключ) — чистый Python, без внешних пакетов."""
    data = value.encode("utf-8")
    salt = secrets.token_bytes(32)
    keystream = _derive_keystream(MASTER_KEY, salt, len(data))
    encrypted = bytes(a ^ b for a, b in zip(data, keystream))
    return base64.urlsafe_b64encode(salt + encrypted).decode()


def decrypt_key(token: str) -> str:
    """Расшифровывает строку."""
    raw = base64.urlsafe_b64decode(token.encode())
    salt, encrypted = raw[:32], raw[32:]
    keystream = _derive_keystream(MASTER_KEY, salt, len(encrypted))
    return bytes(a ^ b for a, b in zip(encrypted, keystream)).decode("utf-8")


UPLOAD_DIR = Path(__file__).parent / "static" / "uploads"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
logger = logging.getLogger(__name__)

pwd_context = CryptContext(schemes=["pbkdf2_sha256"], deprecated="auto")

# ─── FastAPI app ───────────────────────────────────────────────────────────────

app = FastAPI(title="SocialPost", description="Мультиплатформенный постинг", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Статика
STATIC_DIR = Path(__file__).parent / "static"
app.mount("/uploads", StaticFiles(directory=str(UPLOAD_DIR)), name="uploads")

db.init_db()

# ─── Вспомогательные функции ──────────────────────────────────────────────────

def hash_password(password: str) -> str:
    return pwd_context.hash(password)

def verify_password(plain: str, hashed: str) -> bool:
    return pwd_context.verify(plain, hashed)

def create_access_token(data: dict, expires_delta: timedelta | None = None) -> str:
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + (expires_delta or timedelta(minutes=15))
    to_encode["exp"] = expire
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)


# ─── Auth dependency ──────────────────────────────────────────────────────────

async def get_current_user(request: Request) -> dict:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Не авторизован",
        headers={"WWW-Authenticate": "Bearer"},
    )
    auth_header = request.headers.get("Authorization", "")
    if not auth_header.startswith("Bearer "):
        raise credentials_exception
    token = auth_header[7:]
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id: str = payload.get("sub")
        if user_id is None:
            raise credentials_exception
    except JWTError:
        raise credentials_exception
    user = db.get_user_by_id(int(user_id))
    if user is None:
        raise credentials_exception
    return user

# ─── Pydantic schemas ─────────────────────────────────────────────────────────

class RegisterRequest(BaseModel):
    username: str
    password: str
    email: Optional[str] = None

class LoginRequest(BaseModel):
    username: str
    password: str

class PlatformKeyRequest(BaseModel):
    platform: str
    account_name: str
    posting_key: Optional[str] = None
    access_token: Optional[str] = None
    extra_data: Optional[dict] = None

class PublishRequest(BaseModel):
    title: str
    body: str
    tags: list[str] = []
    platforms: list[str] = []
    image_filenames: list[str] = []

# ─── Routes: Auth ─────────────────────────────────────────────────────────────

@app.post("/api/register")
async def register(req: RegisterRequest):
    if len(req.username) < 3:
        raise HTTPException(400, "Имя пользователя должно быть не менее 3 символов")
    if len(req.password) < 6:
        raise HTTPException(400, "Пароль должен быть не менее 6 символов")
    existing = db.get_user_by_username(req.username)
    if existing:
        raise HTTPException(400, "Пользователь уже существует")
    user_id = db.create_user(req.username, hash_password(req.password), req.email)
    token = create_access_token({"sub": str(user_id)},
                                expires_delta=timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES))
    return {"access_token": token, "token_type": "bearer", "username": req.username}


@app.post("/api/login")
async def login(req: LoginRequest):
    user = db.get_user_by_username(req.username)
    if not user or not verify_password(req.password, user["password_hash"]):
        raise HTTPException(401, "Неверный логин или пароль")
    token = create_access_token({"sub": str(user["id"])},
                                expires_delta=timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES))
    return {"access_token": token, "token_type": "bearer", "username": user["username"]}


@app.get("/api/me")
async def me(current_user: dict = Depends(get_current_user)):
    return {"id": current_user["id"], "username": current_user["username"],
            "email": current_user.get("email")}

# ─── Routes: Platform Keys ────────────────────────────────────────────────────

PLATFORM_INFO = {
    "hive": {"name": "Hive", "icon": "🐝", "type": "blockchain", "url": "https://hive.blog"},
    "steem": {"name": "Steemit", "icon": "🚀", "type": "blockchain", "url": "https://steemit.com"},
    "golos": {"name": "Golos", "icon": "🗣️", "type": "blockchain", "url": "https://golos.id"},
    "vk": {"name": "ВКонтакте", "icon": "💙", "type": "social", "url": "https://vk.com"},
    "facebook": {"name": "Facebook", "icon": "👍", "type": "social", "url": "https://facebook.com"},
    "instagram": {"name": "Instagram", "icon": "📷", "type": "social", "url": "https://instagram.com"},
    "telegram": {"name": "Telegram", "icon": "✈️", "type": "social", "url": "https://telegram.org"},
    "twitter": {"name": "Twitter / X", "icon": "🐦", "type": "social", "url": "https://twitter.com"},
    "dzen": {"name": "Яндекс Дзен", "icon": "🔵", "type": "social", "url": "https://dzen.ru"},
}


@app.get("/api/platforms")
async def list_platforms():
    """Список всех поддерживаемых платформ."""
    return PLATFORM_INFO


@app.get("/api/keys")
async def get_keys(current_user: dict = Depends(get_current_user)):
    """Ключи пользователя — без секретных значений."""
    keys = db.get_platform_keys(current_user["id"])
    result = []
    for k in keys:
        info = PLATFORM_INFO.get(k["platform"], {})
        result.append({
            "platform": k["platform"],
            "name": info.get("name", k["platform"]),
            "icon": info.get("icon", "🔑"),
            "account_name": k["account_name"],
            "has_posting_key": bool(k.get("posting_key_encrypted")),
            "has_access_token": bool(k.get("access_token_encrypted")),
            "is_active": k["is_active"],
        })
    return result


@app.post("/api/keys")
async def save_key(req: PlatformKeyRequest, current_user: dict = Depends(get_current_user)):
    """Сохранить / обновить ключ платформы."""
    if req.platform not in PLATFORM_INFO:
        raise HTTPException(400, f"Неизвестная платформа: {req.platform}")
    enc_posting = encrypt_key(req.posting_key) if req.posting_key else None
    enc_token = encrypt_key(req.access_token) if req.access_token else None
    extra = json.dumps(req.extra_data) if req.extra_data else None
    db.upsert_platform_key(
        current_user["id"], req.platform, req.account_name,
        enc_posting, enc_token, extra
    )
    return {"success": True, "message": f"Ключ для {req.platform} сохранён"}


@app.delete("/api/keys/{platform}")
async def delete_key(platform: str, current_user: dict = Depends(get_current_user)):
    db.delete_platform_key(current_user["id"], platform)
    return {"success": True}

# ─── Routes: Image Upload ─────────────────────────────────────────────────────

@app.post("/api/upload")
async def upload_image(
    file: UploadFile = File(...),
    current_user: dict = Depends(get_current_user)
):
    """Загружает изображение и возвращает URL для использования в посте."""
    allowed = {"image/jpeg", "image/png", "image/gif", "image/webp"}
    if file.content_type not in allowed:
        raise HTTPException(400, "Допустимые форматы: JPEG, PNG, GIF, WEBP")

    ext = file.filename.rsplit(".", 1)[-1].lower()
    filename = f"{secrets.token_hex(16)}.{ext}"
    dest = UPLOAD_DIR / filename

    with open(dest, "wb") as f:
        shutil.copyfileobj(file.file, f)

    return {"filename": filename, "url": f"/uploads/{filename}"}

# ─── Routes: Publish ──────────────────────────────────────────────────────────

def _post_to_platform(platform: str, platform_key: dict, title: str, body: str,
                       tags: list, image_urls: list) -> dict:
    """Синхронная функция постинга — вызывается в executor."""
    try:
        posting_key = decrypt_key(platform_key["posting_key_encrypted"]) \
            if platform_key.get("posting_key_encrypted") else None
        access_token = decrypt_key(platform_key["access_token_encrypted"]) \
            if platform_key.get("access_token_encrypted") else None
        account_name = platform_key["account_name"]
        extra = json.loads(platform_key["extra_data"]) if platform_key.get("extra_data") else {}

        if platform == "hive":
            from platforms.hive import post_to_hive
            return post_to_hive(account_name, posting_key, title, body, tags, image_urls)

        elif platform == "steem":
            from platforms.steem import post_to_steem
            return post_to_steem(account_name, posting_key, title, body, tags, image_urls)

        elif platform == "golos":
            from platforms.golos import post_to_golos
            return post_to_golos(account_name, posting_key, title, body, tags, image_urls)

        elif platform == "vk":
            from platforms.social_stubs import post_to_vk
            owner_id = extra.get("owner_id", account_name)
            return post_to_vk(access_token, owner_id, title, body, tags, image_urls)

        elif platform == "facebook":
            from platforms.social_stubs import post_to_facebook
            page_id = extra.get("page_id", account_name)
            return post_to_facebook(access_token, page_id, title, body, tags, image_urls)

        elif platform == "instagram":
            from platforms.social_stubs import post_to_instagram
            return post_to_instagram(access_token, account_name, title, body, tags, image_urls)

        elif platform == "telegram":
            from platforms.social_stubs import post_to_telegram
            channel_id = extra.get("channel_id", account_name)
            return post_to_telegram(posting_key or access_token, channel_id,
                                    title, body, tags, image_urls)

        elif platform == "twitter":
            from platforms.social_stubs import post_to_twitter
            return post_to_twitter(access_token, title, body, tags, image_urls)

        elif platform == "dzen":
            from platforms.social_stubs import post_to_dzen
            channel_id = extra.get("channel_id", account_name)
            return post_to_dzen(access_token, channel_id, title, body, tags, image_urls)

        else:
            return {"success": False, "error": f"Платформа {platform} не реализована"}

    except Exception as e:
        return {"success": False, "error": str(e)}


@app.post("/api/publish")
async def publish(
    req: PublishRequest,
    request: Request,
    current_user: dict = Depends(get_current_user),
):
    """
    Публикует пост сразу на несколько платформ.
    Возвращает результаты по каждой платформе.
    """
    if not req.title.strip():
        raise HTTPException(400, "Заголовок обязателен")
    if not req.body.strip():
        raise HTTPException(400, "Текст поста обязателен")
    if not req.platforms:
        raise HTTPException(400, "Выберите хотя бы одну платформу")

    # URL картинок для блокчейнов — как к вам зашли в браузере (localhost / 127.0.0.1 / LAN)
    base_url = str(request.base_url).rstrip("/")
    image_urls = [f"{base_url}/uploads/{fn}" for fn in req.image_filenames]

    # Создаём запись о посте
    post_id = db.create_post(
        user_id=current_user["id"],
        title=req.title,
        body=req.body,
        tags=json.dumps(req.tags, ensure_ascii=False),
        image_paths=json.dumps(req.image_filenames),
        platforms=json.dumps(req.platforms),
    )

    results = {}
    success_count = 0
    loop = asyncio.get_event_loop()

    for platform in req.platforms:
        platform_key = db.get_platform_key(current_user["id"], platform)
        if not platform_key:
            result = {"success": False, "error": "Ключ платформы не настроен в Личном кабинете"}
        else:
            result = await loop.run_in_executor(
                None, _post_to_platform,
                platform, platform_key, req.title, req.body, req.tags, image_urls
            )

        results[platform] = result
        db.add_post_result(
            post_id=post_id,
            platform=platform,
            status="success" if result.get("success") else "failed",
            result_url=result.get("url"),
            result_data=json.dumps(result),
            error_message=result.get("error"),
        )
        if result.get("success"):
            success_count += 1

    overall_status = "published" if success_count == len(req.platforms) \
        else ("partial" if success_count > 0 else "failed")
    db.update_post_status(post_id, overall_status)

    return {
        "post_id": post_id,
        "status": overall_status,
        "results": results,
        "success_count": success_count,
        "total": len(req.platforms),
    }

# ─── Routes: History ──────────────────────────────────────────────────────────

@app.get("/api/posts")
async def get_posts(current_user: dict = Depends(get_current_user)):
    posts = db.get_user_posts(current_user["id"])
    result = []
    for p in posts:
        results = db.get_post_results(p["id"])
        result.append({
            **p,
            "tags": json.loads(p.get("tags") or "[]"),
            "platforms": json.loads(p.get("platforms") or "[]"),
            "image_paths": json.loads(p.get("image_paths") or "[]"),
            "results": results,
        })
    return result


@app.get("/api/posts/{post_id}")
async def get_post(post_id: int, current_user: dict = Depends(get_current_user)):
    posts = db.get_user_posts(current_user["id"])
    post = next((p for p in posts if p["id"] == post_id), None)
    if not post:
        raise HTTPException(404, "Пост не найден")
    results = db.get_post_results(post_id)
    return {
        **post,
        "tags": json.loads(post.get("tags") or "[]"),
        "platforms": json.loads(post.get("platforms") or "[]"),
        "image_paths": json.loads(post.get("image_paths") or "[]"),
        "results": results,
    }

# ─── Serve Frontend ───────────────────────────────────────────────────────────

@app.get("/", response_class=HTMLResponse)
async def serve_frontend():
    html_path = STATIC_DIR / "index.html"
    if html_path.exists():
        return HTMLResponse(content=html_path.read_text(encoding="utf-8"))
    return HTMLResponse("<h1>SocialPost</h1><p>Frontend not found</p>")


@app.get("/{full_path:path}", response_class=HTMLResponse)
async def catch_all(full_path: str):
    html_path = STATIC_DIR / "index.html"
    if html_path.exists():
        return HTMLResponse(content=html_path.read_text(encoding="utf-8"))
    raise HTTPException(404)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app:app", host="0.0.0.0", port=8000, reload=True)
