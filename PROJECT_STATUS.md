    # Project status

Last updated: 2026-12-28. **All seven phases are done and the app is online at https://vitamin-rush.onrender.com.**

## Phases

| Phase | Scope | Status |
|---|---|---|
| 1 | Setup, backend foundation, database, design system, landing page, dashboard shell | Done |
| 2 | Registration, login, protected routes, profile and dietary preferences | Done |
| 3 | Nutrition database, food explorer, comparison, recommendations, swap engine | Done |
| 4 | Report upload, PDF and OCR extraction, biomarker education | Done |
| 5 | Assistant, meal planner, grocery list, food scanner | Done |
| 6 | Meal and water tracking, charts, analytics | Done |
| 7 | Polish, testing, free deployment | Done |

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
- **Hosting: one free Render service plus Neon.** The API serves the built website, so login cookies stay on one site and no `/api` rewrite is needed. This replaces the idea of a separate frontend host.
- In production the API documentation is hidden, and every answer carries security headers. Inline scripts are blocked.
- The login limit counts by visitor address and email. Behind Render every visitor may share an address, which makes it a limit for each email. We do not trust address headers, because visitors can fake them.
- Local PostgreSQL 17 comes from the `embedded-postgres` npm package, because Docker and PostgreSQL are not installed on the development machine. Production uses Neon through `DATABASE_URL`.
- Tables are added in the phase that needs them. So far: `users`, `health_profiles`, `food_allergies`, `food_items`, `food_nutrients`, `reports`, `biomarkers`, `meal_plans`, `meal_plan_items`, `grocery_items`, `chat_sessions`, `chat_messages`, `meal_logs`, `water_logs`, `habit_logs`.
- **Login sessions:** JWT in an HttpOnly, SameSite=Lax cookie, 7 days. Safer than browser storage for health data.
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
- **Food ideas after a report are plain rules** in `backend/app/core/report_foods.py`. Only results outside the printed range count. With several such results, each food must fit all of them. No iron foods are shown when an iron result is high, and no foods at all when potassium or phosphorus is high. Tips never name a medicine or a dose.
- PyMuPDF is pinned to 1.28.2. Version 2 adds about 160 MB of packages we do not need. It also covers what `pdfplumber` and a separate Tesseract would do. Its AGPL licence means a public site must offer its source code.
- **The assistant answers with plain rules and our own food data.** Ollama is optional and only rewords an answer. A reworded answer that adds a number or a risky word is thrown away and the original is shown.
- Questions about medicine, supplement doses, diagnosis or emergencies get fixed replies that are never sent to a model.
- **Meal plans are built from hand-written meal patterns** in `backend/app/core/meals.py`, filtered by diet, allergies, restrictions and budget. Portions are typical sizes, sized in half steps to fit the daily guide when there is one.
- The grocery list gives a weight only for food bought as it is eaten. Cooked weights are not shopping weights.
- **The scanner never decides alone.** It shows its guesses with a match score, and nutrition appears only after the person confirms. Photos are never saved. They are read by a separate process, like reports.
- The scanner uses Google's AIY food model in `data/food_model`, run with LiteRT.
- **Charts and averages use only what a person logged.** A day without a log is a gap, never zero, and is left out of averages.
- Dates come from the person's own calendar, so a log late at night lands on the right day. Food can be logged for the last 60 days.
- **The daily guide is an estimate, not a target.** `backend/app/core/needs.py` works out a calorie range from age, gender, weight, height and usual day (Mifflin-St Jeor times an activity level, plus or minus 10%), and protein, calcium and iron from ICMR-NIN 2020. It keeps weight steady and is never a weight-loss plan.
- No guide is given outside ages 19 to 78 or when the result is under 1200 kcal. Iron is left out for women over 50, because the ICMR-NIN figure covers monthly blood loss.
- Without a guide, protein, carbohydrate, fat, fibre, iron and calcium are shown beside US FDA Daily Values.
- The water goal is chosen by the person. The app does not suggest one, because needs differ and some people must limit fluids.
- Streaks are worked out from the logs and never stored. Today does not break a streak until it is over.
- A logged food cannot be deleted from the food list, so nobody loses their history.
- Every chart shows one measure in one colour. Turmeric and leaf are too alike for some colour-blind people to share a chart.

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

## Phase 5 delivered

- `POST /meals/generate`, `GET /meals/weekly`, `POST /meals/replace`, `PUT /meals/items/{id}`, `POST /grocery`, `PATCH` and `DELETE /grocery/{id}`, `POST /assistant/chat`, `GET /assistant/sessions`, `GET` and `DELETE /assistant/sessions/{id}`, `POST /scanner/analyze`. All need login.
- Migration `0005`: meal plan, grocery and chat tables.
- Seven-day planner with four meals a day, swapping of a whole meal or one food, daily totals and a grocery list with ticks and own items.
- Assistant with saved chats that can be deleted, and links to the foods it mentions.
- Food scanner with confirmation, portion size and search by name when the guess is wrong.

