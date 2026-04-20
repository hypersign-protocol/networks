# Social Media Monitor

Автоматический мониторинг YouTube, Telegram, Twitter/X, Instagram и TikTok с LLM-анализом тем и тональности через дашборд.

## Архитектура

```
social-monitor/
├── backend/
│   ├── app/
│   │   ├── main.py          # FastAPI приложение + отдача фронтенда
│   │   ├── models.py        # SQLAlchemy-модели (Source, Post, Comment, AnalysisReport)
│   │   ├── database.py      # SQLite / PostgreSQL подключение
│   │   ├── scrapers/        # Скрейперы для каждой платформы
│   │   ├── llm/             # Claude-анализатор (темы, тональность, саммари)
│   │   └── api/             # REST-роуты (sources, posts, analytics)
│   ├── scheduler.py         # APScheduler: скрейпинг каждый N мин + ежедневный отчёт
│   ├── requirements.txt
│   └── Dockerfile
├── frontend/
│   ├── index.html           # SPA-дашборд
│   ├── styles.css
│   └── app.js               # Fetch + Chart.js визуализации
├── docker-compose.yml
└── .env.example
```

## Быстрый старт

### 1. Настройка переменных окружения

```bash
cp .env.example .env
# Заполните ключи API в .env
```

### 2. Запуск через Docker Compose

```bash
docker compose up --build
```

Дашборд откроется на http://localhost:8000

### 3. Запуск без Docker

```bash
cd backend
pip install -r requirements.txt

# Запустить API
uvicorn app.main:app --reload --port 8000

# В отдельном терминале — планировщик
python -m scheduler
```

## Получение API-ключей

| Платформа | Где получить |
|-----------|-------------|
| YouTube | [Google Cloud Console](https://console.cloud.google.com) → YouTube Data API v3 |
| Telegram | [my.telegram.org/apps](https://my.telegram.org/apps) → App api_id + api_hash |
| Twitter/X | [developer.twitter.com](https://developer.twitter.com) → Bearer Token |
| Instagram | Логин/пароль мониторингового аккаунта |
| TikTok | `ms_token` cookie из браузера (DevTools → Application → Cookies) |
| LLM | [console.anthropic.com](https://console.anthropic.com) → API Keys |

## Дашборд

- **Дашборд** — статистика по платформам, тональность, топ-темы, активность
- **Лента** — все посты с LLM-саммари, тегами тем и тональностью
- **Источники** — добавить/удалить/приостановить аккаунты
- **LLM Отчёт** — ежедневный агрегированный нарратив от Claude

## API

```
GET  /api/sources/           — список источников
POST /api/sources/           — добавить источник
DELETE /api/sources/{id}     — удалить
PATCH /api/sources/{id}/toggle — вкл/выкл

GET /api/posts/?platform=youtube&limit=50
GET /api/analytics/stats
GET /api/analytics/topics
GET /api/analytics/sentiment
GET /api/analytics/reports/latest
```
