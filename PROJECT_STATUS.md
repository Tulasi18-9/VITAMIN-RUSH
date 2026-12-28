# Project status

Last updated: 2026-12-28. **Phases 1 to 4 are complete. Phase 5 has not started; wait for the owner to ask for it.**

## Phases

| Phase | Scope | Status |
|---|---|---|
| 1 | Setup, backend foundation, database, design system, landing page, dashboard shell | Done |
| 2 | Registration, login, protected routes, profile and dietary preferences | Done |
| 3 | Nutrition database, food explorer, comparison, recommendations, swap engine | Done |
| 4 | Report upload, PDF and OCR extraction, biomarker education | Done |
| 5 | Assistant, meal planner, grocery list, food scanner | Next |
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
- Tables are added in the phase that needs them. So far: `users`, `health_profiles`, `food_allergies`, `food_items`, `food_nutrients`, `reports`, `biomarkers`.
- **Login sessions:** JWT in an HttpOnly, SameSite=Lax cookie, 7 days. Safer than browser storage for health data. The website and API must share a site in production, so Phase 7 needs an `/api` rewrite on the frontend host.
- Logging out raises `users.token_version`, which ends that person's sessions on every device.
- `PUT /profile/me` replaces the whole profile. Unanswered questions are stored as NULL.
- A profile counts as complete with an age, a diet and at least one goal.
- Diet, restriction and goal ids are defined in both `backend/app/schemas/profile.py` and `frontend/src/utils/profileOptions.js`. Change them together.
- **Food data:** USDA values are copied by id, never typed in. A nutrient the source does not list is stored as missing, never as zero.
- **Values that are probably too high for India** are listed in `food_items.fortified`. They are shown with a `*` and never used for suggestions or swaps. Most come from vitamins or minerals added in the US. Paneer is listed too, because USDA's recipe seems to leave the whey in, which overstates its sugar, carbohydrate, calories and B vitamins.
- Daily percentages use US FDA Daily Values as a general reference, not personal needs.
- **Suggestions are plain rules, no AI.** A suggested food gives at least 10% of the daily value per portion. A swap keeps at least half of the matched nutrients.
- Cost levels are our own guess: 1 low, 2 medium, 3 high. A weekly budget under Rs 1000 suggests low cost only, and under Rs 2500 up to medium.
- When diet, allergen, salt or sugar data is missing, the food is treated as unsuitable. "High" salt and sugar use UK Food Standards Agency limits.
- **Report privacy:** the file is held in memory only. The file, its name and its full text are never stored. We keep the results, the line each came from and the date.
- Uploads are sent as the raw file, not as a form, because form uploads can spill onto the disk.
- Each file is read by a separate process with a 45 second limit and no access to secrets. PyMuPDF is not safe to use from several threads, and a damaged file must not stop the API.
- **No result is explained until the person has checked the numbers.** Results are only compared with the printed range. When a line is unclear, the value or range is left empty and marked.
- PyMuPDF is pinned to 1.28.2. Version 2 adds about 160 MB of packages we do not need. It also covers what `pdfplumber` and a separate Tesseract would do. Its AGPL licence means a public site must offer its source code.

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

## Phase 3 delivered

- `GET /foods`, `/foods/meta`, `/foods/suggestions`, `/foods/compare`, `/foods/{id}`, `/foods/{id}/swaps`. With login: `/foods/barcode/{code}` and `/recommendations`.
- Migration `0003`: `food_items` and `food_nutrients`. 129 foods with up to 24 nutrients each.
- Search in English and Indian names with typo correction, filters, sorting by nutrient, food pages with adjustable portions, comparison of two to four foods, swaps, and suggestions based on the profile.
- Barcode lookup through Open Food Facts, kept for 30 days.

## Phase 4 delivered

- `POST /reports/upload`, `GET /reports`, `GET /reports/tests`, `GET /reports/{id}`, `PUT /reports/{id}` (save checked numbers), `DELETE /reports/{id}`. All but `/reports/tests` need login.
- Migration `0004`: `reports` and `biomarkers`.
- PDF, JPG and PNG up to 10 MB, 20 pages or 6 scanned pages. 25 tests are recognised.
- Upload, check, results and history pages, with delete. Results below the range link to foods with that nutrient when that makes sense.

## Known limitations

- Report reading has only been tested with made-up reports. Real lab layouts vary, so some results may be missed. People can add those by hand.
- Only English reports. Each result must be on one line with its name. Blurry, sideways or strongly tilted photos may fail. HEIC photos are not supported.
- A range with bands or separate ranges for men and women is left empty for the person to fill in.
- Numeric report dates are read day first.
- There is no chart of results over time yet.
- Ragi, poha and soya chunks are missing because no reliable free data was found.
- USDA values and recipes are American. Local varieties and home cooking differ.
- Allergy checks use typical recipes. They cannot replace reading the label. Packaged products are never cleared for people with allergies.
- There is no live price data. Only packaged products have photos; other foods show an icon.
- No forgotten-password email, email verification, password change or account deletion yet.
- The login limit is kept in memory, so it resets when the server restarts and assumes one server process. Behind a hosting proxy, Uvicorn must be told to trust the proxy's address headers.
- The 3D library is about 245 kB compressed. It loads separately, after the page, and is skipped for people who prefer reduced motion.
- The browser console shows a harmless `THREE.Clock` deprecation warning that comes from React Three Fiber.
- `docker-compose.yml` and a Neon connection have not been tested.
- The `embedded-postgres` package is labelled beta by its author. It is only used for local development.
- Recharts is added in the phase that uses it.
- Ollama is not installed. It is optional in Phase 5.
