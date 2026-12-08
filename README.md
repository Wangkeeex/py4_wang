# Course "Python in Industrial Environment"
## Lab #4

**Author:** Wang Kexin
**Instructor:** Kiryl Atrokhau
**Topic:** Kanban board
**Level:** good

**Application:** https://py4-wang.onrender.com
**Repository:** https://github.com/Wangkeeex/py4_wang

## What is implemented

Satisfactory level:

- The project is split into modules: `main.py` (application), `db.py` (SQLite connection), `models.py` (tables), `crud.py` (queries), `schemas.py` (validation), `routers/pages.py` (pages), `routers/api.py` (JSON API), `errors.py` (error responses)
- Add, edit and delete a task; deleting asks for confirmation
- Move a task by dragging its note to another lane, with the arrow buttons on the note (keyboard and phones), or to any lane from its page
- A page for each task with all its fields
- Search by text in titles and descriptions, filter by priority
- Form validation: errors are shown next to the fields, the response status is 422
- Pages are built from Jinja2 templates; styles and scripts are in `app/static`; light and dark theme; works on phones
- Data is stored in SQLite (`kanban.db`) and is kept after a restart
- Tables are created at startup; demo data is added when the database is empty

Good level:

- Three related tables, each "one to many": a **board** has lanes, a **lane** has tasks
- Deleting a board deletes its lanes and their tasks; deleting a lane deletes its tasks. SQLite foreign keys are switched on (`PRAGMA foreign_keys = ON`) and declared with `ON DELETE CASCADE`, so no orphaned rows are left
- Pages for boards: list of all boards, create, rename, delete
- Pages for lanes: add a lane, rename it, mark it as a "done" lane, move it left or right, delete it
- Two demo boards with their own lanes: "Lab 4 · Kanban board" and "Exam session"
- JSON API under `/api` with GET, POST, PUT, PATCH and DELETE, status codes 200, 201, 204, 404 and 422 (see the table below)
- PUT replaces a whole record, PATCH changes only the fields sent; a task can only be moved to a lane of its own board (otherwise 422)
- Boards and lanes in the API carry task counts (`task_count`, `done_count`)
- Interactive API documentation at `/docs`, where every request can be tried with ready example data; a bar at the top leads back to the boards
- Errors under `/api` are answered in JSON; errors on pages show an HTML page
- Git history with meaningful commits; `.gitignore` keeps out `.venv`, `.env` and `*.db`
- Deployed on Render (free plan), with a health check at `/api/health`, see "Deployment"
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

Then open http://127.0.0.1:8000 for the site and http://127.0.0.1:8000/docs for the API.

