# Project status

Last updated: 2026-12-28. **Phases 1 and 2 are complete. Phase 3 has not started; wait for the owner to ask for it.**

## Phases

| Phase | Scope | Status |
|---|---|---|
| 1 | Setup, backend foundation, database, design system, landing page, dashboard shell | Done |
| 2 | Registration, login, protected routes, profile and dietary preferences | Done |
| 3 | Nutrition database, food explorer, comparison, recommendations, swap engine | Next |
| 4 | Report upload, PDF and OCR extraction, biomarker education | Not started |
| 5 | Assistant, meal planner, grocery list, food scanner | Not started |
| 6 | Meal and water tracking, charts, analytics | Not started |
| 7 | Polish, testing, free deployment | Not started |

## Decisions

- **Palette: Turmeric & Curry Leaf.** Replaces the colours in the original specification. Tokens are in `frontend/src/styles/index.css`.

| Role | Name | Hex |
|---|---|---|
| Primary background | forest | `#1E2614` |
| Primary accent | turmeric | `#F5B82E` |
| Secondary accent | leaf | `#9CC36A` |
| Light background | cream | `#FBF6E6` |
| Deep accent | curry | `#4B6B2A` |
| Highlight | saffron | `#FFE08A` |

- Do not use turmeric, leaf or saffron as text on cream: the contrast is too low.
- Local PostgreSQL 17 comes from the `embedded-postgres` npm package, because Docker and PostgreSQL are not installed on the development machine. Production uses Neon through `DATABASE_URL`.
- Tables are added in the phase that needs them. So far: `users`, `health_profiles`, `food_allergies`.
- **Login sessions:** JWT in an HttpOnly, SameSite=Lax cookie, 7 days. Safer than browser storage for health data. The website and API must share a site in production, so Phase 7 needs an `/api` rewrite on the frontend host.
- Logging out raises `users.token_version`, which ends that person's sessions on every device.
- `PUT /profile/me` replaces the whole profile. Unanswered questions are stored as NULL.
- A profile counts as complete with an age, a diet and at least one goal.
- Diet, restriction and goal ids are defined in both `backend/app/schemas/profile.py` and `frontend/src/utils/profileOptions.js`. Change them together.

## Phase 1 delivered

- FastAPI app with settings, CORS, a shared error format, `GET /api/v1/health` and `GET /api/v1/health/ready`.
- Migration `0001`: `users` table with unique, lowercase email.
- Landing page: 3D hero with a flat fallback, how it works, features, nutrient explorer, AI limits, FAQ, footer.
- Dashboard shell with empty states and live server and database status.
- One-command setup and development scripts.

## Phase 2 delivered

- `POST /auth/register`, `POST /auth/login`, `POST /auth/logout`, `GET /auth/session`, `GET /profile/me`, `PUT /profile/me`.
- Argon2id password hashing, a limit of 10 failed logins in 15 minutes, and rejection of changes sent from other websites.
- Migration `0002`: `health_profiles`, `food_allergies` and `users.token_version`.
- Login, registration and profile pages; protected dashboard; log out.

## Known limitations

- No forgotten-password email, email verification, password change or account deletion yet.
- Allergies and restrictions are only stored for now. Phase 3 must use them to filter foods.
- The login limit is kept in memory, so it resets when the server restarts and assumes one server process. Behind a hosting proxy, Uvicorn must be told to trust the proxy's address headers.
- The 3D library is about 245 kB compressed. It loads separately, after the page, and is skipped for people who prefer reduced motion.
- The browser console shows a harmless `THREE.Clock` deprecation warning that comes from React Three Fiber.
- `docker-compose.yml` and a Neon connection have not been tested.
- The `embedded-postgres` package is labelled beta by its author. It is only used for local development.
- Recharts is added in the phase that uses it.
- Ollama and Tesseract are not installed. They matter in Phases 4 and 5.
