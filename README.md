# Pulse — Azure DevOps Priority Dashboard

An interactive dashboard for project managers: connects to your Azure DevOps
project, pulls live PBIs/Tasks/Bugs, groups them into **High / Medium / Low
priority** lanes, and shows **estimated, completed, and remaining hours** —
rolled up from tasks to their parent PBI — so you can see project status at
a glance.

**Stack:** Python + **Flask** (no FastAPI) backend · Angular 17 (standalone
components) frontend · Chart.js for the interactive charts.

## What it does

1. **Connects to Azure DevOps** using a Personal Access Token, via WIQL
   queries + the work items batch API (`backend/azure_devops_client.py`).
2. **Groups everything by priority** using ADO's own `Priority` field
   (1 → High, 2 → Medium, 3–4 → Low), with a fourth "no priority set" lane
   for anything unscored.
3. **Rolls up hours**: Tasks carry Original Estimate / Completed Work /
   Remaining Work in Azure DevOps. Pulse sums each PBI's child tasks into
   the PBI's own totals, so a PBI card shows the full picture, and you can
   expand it to see the individual task breakdown underneath.
4. **Flags risk** with simple, transparent rules — not a trained model:
   remaining hours exceeding the original estimate, work marked "In
   Progress" with nothing completed yet, items tagged `Blocked`, or items
   marked Done/Closed that still have remaining hours logged. A risky child
   task also flags its parent PBI.
5. **Interactive UI**: KPI summary cards, a stacked hours bar chart and a
   priority doughnut chart (Chart.js), a search box, work-item-type filter,
   sort options, and expandable PBI cards — all client-side and instant.

## Project structure

```
ado-pulse/
├── backend/
│   ├── main.py                  # Flask app & routes (NOT FastAPI)
│   ├── azure_devops_client.py   # WIQL + work item batch fetching
│   ├── analytics.py             # Priority bucketing, hour rollups, risk scoring
│   ├── requirements.txt
│   └── .env.example             # Template for your ADO org/project/PAT
└── frontend/                    # Angular 17 app (standalone components)
    ├── src/
    │   ├── app/
    │   │   ├── app.component.ts/html/css      # Root: layout, filters, state
    │   │   ├── app.config.ts                  # Bootstraps HttpClient
    │   │   ├── components/
    │   │   │   ├── summary-cards/             # KPI cards
    │   │   │   ├── hours-bar-chart/           # Chart.js stacked bar chart
    │   │   │   ├── priority-doughnut/         # Chart.js doughnut chart
    │   │   │   ├── priority-column/           # High/Medium/Low "lane"
    │   │   │   └── work-item-card/            # Expandable PBI/Task card
    │   │   ├── models/models.ts               # TS interfaces matching the API
    │   │   └── services/api.service.ts        # HttpClient calls to Flask
    │   ├── environments/                      # apiBase for dev vs prod
    │   ├── index.html
    │   ├── main.ts
    │   └── styles.css                         # Global design tokens/theme
    ├── angular.json
    └── package.json
```

## Prerequisites

- **Python** 3.10+ and `pip`
- **Node.js** 18+ and `npm`
- An **Azure DevOps** organization and project you have read access to

## Step 1 — Create a Personal Access Token (PAT)

1. Go to `https://dev.azure.com/{your-org}/_usersSettings/tokens`
2. Click **New Token**.
3. Give it a name, set an expiration, and under **Scopes** select
   **Work Items → Read** (read-only is all this app needs).
4. Click **Create**, then copy the token immediately — Azure DevOps won't
   show it again.

## Step 2 — Configure the backend

```bash
cd backend
cp .env.example .env
```

Edit `backend/.env`:

```
AZURE_DEVOPS_ORG=your-org-name
AZURE_DEVOPS_PROJECT=YourProjectName
AZURE_DEVOPS_PAT=paste-your-token-here
AZURE_DEVOPS_WORK_ITEM_TYPES=Product Backlog Item,Task,Bug
```

- `AZURE_DEVOPS_ORG` is the segment right after `dev.azure.com/` in your
  ADO URL.
- `AZURE_DEVOPS_PROJECT` is case-sensitive — use the exact project name.
- If your process template uses **User Story** instead of **Product
  Backlog Item** (common with the "Agile" process template), change
  `AZURE_DEVOPS_WORK_ITEM_TYPES` accordingly, e.g.
  `User Story,Task,Bug`.

## Step 3 — Run the backend

```bash
cd backend
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
python main.py
```

- API base: `http://localhost:8000`
- Health check: `http://localhost:8000/api/health`
- Config check: `http://localhost:8000/api/config` (confirms org/project are
  set, without exposing the PAT)
- Main data endpoint: `http://localhost:8000/api/workitems`

**Windows PowerShell note:** if a `flask`/`python` command throws
`ModuleNotFoundError`, the venv likely isn't active or dependencies weren't
installed into it — activate the venv first (prompt shows `(venv)`), then
reinstall explicitly: `path\to\venv\Scripts\python.exe -m pip install -r requirements.txt`.

## Step 4 — Run the frontend

Open a **second terminal**:

```bash
cd frontend
npm install
npm start
```

`npm start` runs `ng serve` at **`http://localhost:4200`**. It's already
wired to talk to the backend at `http://localhost:8000` via
`src/environments/environment.ts`.

## Step 5 — Use the dashboard

1. If `backend/.env` isn't filled in yet, the UI shows a setup banner with
   exactly what to add — fill it in, restart the backend, and click
   **Check again**.
2. Once connected, you'll see:
   - **KPI cards**: total items, estimated/completed/remaining hours,
     overall % complete, and items flagged at risk.
   - **Charts**: a stacked bar chart (completed vs. remaining hours per
     priority) and a doughnut chart (item counts per priority).
   - **Three (or four) priority lanes**: High, Medium, Low, and — if any
     items have no priority set — an additional lane for those.
3. Use the **search box** to filter by title, assignee, or ID; the
   **type dropdown** to show only PBIs, Tasks, or Bugs; and the **sort
   dropdown** to reorder by remaining hours, % complete, or title.
4. Click a PBI card to **expand its child tasks** and see the per-task hour
   breakdown. Click any title to open that work item directly in Azure
   DevOps.
5. Hit **Refresh** to bypass the 60-second cache and pull the latest data.

## Building for production

```bash
cd frontend
npm run build
```

Outputs static files to `frontend/dist/ado-pulse-frontend/`. Before
building, point `frontend/src/environments/environment.prod.ts` at your
deployed backend URL:

```ts
export const environment = {
  production: true,
  apiBase: 'https://your-backend-url.com',
};
```

Deploy `backend/` separately (Docker, Render/Railway/Fly.io, or behind
gunicorn on your own server — Flask's built-in server used by `python
main.py` is for development only). Set `AZURE_DEVOPS_ORG` /
`AZURE_DEVOPS_PROJECT` / `AZURE_DEVOPS_PAT` as real environment variables on
that host rather than shipping `.env`, and tighten CORS in `backend/main.py`
(currently `CORS(app)` allows all origins) to your deployed frontend domain.

## How priority and hours are computed

- **Priority bucket**: from Azure DevOps' `Microsoft.VSTS.Common.Priority`
  field. `1` → High, `2` → Medium, `3` and `4` → Low, unset → "no priority
  set". If your team uses priority differently, adjust `priority_bucket()`
  in `backend/analytics.py`.
- **Hours**: `Microsoft.VSTS.Scheduling.OriginalEstimate`, `CompletedWork`,
  and `RemainingWork` — these are populated on **Task** work items. A PBI's
  own hour totals are the sum of its child tasks' hours (via each task's
  `System.Parent` field). If a PBI has no child tasks in the fetched set,
  its hours show as 0 — that's expected, not a bug.
- **Risk flag**: see `compute_risk()` in `backend/analytics.py` — every
  rule is a plain, inspectable threshold, listed in the UI as the actual
  reason(s) an item was flagged.

## Extending it

- **More priority granularity**: split "Low" into 3 vs. 4 if your team
  distinguishes them.
- **Sprint/iteration filtering**: the API already fetches
  `System.IterationPath` per item — add a query param to filter to the
  current sprint.
- **Historical trend**: persist each `/api/workitems` snapshot (e.g. to
  SQLite) to chart burndown over time instead of only current state.
- **Auth**: if you deploy this for a team, put it behind your own login
  (Flask-Login, or an API gateway) — right now anyone who can reach the
  backend can read your ADO data.

## Troubleshooting

| Problem | Fix |
|---|---|
| Setup banner won't go away after filling in `.env` | Restart the backend process — Flask only reads `.env` at startup. |
| `401` / "Azure DevOps rejected the request" | The PAT is invalid, expired, or missing the Work Items (Read) scope. Create a new one. |
| `400` / "Missing Azure DevOps configuration" | One of `AZURE_DEVOPS_ORG` / `AZURE_DEVOPS_PROJECT` / `AZURE_DEVOPS_PAT` is empty in `backend/.env`. |
| Dashboard loads but every lane is empty | Check `AZURE_DEVOPS_WORK_ITEM_TYPES` matches your process template's actual type names (e.g. "User Story" vs. "Product Backlog Item") — type names are case-sensitive. |
| PBI hours show 0 even though child tasks have hours | The child task's `System.Parent` must point to that PBI's ID, and the PBI itself must be in the fetched result set (i.e. matches `AZURE_DEVOPS_WORK_ITEM_TYPES` and isn't in a "Removed" state). |
| `ModuleNotFoundError` for flask/requests/etc. | Backend venv isn't active or `pip install -r requirements.txt` wasn't run against it — see Step 3 note above. |
| CORS error in the browser console | Confirm the backend is running and reachable at the URL in `frontend/src/environments/environment.ts`. |

## Notes

- The PAT is only ever read server-side from `.env` — it's never sent to
  or exposed in the frontend.
- `.env` (with your real PAT) should never be committed to version control
  — only `.env.example` is checked in.
- Results are cached in-memory on the backend for 60 seconds to avoid
  hammering the Azure DevOps API; use the Refresh button to force a fresh
  pull.