The database file `kanban.db` is created in the project folder on the first start. Delete it to start again with the demo data. A `kanban.db` left over from the satisfactory level has the old one-table structure: delete it before the first start. To use another file, set the `DATABASE_URL` environment variable, for example `sqlite:///./other.db`.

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
│   ├── db.py              connection to SQLite, foreign keys on
│   ├── models.py          Board, Lane and Task tables
│   ├── schemas.py         validation of form and API data
│   ├── crud.py            database queries
│   ├── seed.py            demo boards
│   ├── templating.py      Jinja2 setup and template helpers
│   ├── errors.py          JSON errors for /api, error pages for the site
│   ├── routers/pages.py   HTML pages
│   ├── routers/api.py     JSON API
│   ├── templates/         Jinja2 templates
│   └── static/            CSS, JavaScript, icon, fonts (see fonts/README.md)
├── render.yaml            Render service settings
├── requirements.txt
├── requirements-dev.txt   ruff for the style check
├── ruff.toml
├── PRODUCT.md             who the app is for and what it must do
├── DESIGN.md              visual design system ("Sticky-note wall")
└── README.md
```

## JSON API

| Method | Address | What it does | Codes |
|---|---|---|---|
| GET | `/api/boards` | All boards | 200 |
| POST | `/api/boards` | Create a board (with To do, In progress, Done lanes unless `?with_lanes=false`) | 201, 422 |
| GET | `/api/boards/{id}` | A board with its lanes | 200, 404 |
| PATCH | `/api/boards/{id}` | Change name or description | 200, 404, 422 |
| PUT | `/api/boards/{id}` | Replace name and description | 200, 404, 422 |
| DELETE | `/api/boards/{id}` | Delete a board with its lanes and tasks | 204, 404 |
| GET | `/api/boards/{id}/lanes` | Lanes of a board, in order | 200, 404 |
| POST | `/api/boards/{id}/lanes` | Add a lane at the end | 201, 404, 422 |
| GET | `/api/lanes/{id}` | A lane | 200, 404 |
| PATCH | `/api/lanes/{id}` | Rename, mark as done, or move (`position`) | 200, 404, 422 |
| DELETE | `/api/lanes/{id}` | Delete a lane with its tasks | 204, 404 |
| GET | `/api/boards/{id}/tasks` | Tasks of a board; `?q=` searches, `?priority=` filters | 200, 404, 422 |
| POST | `/api/tasks` | Create a task in a lane (`lane_id` in the body) | 201, 422 |
| GET | `/api/tasks/{id}` | A task | 200, 404 |
| PATCH | `/api/tasks/{id}` | Change a task; `lane_id` moves it to another lane of the same board | 200, 404, 422 |
| PUT | `/api/tasks/{id}` | Replace every field of a task | 200, 404, 422 |
| DELETE | `/api/tasks/{id}` | Delete a task | 204, 404 |
| GET | `/api/health` | The service and its database answer | 200 |

Example:

```bash
curl -X POST https://py4-wang.onrender.com/api/tasks \
  -H "Content-Type: application/json" \
  -d '{"lane_id": 1, "title": "Try the API", "priority": "high"}'
```

## Pages

| Method | Address | What it does |
|---|---|---|
| GET | `/` | All boards |
| GET, POST | `/boards/new`, `/boards` | New board form, create it |
| GET | `/boards/{id}` | The board; `?q=` searches, `?priority=` filters |
| GET, POST | `/boards/{id}/edit` | Edit a board |
| POST | `/boards/{id}/delete` | Delete a board with its lanes and tasks |
| POST | `/boards/{id}/lanes` | Add a lane |
| GET, POST | `/lanes/{id}/edit` | Edit a lane |
| POST | `/lanes/{id}/move`, `/lanes/{id}/delete` | Move a lane left or right, delete it |
| GET | `/boards/{id}/tasks/new` | New task form; `?lane=` picks the lane |
| POST | `/boards/{id}/tasks` | Create a task |
| GET | `/tasks/{id}` | Task page |
| GET, POST | `/tasks/{id}/edit` | Edit a task |
| POST | `/tasks/{id}/move`, `/tasks/{id}/delete` | Move a task to another lane, delete it |

## Deployment

- **Hosting:** Render (render.com), free plan, web service connected to this GitHub repository. The settings are in `render.yaml`.
- **Address:** https://py4-wang.onrender.com (API documentation: https://py4-wang.onrender.com/docs)
- **Build command:** `pip install -r requirements.txt`
- **Start command:** `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
- **Settings:** `PYTHON_VERSION=3.13.1`. No secrets are needed at this level. `DATABASE_URL` can point to another SQLite file; by default `kanban.db` is created next to the code.
- **Health check:** `/api/health` answers `{"status": "ok", ...}` when the service and its database work.
- **Deploys:** every push to `main` deploys again automatically.

Known limitations of the free plan:

- The service sleeps after 15 minutes without requests; the first request after that takes about a minute.
- The SQLite file is not kept: after a restart or a new deploy the database starts again with the demo boards. This is expected; the application creates the tables and demo data itself.
- There are no accounts yet: anyone who opens the address sees and changes the same boards. Do not enter real personal data.
