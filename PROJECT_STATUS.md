# Project status

Last updated: 2026-12-28. **Phase 1 is complete. Phase 2 has not started; wait for the owner to ask for it.**

## Phases

| Phase | Scope | Status |
|---|---|---|
| 1 | Setup, backend foundation, database, design system, landing page, dashboard shell | Done |
| 2 | Registration, login, protected routes, profile and dietary preferences | Next |
| 3 | Nutrition database, food explorer, comparison, recommendations, swap engine | Not started |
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
- Tables are added in the phase that needs them. Only `users` exists so far.

## Phase 1 delivered

- FastAPI app with settings, CORS, a shared error format, `GET /api/v1/health` and `GET /api/v1/health/ready`.
- Migration `0001`: `users` table with unique, lowercase email.
- Landing page: 3D hero with a flat fallback, how it works, features, nutrient explorer, AI limits, FAQ, footer.
- Dashboard shell with empty states and live server and database status.
- One-command setup and development scripts.

## Known limitations

- No accounts yet. Get Started opens the dashboard preview, which is public and holds no personal data.
- The 3D library is about 245 kB compressed. It loads separately, after the page, and is skipped for people who prefer reduced motion.
- The browser console shows a harmless `THREE.Clock` deprecation warning that comes from React Three Fiber.
- `docker-compose.yml` and a Neon connection have not been tested.
- The `embedded-postgres` package is labelled beta by its author. It is only used for local development.
- React Hook Form, Zod, Recharts, Argon2 and JWT packages are added in the phases that use them.
- Ollama and Tesseract are not installed. They matter in Phases 4 and 5.
