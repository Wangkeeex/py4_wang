# Course "Python in Industrial Environment"
## Lab #4

**Author:** Wang Kexin
**Instructor:** Kiryl Atrokhau
**Topic:** Kanban board
**Level:** satisfactory

**Application:** runs locally (see below); online deployment comes with the "good" level
**Repository:** https://github.com/Wangkeeex/py4_wang

## What is implemented

- The project is split into modules: `main.py` (application), `db.py` (SQLite connection), `models.py` (table), `crud.py` (queries), `schemas.py` (validation), `routers/pages.py` (pages), `errors.py` (error pages)
- Board page with three columns: To do, In progress, Done
- Add, edit and delete a task; deleting asks for confirmation
- Move a task to the previous or next column from its card, or to any column from its page
- A page for each task with all its fields
- Search by text in titles and descriptions, filter by priority
- Form validation: errors are shown next to the fields, the response status is 422
- Pages are built from Jinja2 templates; styles and scripts are in `app/static`; light and dark theme; works on phones
- Data is stored in SQLite (`kanban.db`) and is kept after a restart
- Tables are created at startup; seven demo tasks are added when the database is empty
- Code style is checked with ruff (PEP 8, lines up to 79 characters)

## Running on your computer

Python 3.13 is required.

Windows (PowerShell):

```powershell
git clone https://github.com/Wangkeeex/py4_wang.git
cd py4_wang
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python -m uvicorn app.main:app --reload
```

macOS / Linux:

```bash
git clone https://github.com/Wangkeeex/py4_wang.git
cd py4_wang
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Then open http://127.0.0.1:8000.

The database file `kanban.db` is created in the project folder on the first start. Delete it to start again with the demo tasks. To use another file, set the `DATABASE_URL` environment variable, for example `sqlite:///./other.db`.

Style check (optional):

```bash
pip install -r requirements-dev.txt
ruff check .
ruff format --check .
```

## Project structure

```
py4_wang/
├── app/
│   ├── main.py            application, startup: tables and demo data
│   ├── config.py          paths and settings from environment variables
│   ├── db.py              connection to SQLite
│   ├── models.py          Task table
│   ├── schemas.py         validation of form data
│   ├── crud.py            database queries
│   ├── seed.py            demo tasks
│   ├── templating.py      Jinja2 setup and template helpers
│   ├── errors.py          error pages
│   ├── routers/pages.py   HTML pages
│   ├── templates/         Jinja2 templates
│   └── static/            CSS, JavaScript, icon, fonts (see fonts/README.md)
├── requirements.txt
├── requirements-dev.txt   ruff for the style check
├── ruff.toml
├── PRODUCT.md             who the app is for and what it must do
├── DESIGN.md              visual design system ("Sticky-note wall")
└── README.md
```

## Pages

| Method | Address | What it does |
|---|---|---|
| GET | `/` | Board; `?q=` searches, `?priority=` filters |
| GET | `/tasks/new` | Form for a new task; `?status=` picks the column |
| POST | `/tasks` | Create a task |
| GET | `/tasks/{id}` | Task page |
| GET | `/tasks/{id}/edit` | Edit form |
| POST | `/tasks/{id}/edit` | Save changes |
| POST | `/tasks/{id}/move` | Move to another column |
| POST | `/tasks/{id}/delete` | Delete the task |

## Deployment

Not deployed yet: at the "satisfactory" level the application runs locally. Deployment to Render is planned for the "good" level.
