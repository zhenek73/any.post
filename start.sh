#!/bin/bash
# ─────────────────────────────────────────────────────────────────────────────
# SocialPost — стартовый скрипт
# Запуск: bash start.sh
# ─────────────────────────────────────────────────────────────────────────────

set -e

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$DIR"

echo "🌐 SocialPost — мультиплатформенный постинг"
echo "─────────────────────────────────────────────"

# Проверяем Python
if ! command -v python3 &>/dev/null; then
  echo "❌ Python 3 не найден. Установите Python 3.10+"
  exit 1
fi

# Проверяем/устанавливаем зависимости
echo "📦 Проверка зависимостей..."
pip install -r requirements.txt --break-system-packages --only-binary :all: -q 2>/dev/null || \
  pip install -r requirements.txt --break-system-packages -q 2>/dev/null || \
  pip install -r requirements.txt -q

echo ""
echo "✅ Зависимости установлены"
echo ""
echo "🚀 Запуск сервера на http://localhost:8000"
echo "   Откройте браузер: http://localhost:8000"
echo "   Остановить: Ctrl+C"
echo "─────────────────────────────────────────────"
echo ""

# Добавляем локальный bin в PATH на случай если uvicorn там
export PATH="$HOME/.local/bin:$PATH"

python3 -m uvicorn app:app --host 0.0.0.0 --port 8000 --reload