## Phase 6 delivered

- `GET /tracking/day`, `POST /tracking/meals`, `PATCH` and `DELETE /tracking/meals/{id}`, `POST /tracking/water`, `DELETE /tracking/water/{id}`, `PUT /tracking/habits`, `PUT /tracking/goals`, `GET /analytics/weekly`. All need login.
- Migration `0006`: `meal_logs`, `water_logs`, `habit_logs` and `health_profiles.water_goal_ml`.
- Day view: four meals, one tap to log a planned meal, portions that can be corrected, water with undo and a personal goal, five habits.
- Week view: daily averages, a nutrient chart, a water chart, the same numbers as a table, meals and habits by day, streaks and most eaten foods.
- The dashboard shows today's real numbers. Food pages and the scanner can add a portion to today.

## Phase 7 delivered

- `PUT /auth/password` (logs out other devices) and `POST /auth/delete` (removes the person and everything saved).
- Website served by the API in production, security headers, compression, and a limit on sign-ups.
- Account section on the profile page, privacy page, source code link, and today's plan on the dashboard.
- Accessibility check of every page at desktop and phone size with axe, and fixes for what it found.
- `render.yaml` and a GitHub workflow that runs all tests.

## After phase 7

- Migration `0007`: gender, weight and height on the profile, all optional.
- Daily guide on the profile, planner and tracking pages, and meal plans with portions sized to it.
- `GET /reports/progress` and a progress chart on the reports page. It uses only checked results with a sample date, keeps units apart, spaces dates by real time, and never calls a change good or bad.
- `GET /reports/{id}/foods` and a "What to eat after this report" section on checked reports. `POST /meals/items` adds a suggested food to a saved plan.
- Migration `0008`: a meal plan can follow a report. `POST /meals/generate` takes an optional `report_id`, and "Different meal" keeps following it.

## Known limitations

- Report reading has been tested with made-up reports and one real report photo. Real lab layouts vary, so some results may be missed. People can add those by hand.
- Only English reports. Each result must be on one line with its name. Blurry, sideways or strongly tilted photos may fail. HEIC photos are not supported.
- When a report prints several bands on the result line, the one it names as normal is used. Bands with unclear names, and separate ranges for men and women, are left empty for the person to fill in.
- Numeric report dates are read day first.
- The scanner ranked 8 of 12 known dishes first in a small test with real photos. It does not know roti, naan, dosa or plain banana. It cannot measure portions or see hidden ingredients.
- The assistant understands common English food questions, not free conversation. Ollama rewording has only been tested with a simulated server.
- The daily guide does not cover pregnancy, breastfeeding or health conditions. The activity level is the person's own choice.
- Very active or large people may still get some days below their guide. The planner says so on those days.
- Percentages on food pages, suggestions and the weekly chart still use general US Daily Values, not the daily guide.
- Chats are kept until the person deletes them.
- Tracking only covers foods in our list and packaged foods found by barcode. Home recipes cannot be entered as one dish.
- Water inside food and other drinks is not added to the water total.
- A meal plan follows a report only when it is made from that report. Everyday foods are allowed a little more saturated fat than the suggestions, and a meal falls back to usual foods when nothing fits the results. Foods the person picks are not checked against the report.
- Food ideas after a report use the profile of the account owner, even when the report belongs to someone else.
- Ragi, poha and soya chunks are missing because no reliable free data was found.
- USDA values and recipes are American. Local varieties and home cooking differ.
- Allergy checks use typical recipes. They cannot replace reading the label. Packaged products are never cleared for people with allergies.
- There is no live price data. Only packaged products have photos; other foods show an icon.
- No forgotten-password email or email verification. Render's free plan blocks email sending. Someone who forgets their password cannot get back in.
- The login limit is kept in memory, so it resets when the server restarts and assumes one server process.
- The 3D library is about 245 kB compressed. It loads separately, after the page, and is skipped for people who prefer reduced motion.
- The browser console shows a harmless `THREE.Clock` deprecation warning that comes from React Three Fiber.
- `docker-compose.yml` has not been tested.
- The live site was checked once with a temporary account, on 2026-12-28. A one-page scanned report took about 6 seconds there. Longer scans have not been timed online.
- `neon env pull` points `.env` at the live database. Do not run it for local work.
- Optional extras from the original plan were not built: Nutrition DNA, What Can I Eat Today, challenges and recipes.
- Pillow 13.0.0 has one known flaw with no fixed version yet (GHSA-rr9w-vmjp-9cg9). It needs TIFF files and ImageMath, and the app uses neither. Update Pillow when a fix is out.
- The `embedded-postgres` package is labelled beta by its author. It is only used for local development.
- Ollama is not installed on the development machine. The assistant works without it.
