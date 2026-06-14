# VegVision

**VegVision** — система мониторинга состояния растений в тепличном комплексе.  
Проект состоит из двух частей:

- центрального backend-приложения на **FastAPI**;
- edge-модуля, который получает кадры с камеры, отбирает подозрительные изображения и передаёт их на сервер для дальнейшего анализа.

Серверная часть отвечает за приём данных с edge-устройств, сохранение событий мониторинга, постановку задач на анализ, хранение результатов работы моделей и формирование уведомлений для пользователя.

## Назначение проекта

Система предназначена для автоматизации контроля состояния растений по изображениям.  
На периферийной стороне выполняется первичный отбор кадров, а на центральной стороне — сохранение, анализ, агрегация результатов моделей и подготовка данных для отображения в пользовательском интерфейсе.

## Состав проекта

В репозитории находятся следующие основные каталоги:

- `app/` — центральный backend на FastAPI;
- `edge_backend/` — edge-модуль для захвата и отправки кадров;
- `migrations/` — SQL-миграции для базы данных;
- `tests/` — тесты;
- `video/` — локальная папка с изображениями, которая может использоваться как источник кадров для mock-режима.

## Используемый стек

В проекте используются следующие технологии:

- Python 3.11;
- FastAPI;
- Uvicorn;
- Pydantic;
- OpenCV;
- PyTorch / YOLO — на edge-стороне;
- `httpx` — для HTTP-запросов;
- Supabase client — для доступа к данным приложения;
- `psycopg` — для прямой записи в PostgreSQL в сценариях, где требуется обход ограничений RLS;
- SQLite — для локальной очереди на edge-стороне;
- JWT — для аутентификации;
- PBKDF2 — для хеширования паролей.

## Общая логика работы

### Edge-контур

1. Edge-модуль получает кадр из одного из доступных источников:
   - RTSP-камера;
   - папка с изображениями, работающая как псевдовидеопоток;
   - тестовый mock-источник.
2. Кадр проверяется с помощью YOLO.
3. Если изображение выглядит подозрительным, оно сохраняется локально.
4. Информация о кадре помещается в локальную очередь SQLite.
5. Затем кадр и метаданные отправляются в центральный backend через `POST /edge/ingest`.

### Центральный backend

1. Endpoint `POST /edge/ingest` принимает данные о подозрительном кадре.
2. В базе сохраняются сущности мониторинга:
   - `monitoring_events`;
   - `image_assets`;
   - `job_queue`.
3. Фоновый обработчик выбирает задачи из очереди анализа.
4. Оркестратор анализа может вызывать внешние ML-сервисы и сохранять:
   - `analysis_results`;
   - `ml_results`.
5. После завершения анализа формируются уведомления для пользователя.
6. Уведомления доступны на фронтенде через `GET /notifications/my`.

## Основные возможности backend

Backend реализует:

- хранение событий мониторинга;
- хранение изображений и связанных метаданных;
- очередь задач анализа с повторными попытками и dead-letter обработкой;
- сохранение результатов анализа и результатов отдельных моделей;
- аутентификацию пользователей на основе JWT;
- формирование уведомлений с краткой сводкой по результатам анализа.

## Уведомления

Endpoint:

```http
GET /notifications/my
```

возвращает список уведомлений текущего пользователя.

В уведомлении может присутствовать поле `payload`, содержащее краткую структурированную информацию по результату анализа. Это поле используется для передачи данных на фронтенд без изменения базовой схемы уведомления.

Пример данных, которые могут находиться в `payload`:

- `event_id`;
- `analysis_result_id`;
- `final_diagnosis`;
- `confidence`;
- `damaged_area_percent`;
- `result_label`;
- `result_text`;
- `models_summary`.

Пример ответа:

```json
[
  {
    "id": "uuid",
    "type": "analysis_result",
    "title": "Обнаружены признаки заболевания",
    "body": "Повреждена зона листовой поверхности.",
    "created_at": "2026-05-23T12:00:00Z",
    "read_at": null,
    "payload": {
      "event_id": "event_uuid",
      "analysis_result_id": "analysis_uuid",
      "final_diagnosis": "Признаки заболевания листа",
      "confidence": 0.91,
      "damaged_area_percent": 18.7,
      "result_label": "Обнаружено повреждение",
      "result_text": "Зона листа повреждена",
      "models_summary": [
        {
          "model_name": "disease_classifier",
          "prediction": "diseased",
          "confidence": 0.94
        }
      ]
    }
  }
]
```

Текущая схема уведомлений сохраняет обратную совместимость: если старые процессы формируют обычный словарь `payload`, это не нарушает работу API. [web:892]

## Структура backend

