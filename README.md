# Restaurant Operations SaaS

Multi-tenant SaaS for independent restaurants. Each physical restaurant location is one isolated tenant. Customers scan one shared QR code per restaurant, order from their phone, and pay at the counter. Restaurants manage their menu, tables, kitchen and bills from an owner dashboard. The platform earns ₹1 per completed order.

## Status
Phase 1 (foundation) is complete on the owner's machine. Phases 1 to 4 are working on the owner's machine. Phase 5 (kitchen screen and live updates) is written and awaiting testing. See docs/PHASE5_NOTES.md. A session rework (one OTP per dining session, D-031) is planned in docs/SESSION_IMPLEMENTATION_PLAN.md and is awaiting approval.

## Documents
See docs/. Start with docs/DECISION_LOG.md and docs/DEVELOPMENT_ROADMAP.md.

## Layout
- backend/: Django, Django REST Framework, drf-spectacular (OpenAPI)
- frontend/: React, TypeScript, Vite, Tailwind CSS, React Router, Axios
- docs/: product, architecture, database, API, roles, roadmap and decision records

## Windows setup (PowerShell)

Prerequisites: Python 3.12 or newer, Node.js 20 or newer, Git, and a Supabase project.

### 1. Backend
From the project root:

    cd backend
    python -m venv .venv
    .\.venv\Scripts\Activate.ps1

If activation is blocked, run once: Set-ExecutionPolicy -Scope CurrentUser RemoteSigned

    pip install -r requirements.txt
    copy .env.example .env

Edit backend\.env: set DJANGO_SECRET_KEY and DATABASE_URL (from Supabase: Project Settings, Database, Session pooler string).

    python manage.py makemigrations accounts
    python manage.py migrate
    python manage.py test
    python manage.py runserver

Check: open http://127.0.0.1:8000/api/v1/health/ and expect {"status":"ok","database":"ok"}.
API docs: http://127.0.0.1:8000/api/docs/

### 2. Frontend
In a second PowerShell window, from the project root:

    cd frontend
    npm install
    npm run build
    npm run dev

Open http://localhost:5173. The home page should show "API status: ok, database: ok" when the backend is running.

## Local sign-in codes (development only)
To test registration on your own machine, add this line to backend\.env. Codes then print in the PowerShell window running `runserver`:

    OTP_SENDER=apps.accounts.delivery.ConsoleSender

Never set this in a live environment. Live deployments need a real SMS and email provider (see docs/PHASE2_NOTES.md).

## Create the Super Admin account
From the backend folder, with the virtual environment active:

    python manage.py create_platform_admin --phone +919876543210 --email you@example.com

You will be asked for a password. Use it to sign in and review registrations.

## Notes
- Never commit backend\.env. It is listed in .gitignore.
- Commit backend\apps\accounts\migrations\ after makemigrations.
- Docker is not used (D-section technology constraints).
