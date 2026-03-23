# SocialPost 🌐

Мультиплатформенный сервис для одновременной публикации контента в блокчейн и социальные сети.

## Возможности

### Поддерживаемые платформы

**Блокчейн:**
- 🐝 **Hive** (hive.blog, peakd.com, ecency.com)
- 🚀 **Steemit** (steemit.com)
- 🗣️ **Golos** (golos.id)

**Социальные сети:**
- 💙 ВКонтакте
- 👍 Facebook
- 📷 Instagram
- ✈️ Telegram (канал через Bot API)
- 🐦 Twitter / X
- 🔵 Яндекс Дзен
- (и другие готовы к подключению)

### Основной функционал

- ✅ Единый веб-интерфейс для всех платформ
- ✅ Одновременная публикация на несколько платформ одной кнопкой
- ✅ Поддержка Markdown с превью
- ✅ Загрузка изображений (drag & drop)
- ✅ Система тегов
- ✅ История постов со статусами
- ✅ Личный кабинет для управления ключами
- ✅ Шифрование приватных ключей (Fernet AES-128)
- ✅ JWT аутентификация
- ✅ Отзывчивый дизайн

## Быстрый старт

### Требования

- Python 3.10+
- pip

### Установка и запуск

**Windows:**
```bash
start.bat
```

**Linux / macOS:**
```bash
bash start.sh
```

Приложение откроется на **http://localhost:8000**

## Первое использование

1. **Регистрация** → создайте аккаунт
2. **Личный кабинет** (ключи) → добавьте ключи для платформ:
   - Для Hive/Steemit/Golos: введите **Posting Key**
   - Для соцсетей: получите **Access Token** в настройках разработчика
3. **Написать пост** → заполните форму, выберите платформы
4. **Опубликовать** → пост отправится на все выбранные платформы

## Получение ключей доступа

### Hive / Steemit / Golos
1. Зайдите в wallet вашего аккаунта
2. Перейдите в "Permissions" или "Разрешения"
3. Скопируйте **Posting Key** (приватный ключ для постинга)
4. ⚠️ **ВНИМАНИЕ:** Никогда не входите с Owner Key или Master Password!

### ВКонтакте
1. Перейдите https://vk.com/dev → My Apps → Create App
2. Получите **Access Token**
3. В приложении укажите ID сообщества (напр. `-123456`)

### Facebook / Instagram
1. Перейдите https://developers.facebook.com/
2. Создайте приложение → выберите Graph API
3. Получите **Page Access Token**
4. Для Instagram: используйте Instagram Business Account

### Telegram
1. Напишите @BotFather в Telegram
2. Создайте бота (`/newbot`)
3. Скопируйте **Bot Token**
4. Добавьте бота в ваш канал как администратора

### Twitter / X
1. Перейдите https://developer.twitter.com/
2. Создайте приложение
3. Получите **Bearer Token** (API v2)

### Яндекс Дзен
1. Перейдите https://dzen.ru/studio
2. Откройте интеграции
3. Получите токен для Publisher API

## Структура проекта

```
.
├── app.py                  # FastAPI приложение (основной сервер)
├── database.py             # SQLite операции
├── platforms/
│   ├── hive.py            # Постинг в Hive
│   ├── steem.py           # Постинг в Steemit
│   ├── golos.py           # Постинг в Golos
│   └── social_stubs.py    # Заглушки соцсетей
├── static/
│   ├── index.html         # Единая SPA (One Page App)
│   └── uploads/           # Загруженные изображения
├── start.sh               # Запуск на Linux/Mac
├── start.bat              # Запуск на Windows
└── requirements.txt       # Python зависимости
```

## Технический стек

- **Backend:** Python 3.10+ + FastAPI + Uvicorn
- **Database:** SQLite3
- **Frontend:** Bootstrap 5 + Vanilla JavaScript (SPA)
- **Blockchain:** beem (Hive/Steem/Golos)
- **Crypto:** Fernet (AES-128) для шифрования ключей
- **Auth:** JWT (действует 7 дней)

## API Endpoints

```
POST   /api/register                    # Регистрация
POST   /api/login                       # Вход
GET    /api/me                          # Профиль пользователя
GET    /api/platforms                   # Список платформ
GET    /api/keys                        # Мои ключи
POST   /api/keys                        # Сохранить ключ
DELETE /api/keys/{platform}             # Удалить ключ
POST   /api/upload                      # Загрузить изображение
POST   /api/publish                     # Опубликовать пост
GET    /api/posts                       # История постов
GET    /api/posts/{post_id}             # Деталь поста
```

## Безопасность

- ✅ Все приватные ключи шифруются **Fernet (AES-128)** перед сохранением
- ✅ Пароли хешируются **bcrypt**
- ✅ JWT токены с сроком действия **7 дней**
- ✅ HTTPS рекомендуется для production
- ✅ Никогда не сохраняются Owner/Master ключи

## Переменные окружения

```bash
SECRET_KEY=your_secret_key          # Ключ для JWT (опционально, генерируется автоматически)
```

## Развёртывание (Production)

Для production используйте:
```bash
gunicorn -w 4 -b 0.0.0.0:8000 app:app
```

Или через Docker:
```dockerfile
FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY . .
CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8000"]
```

## Troubleshooting

**Python не найден (Windows):**
- Установите Python 3.10+ с https://python.org
- При установке **обязательно** отметьте "Add Python to PATH"
- Перезагрузитесь после установки

**Ошибка "Ключ платформы не настроен":**
- Откройте "Ключи и аккаунты"
- Добавьте ключ для каждой платформы, где хотите публиковать
- Убедитесь, что ключ правильный (без пробелов, полный)

**Порт 8000 уже занят:**
- Закройте другое приложение, использующее этот порт
- Или отредактируйте `start.sh`/`start.bat` на другой порт (напр. 8001)

## Лицензия

MIT

## Контрибьютеры

Евгений Чирочкин (@zhenek73)

## Поддержка

Для вопросов и багов создавайте Issues в репозитории.

---

**Статус:** В разработке 🚀

Дальнейшие улучшения:
- [ ] Web3/IPFS для хранения контента
- [ ] Scheduled posts
- [ ] Analytics & insights
- [ ] Advanced media editing
- [ ] Multi-user teams
- [ ] Cloud deployment templates