### Центральная часть

- `app/main.py` — точка входа FastAPI-приложения;
- `app/api/routers/` — маршруты API;
- `app/schemas/` — Pydantic-схемы;
- `app/services/` — бизнес-логика;
- `app/repositories/` — слой доступа к данным;
- `app/integrations/` — внешние интеграции и клиенты;
- `app/db/` — вспомогательные модули для работы с базой данных;
- `app/workers/` — фоновые обработчики.

### Edge-часть

- `edge_backend/run.py` — запуск edge-модуля;
- `edge_backend/camera_provider.py` — выбор источника кадров;
- `edge_backend/config.py` — конфигурация edge-модуля;
- `edge_backend/integrations/` — интеграции edge-уровня;
- `edge_backend/storage/` — локальное хранилище кадров;
- `edge_backend/queue/` — локальная очередь SQLite;
- `edge_backend/sender.py` — отправка данных в центральный backend.

## Основные маршруты API

Ниже приведены наиболее важные маршруты:

- `POST /auth/login` — вход по email и паролю;
- `GET /auth/me` — информация о текущем пользователе;
- `POST /users` — создание пользователя (для администратора);
- `GET /users/me` — профиль текущего пользователя;
- `GET /notifications/my` — уведомления текущего пользователя;
- `POST /edge/ingest` — приём подозрительного кадра от edge-модуля;
- `GET /health` — проверка доступности сервиса;
- `GET /ready` — проверка готовности сервиса к работе.

## Матрица доступа

Ниже — краткая таблица, показывающая, какие маршруты публичные, какие требуют аутентификации (`user`) и какие доступны только администраторам (`admin`). "Protected" означает, что маршрут использует зависимость `get_current_user` (требуется JWT и активный пользователь). `require_admin` помечает административные маршруты.

| Endpoint | Доступ | Описание |
|---|---:|---|
| `POST /auth/login` | public | Получение токена по email/password |
| `GET /auth/me` | user | Информация о текущем пользователе (JWT обязателен) |
| `POST /users` | admin | Создание пользователя (только для администратора) |
| `GET /admin/users` | admin | Просмотр списка всех пользователей (только админ) |
| `GET /users/me` | user | Профиль текущего пользователя |
| `GET /notifications/my` | user | Уведомления текущего пользователя |
| `POST /edge/ingest` | public | Приём данных от edge-модуля (без аутентификации) |
| `GET /health` | public | Пинг сервиса |
| `GET /ready` | public | Check readiness |
| `POST /streams/{camera_id}/start` | public | Запуск stream worker (маршрут не использует зависимость `get_current_user`) |
| `POST /streams/{camera_id}/stop` | public | Остановка stream worker |
| `GET /streams/{camera_id}/status` | public | Статус stream worker |

Если нужно, могу пометить некоторые маршруты как требующие аутентификации (например, `streams`) и добавить рекомендации по безопасному использованию (например, защищать внутренние API через VPN/ACL или добавлять `require_admin`).

## Переменные окружения

### Центральный backend

Основные переменные:

- `POSTGRES_DSN` — строка подключения к PostgreSQL;
- `SUPABASE_URL` — URL проекта Supabase;
- `SUPABASE_KEY` — ключ доступа Supabase;
- `JWT_SECRET` — секрет для подписи JWT;
- `JWT_ALGORITHM` — алгоритм подписи JWT;
- `JWT_EXPIRE_MINUTES` — время жизни токена;
- `ML_SERVICE_URL` — адрес внешнего ML-сервиса;
- `HEAVY_DETECTOR_URL` — адрес heavy detector сервиса;
- `UNET_SEGMENTATION_1_URL` — адрес первого сервиса сегментации;
- `UNET_SEGMENTATION_2_URL` — адрес второго сервиса сегментации;
- `VIT_CLASSIFIER_URL` — адрес классификатора;
- `MODEL_TIMEOUT_SECONDS` — таймаут вызова внешних моделей;
- `MODEL_MAX_RETRIES` — число повторных попыток при вызове моделей.

### Edge backend

Основные переменные:

