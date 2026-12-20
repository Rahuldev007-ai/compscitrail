# CompSciTrail — Computing Science Toolkit

Starter **Django + Django REST Framework + SimpleJWT + PostgreSQL** project (with `USE_SQLITE=True` fallback for local development).

## Folder Structure

```text
compscitrail/
└── backend/
    ├── .env.example
    ├── manage.py
    ├── requirements.txt
    ├── config/
    │   ├── settings.py
    │   ├── urls.py
    │   ├── asgi.py
    │   └── wsgi.py
    ├── apps/
    │   ├── core/           # Shared contracts (TimeStampedModel, pagination, permissions)
    │   ├── public_site/    # Public website views & API (/ , /login/, /api/public/)
    │   ├── curriculum/     # Curriculum views & API (/curriculum/, /api/curriculum/)
    │   ├── accounts/       # User Panel views & API (/panel/, /panel/profile/, /api/accounts/)
    │   └── web_admin/      # Web Admin views & API (/web-admin/, /web-admin/users/, /api/web-admin/)
    ├── templates/
    │   ├── base.html
    │   ├── components/     # header.html, footer.html, button.html, input.html, table.html, dialog.html
    │   ├── public_site/    # home.html, login.html
    │   ├── curriculum/     # tracks.html
    │   ├── panel/          # dashboard.html, profile.html
    │   └── web_admin/      # dashboard.html, users.html
    └── static/
        ├── css/main.css
        └── js/             # auth.js, api.js (API/JWT/login helpers)
```

## Quick Start

```powershell
cd backend
.\.venv\Scripts\Activate.ps1
python manage.py makemigrations
python manage.py migrate
python manage.py runserver
```

Open `http://127.0.0.1:8000/` in your browser.

> To use PostgreSQL instead of the default local SQLite fallback, copy `.env.example` to `.env`, set `USE_SQLITE=False`, and configure `POSTGRES_*` variables.

## Notes / Items to Confirm with Client
- **Exact filenames / Section 20 layout**: Confirm with client if any filenames or app/module names differ from the Section 20 DOCX.
- **Mentor-owned Shared core folders & contracts**: Placeholder `apps/core/` created (`TimeStampedModel`, `StandardResultsSetPagination`, `IsAdminOrReadOnly`); replace/align with mentor-owned contracts when provided.
- **Start command**: Confirm production/dev start command with client.
- **API**: No `/setup` or `/health` endpoint included (per spec: no setup endpoint; health endpoint not in DOCX).
