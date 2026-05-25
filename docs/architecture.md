# Архитектура VegVision

Ниже — схема текущей архитектуры backend/edge в формате Mermaid. Откройте этот файл в VS Code и нажмите «Open Preview» (Cmd/Ctrl+Shift+V) или установите расширение "Markdown Preview Mermaid Support" для корректного отображения.

```mermaid
flowchart LR
  subgraph EDGE[Edge Runner]
    CP[Camera Provider<br/>(RTSP | image-sequence mock | legacy mock)]
    YOLO[YOLO Filter]
    LFS[LocalFrameStore]
    LQ[LocalQueue (SQLite)]
    SND[Sender (HTTP client)]
    CP --> YOLO
    YOLO -->|suspicious| LFS --> LQ --> SND
    YOLO -->|not suspicious| skip((skip))
  end

  subgraph CENTRAL[Central Backend (FastAPI)]
    API[/POST /edge/ingest/\nGET /notifications/my\netc./]
    ING[EdgeIngest Router\n(app/api/routers/edge_ingest.py)]
    REPOS[Repositories\n(image_assets, monitoring_events, job_queue, notifications, users)]
    PG[Postgres DB\n(via Supabase + direct pg_client)]
    STORAGE[Supabase Storage\n(image blobs)]
    WORKERS[Workers / Orchestrator]
    ML[External ML services\n(unet, vit, heavy detector)]
    NOTIF[Notifications table + NotificationService]

    API --> ING --> REPOS
    REPOS --> PG
    REPOS --> STORAGE
    ING --> REPOS
    REPOS --> NOTIF
    REPOS --> WORKERS
    WORKERS --> ML
    WORKERS --> REPOS
    WORKERS --> NOTIF
    NOTIF -->|GET| API
  end

  SND -->|HTTP POST| API
  Frontend[Frontend (dashboard)] -->|poll /notifications/my, GET endpoints| API
  Auth[JWT auth (app/core/security.py)] --- API
  PG ---|direct inserts| REPOS
  style EDGE fill:#f3f7ff,stroke:#3b82f6
  style CENTRAL fill:#fef3c7,stroke:#f59e0b
```

Коротко:
- Edge: камера → YOLO → сохраняет подозрительные кадры → очередь → sender → central ingest.
- Central: `POST /edge/ingest` → репозитории → Postgres + Supabase Storage → воркер обрабатывает job → ML → сохраняет результаты → уведомления.

Файлы-кандидаты для просмотра:
- Точка входа API: `app/main.py`
- Router ingest: `app/api/routers/edge_ingest.py`
- Notification router: `app/api/routers/notifications.py`
- Сервисы: `app/services/` (включая `inference_orchestrator_service.py`)
- Edge runner: `edge_backend/run.py`, `edge_backend/camera_provider.py`