- `EDGE_YOLO_ENABLED` — включение или отключение YOLO-фильтрации;
- `EDGE_YOLO_MODEL_PATH` — путь к модели YOLO или её имя;
- `EDGE_YOLO_CONFIDENCE_THRESHOLD` — порог уверенности;
- `EDGE_YOLO_TIMEOUT_SECONDS` — таймаут работы YOLO;
- `EDGE_YOLO_FALLBACK_STRATEGY` — стратегия поведения при ошибке;
- `EDGE_RTSP_URL` — URL RTSP-камеры;
- `EDGE_VIDEO_PATH` — путь к локальному видеофайлу;
- `EDGE_FORCE_MOCK` — принудительное использование mock-режима;
- `EDGE_FORCE_IMAGE_MOCK` — принудительное использование mock-режима по изображениям;
- `EDGE_IMAGE_MOCK_DIR` — каталог с изображениями для псевдовидеопотока;
- `EDGE_IMAGE_MOCK_SHUFFLE` — перемешивание изображений между циклами;
- `EDGE_USE_MOCK_ON_STREAM_FAILURE` — переход на mock при недоступности RTSP;
- `EDGE_STORAGE_PATH` — путь к локальному хранилищу edge;
- `EDGE_LOG_LEVEL` — уровень логирования.

## Миграции базы данных

Для применения миграций можно использовать SQL Editor в Supabase или любой удобный инструмент миграции.

Актуальные миграции:

- `migrations/20260518_add_idempotency_and_dead_letter.sql`
- `migrations/20260519_add_pipeline_and_model_results.sql`
- `migrations/20260521_add_backend_auth_mvp.sql`
- `migrations/20260523_notifications_payload_summary.sql`

Миграции написаны таким образом, чтобы не пересоздавать уже существующие таблицы.

## Локальный запуск

### 1. Установка зависимостей

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

Если требуется запуск edge-модуля с YOLO, необходимо дополнительно установить ML-зависимости, используемые в конкретном окружении.

### 2. Настройка переменных окружения

Пример:

```bash
export POSTGRES_DSN='postgresql://user:pass@host:5432/dbname'
export SUPABASE_URL='https://your-project.supabase.co'
export SUPABASE_KEY='your-supabase-key'
export JWT_SECRET='use-a-long-random-secret-here'
export JWT_ALGORITHM='HS256'
export JWT_EXPIRE_MINUTES='60'
export ML_SERVICE_URL='http://localhost:8001'

export EDGE_YOLO_ENABLED='true'
export EDGE_FORCE_IMAGE_MOCK='true'
export EDGE_IMAGE_MOCK_DIR='/Users/ulyanakukovskaya/Desktop/vegvision/video'
export EDGE_IMAGE_MOCK_SHUFFLE='true'
```

### 3. Запуск центрального backend

```bash
uvicorn app.main:app --reload
```

### 4. Запуск edge-модуля

```bash
python -c "from edge_backend.run import run_edge; run_edge('http://127.0.0.1:8000', interval=4.0)"
```

### 5. Запуск фонового обработчика анализа

```bash
python -c "from app.workers.analysis_worker import AnalysisWorker; AnalysisWorker(ml_service_url='http://localhost:8001').start()"
```

## Пример запроса

```bash
curl -s \
  -H "Authorization: Bearer $TOKEN" \
  http://127.0.0.1:8000/notifications/my | jq .
```

## Примечания

- Для операций backend, которые должны выполняться в обход ограничений Supabase RLS, используется прямое подключение к PostgreSQL через вспомогательные модули в `app/db/`.
- `GET /notifications/my` используется как основной endpoint для получения пользовательских уведомлений.
- В edge-части поддерживается режим чтения изображений из локальной папки с циклическим воспроизведением, что удобно для тестирования без реальной камеры.
- Старые поля уведомлений сохранены для обратной совместимости с уже существующими обработчиками и фоновыми процессами.

## Быстрый сценарий запуска

Чтобы быстро проверить работу системы локально:

1. Примените миграции базы данных.
2. Запустите центральный backend.
3. Запустите фоновый обработчик анализа.
4. Запустите edge-модуль с `EDGE_FORCE_IMAGE_MOCK=true`.
5. После успешного анализа проверьте результат через `GET /notifications/my`.

## Docker Deployment

### Central Backend (Server)

```bash
# .env (на сервере)
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_KEY=sb_secret_...
POSTGRES_DSN=postgresql://...
JWT_SECRET=secret...
CLASSIFIER_CONTAINER_URL=http://ml-service-ip:8000

# Запуск
docker-compose -f docker-compose.central.yml up -d
```

### Edge Backend (Laptop/Camera)

```bash
# .env.edge (на ноуте)
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_KEY=sb_publishable_...  # PUBLISHABLE key
CENTRAL_URL=http://server-ip:8000

EDGE_FORCE_IMAGE_MOCK=true
EDGE_DIRECT_SUPABASE=false
EDGE_INTERVAL=60

# Запуск
docker build -f Dockerfile.edge -t vegvision-edge .
docker run -d --env-file .env.edge vegvision-edge
```

Edge отправляет данные на центральный через `POST /edge/ingest`. Worker запущен на сервере и обрабатывает jobs.