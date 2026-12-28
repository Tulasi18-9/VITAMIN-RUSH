# Vitamin Rush

**From Report to Plate.** A nutrition and wellness platform that connects report education, food discovery and meal planning.

Vitamin Rush is for education only. It does not diagnose, prescribe or replace a qualified healthcare professional.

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

## Settings

`npm run setup` creates `.env` from `.env.example`. Never commit `.env`.

| Name | Purpose |
|---|---|
| `JWT_SECRET` | Signs login sessions, 32 characters or more. Changing it logs everyone out. |
| `SESSION_DAYS` | Optional, how long a login lasts. Default 7. |
| `DATABASE_URL` | PostgreSQL connection. Paste a Neon connection string here to use Neon instead of the local database. |
| `ENVIRONMENT` | `development`, `test` or `production`. Production cookies need HTTPS. |
| `CORS_ORIGINS` | Websites allowed to call the API, separated by commas |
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
data                     food list and nutrition values
scripts                  setup, development and food data commands
```

## Conventions

- Endpoints live under `/api/v1`.
- Every error is `{"error": {"code", "message", "details"}}`. The one exception is `/health/ready`, which returns its normal body with status 503.
- Login uses a JWT in an HttpOnly cookie, so page scripts cannot read it. Protect an endpoint with `CurrentUser` from `backend/app/api/deps.py`, and always filter personal data by that user.
- Protect a page by placing its route inside `MembersOnly` in `frontend/src/App.jsx`.
- Unfinished features are never shown as working. Give a module a `path` in `frontend/src/utils/modules.js` only when it works.
- Missing nutrition data is shown as missing, never as zero.
