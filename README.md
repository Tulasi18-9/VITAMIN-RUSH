# Vitamin Rush

**From Report to Plate.** A nutrition and wellness platform that connects report education, food discovery and meal planning.

Vitamin Rush is for education only. It does not diagnose, prescribe or replace a qualified healthcare professional.

Live website: https://vitamin-rush.onrender.com (the first visit after a quiet time takes about a minute)

Current progress: see [PROJECT_STATUS.md](PROJECT_STATUS.md).

## Run it

You need [Node.js](https://nodejs.org) 22.12 or newer, plus either [uv](https://docs.astral.sh/uv/) (recommended, it fetches Python itself) or Python 3.13. PostgreSQL is included, so there is nothing else to install.

```powershell
npm run setup   # first time only
npm run dev     # database, migrations, food data, API and website
```

- Website: http://localhost:5173
- API documentation: http://127.0.0.1:8000/docs

Press `Ctrl+C` to stop. Local data stays in `.pgdata/`.

After pulling changes from a new phase, run `npm run setup` again. It adds new packages and settings and keeps your data.

## Test it

The backend tests need the database, so keep `npm run dev` (or `npm run db`) running in another terminal. They use a separate `vitamin_rush_test` database.

```powershell
npm run test:backend
npm run test:frontend
npm run build
```

## Change the database

After editing or adding a model (new models must be imported in `backend/app/models/__init__.py`):

```powershell
node scripts/run-python.mjs -m alembic revision --autogenerate -m "describe the change"
npm run migrate
```

Read the generated file before applying it.

## Food data

`npm run dev` loads `data/foods.json` into the database each time it starts. To load it by hand, run `npm run seed`. Running it again updates foods and never duplicates them.

To add or change a food, edit `data/food_selection.psv`, then follow the steps at the top of `scripts/build_foods.py`. Nutrition values are always copied from the source. Never type them in.

| Source | Used for | Licence |
|---|---|---|
| [USDA FoodData Central](https://fdc.nal.usda.gov) | The 129 built-in foods | Public domain |
| [Open Food Facts](https://world.openfoodfacts.org) | Barcode lookup, needs internet | Open Database License; credit is shown on each product. Photos are CC BY-SA. |

## Lab reports

Reports are read on the server with no outside service. PDFs with real text are read directly. Scans and photos use the Tesseract engine built into PyMuPDF, so there is nothing to install. Its English language file is in `data/tessdata` (Apache 2.0, from [tessdata_fast](https://github.com/tesseract-ocr/tessdata_fast)).

The tests it knows are listed in `backend/app/core/biomarkers.py`. Never add reference ranges there: only the range printed on a report may be used.

PyMuPDF is free under the AGPL licence. If you host the app publicly, its source code must be available to the people who use it. A public GitHub repository linked from the website is the usual way.

## Food scanner

Photos are read on the server with Google's AIY food model (Apache 2.0), stored in `data/food_model` with its licence. There is nothing to install. Its labels are matched to our foods in `backend/app/services/scanner.py`. Photos are never saved.

## Assistant and Ollama

The assistant works without any AI model. If you want friendlier wording, install [Ollama](https://ollama.com) (free, runs on your computer), run `ollama pull llama3.2:3b`, then set `OLLAMA_URL=http://127.0.0.1:11434` in `.env` and restart. If Ollama is off or changes the facts, the normal answer is shown.

## Tracking

Meals, water and habits are saved by date. The weekly charts and streaks are worked out from those rows each time (`backend/app/services/tracking.py`), so there are no stored totals to go out of date. Never fill a missing day with zero.

## Put it online for free

One free [Render](https://render.com) service runs the API and serves the website. The database is on [Neon](https://neon.com). `render.yaml` holds all the settings.

1. **GitHub:** create a public repository and push this code to it.
2. **Neon:** sign up and create a project with PostgreSQL 17 in AWS Asia Pacific (Singapore). Open Connect, turn connection pooling off, and copy the connection string. Treat it like a password.
3. **Render:** sign up, choose New, then Blueprint, and pick the repository. Paste the connection string as `DATABASE_URL` and the GitHub address of the code as `VITE_SOURCE_URL`. Render makes the login secret itself.
4. Wait for the first build, then open the address Render shows.

After that, every push to `main` updates the website. Database changes and the food list are applied at each start.

What free means:

- The website sleeps after 15 minutes without visitors. The next visit takes about a minute.
- The server has 512 MB of memory and a small share of a processor, so scanned reports are slower than on your computer. A long scan may pass the 45 second limit.
- Neon gives 1 GB of storage and 100 compute hours a month, and does not expire.
- Free plans can change. Check both websites before you rely on them.

GitHub runs all tests on every push (`.github/workflows/test.yml`).

## Settings

`npm run setup` creates `.env` from `.env.example`. Never commit `.env`.

| Name | Purpose |
|---|---|
| `JWT_SECRET` | Signs login sessions, 32 characters or more. Changing it logs everyone out. |
| `SESSION_DAYS` | Optional, how long a login lasts. Default 7. |
| `DATABASE_URL` | PostgreSQL connection. Paste a Neon connection string here to use Neon instead of the local database. |
| `ENVIRONMENT` | `development`, `test` or `production`. Production cookies need HTTPS. |
| `CORS_ORIGINS` | Websites allowed to call the API, separated by commas |
| `OLLAMA_URL`, `OLLAMA_MODEL` | Optional, see above. Empty means Ollama is not used. |
| `VITE_SOURCE_URL` | Optional, set when building. Shows a source code link in the footer. |
| `VITE_API_URL` | Optional, set when building the frontend if the API is on another domain. Must end in `/api/v1`. |

## Layout

```
backend/app/api/v1     endpoints, one router per feature
backend/app/services   business logic
backend/app/models     database tables
backend/app/schemas    request and response shapes
backend/alembic        database migrations
frontend/src/pages       one file per route
frontend/src/components  reusable UI, grouped by feature
frontend/src/services    API calls
frontend/src/styles      design tokens (all brand colours)
data                     food list, nutrition values, OCR language file and food photo model
render.yaml              free hosting settings
scripts                  setup, development and food data commands
```

## Licence

The code is free under the [GNU AGPL v3](LICENSE), the same licence as PyMuPDF. Food data, the OCR language file and the food photo model keep their own licences, listed above.

## Conventions

- Endpoints live under `/api/v1`.
- Every error is `{"error": {"code", "message", "details"}}`. The one exception is `/health/ready`, which returns its normal body with status 503.
- Login uses a JWT in an HttpOnly cookie, so page scripts cannot read it. Protect an endpoint with `CurrentUser` from `backend/app/api/deps.py`, and always filter personal data by that user.
- Protect a page by placing its route inside `MembersOnly` in `frontend/src/App.jsx`.
- Unfinished features are never shown as working. Add a module to `frontend/src/utils/modules.js` only when it works.
- Missing nutrition data is shown as missing, never as zero.
