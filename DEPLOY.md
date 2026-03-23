# Развёртывание на GitHub

Инструкции для загрузки проекта на GitHub.

## Шаг 1: Подготовка на локальной машине

Откройте **PowerShell** или **cmd** в папке проекта и выполните:

```bash
# Инициализация git
git init
git config user.name "Evgeny Chirochkin"
git config user.email "e.chirochkin@gmail.com"

# Добавление всех файлов
git add .

# Первый коммит
git commit -m "Initial commit: SocialPost multiplatform posting service

- Full-stack web application for posting to multiple platforms
- Support for Hive, Steemit, Golos, VK, Facebook, Instagram, Telegram, Twitter, Dzen
- Secure key management with Fernet encryption
- Modern responsive web interface
- User authentication with JWT
- SQLite database
- Ready to deploy"
```

## Шаг 2: Подключение к GitHub репо

```bash
# Добавление удалённого репо
git remote add origin https://github.com/zhenek73/any.post.git

# Переименование ветки (если нужно)
git branch -M main

# Отправка на GitHub
git push -u origin main
```

Если появится окно авторизации — введите:
- **Username:** zhenek73
- **Password:** используйте **Personal Access Token** (GitHub Settings → Developer settings → Personal access tokens)

## Шаг 3: Альтернативный способ (через SSH)

Если у вас настроен SSH:

```bash
git remote add origin git@github.com:zhenek73/any.post.git
git push -u origin main
```

## Шаг 4: Проверка

После успешной отправки проверьте: https://github.com/zhenek73/any.post

## Дальнейшие обновления

```bash
# Внесли изменения? Закоммитьте и отправьте:
git add .
git commit -m "описание изменений"
git push
```

---

## Если возникли ошибки

### "fatal: not a git repository"
- Выполняйте команды в правильной папке
- Убедитесь, что вы в: `Сервис для постинга во все известные Соцсети`

### "Permission denied" или "Operation not permitted"
- На Windows это часто означает проблемы с доступом к файлам
- Закройте все программы, работающие с этой папкой
- Попробуйте запустить PowerShell от администратора

### "fatal: destination path already exists and is not an empty directory"
- Repo уже инициализирован
- Используйте: `git remote add origin ...` напрямую

### "fatal: 'origin' does not appear to be a 'git' repository"
- Проверьте URL репо
- Правильный URL: `https://github.com/zhenek73/any.post.git`

---

## Создание репо на GitHub (если его ещё нет)

1. Откройте https://github.com/new
2. Заполните:
   - **Repository name:** `any.post`
   - **Description:** `Multiplatform posting service for blockchain and social media`
   - **Public** или **Private** на ваше усмотрение
   - **Не** инициализируйте README
   - **Не** добавляйте .gitignore
3. Нажмите **Create repository**
4. Скопируйте URL и используйте в команде `git remote add origin`

---

Всё готово! Проект на GitHub будет содержать всё необходимое для развёртывания на любом сервере.
