import io
import uuid
from datetime import date, timedelta

import pymupdf
import pytest
from PIL import Image
from sqlalchemy import func, select

from app.core.biomarkers import BY_ID as TESTS_BY_ID
from app.core.nutrients import BY_ID as NUTRIENTS_BY_ID
from app.core.report_foods import FOCUSES, HOLDS, STOPS
from app.models import Biomarker, Report, User
from app.services import file_worker, report_upload
from app.services.report_parser import UNITS, find_date, find_results, read_line
from tests.test_auth import register

URL = "/api/v1/reports"
ROWS = [
    ("Patient: Meera Sharma", "", "", ""),
    ("Collected on 12/03/2026", "", "", ""),
    ("Test", "Result", "Unit", "Reference Range"),
    ("Haemoglobin", "11.2 L", "g/dL", "12.0 - 15.0"),
    ("Vitamin D (25-OH)", "14.6", "ng/mL", "30 - 100"),
    ("Vitamin B12", "412", "pg/mL", "211 - 911"),
    ("Total Cholesterol", "212", "mg/dL", "< 200"),
    ("Creatinine", "0.8", "mg/dL", "0.5 - 1.1"),
]


def make_pdf(rows=ROWS, **save) -> bytes:
    with pymupdf.open() as doc:
        page = doc.new_page()
        for i, row in enumerate(rows):
            for x, text in zip((50, 220, 310, 400), row, strict=True):
                page.insert_text((x, 80 + i * 24), text, fontsize=11)
        return doc.tobytes(**save)


def make_image(kind="PNG", tilt=0.0) -> bytes:
    with pymupdf.open(stream=make_pdf(), filetype="pdf") as doc:
        pixels = doc[0].get_pixmap(dpi=200)
    out = io.BytesIO()
    Image.frombytes("RGB", (pixels.width, pixels.height), pixels.samples).rotate(tilt, fillcolor="white").save(out, kind)
    return out.getvalue()


def upload(client, data: bytes):
    return client.post(f"{URL}/upload", content=data, headers={"Content-Type": "application/octet-stream"})


def answers(body, **changes):
    fields = ("test", "value", "unit", "ref_low", "ref_high")
    return {"collected_on": body["collected_on"], "results": [{f: r[f] for f in fields} for r in body["results"]]} | changes


@pytest.mark.parametrize(("line", "expected"), [
    ("Haemoglobin 11.2 g/dL 12.0 - 15.0", ("haemoglobin", 11.2, "g/dL", 12, 15, False)),
    ("1. Hemoglobin (Hb) : 11.2 L gm/dl 12.0–15.0", ("haemoglobin", 11.2, "g/dL", 12, 15, False)),
    ("Hemoglobin (Photometry) 13.1g/dL 12 to 15", ("haemoglobin", 13.1, "g/dL", 12, 15, False)),
    ("25-OH Vitamin D (Total) 14.6 ng/mL 30-100", ("vitamin_d", 14.6, "ng/mL", 30, 100, False)),
    ("VITAMIN D, 25 HYDROXY, SERUM 14.6 ng/mL", ("vitamin_d", 14.6, "ng/mL", None, None, False)),
    ("Vitamin B-12 level 412 211 - 911 pg/mL", ("vitamin_b12", 412, "pg/mL", 211, 911, False)),
    ("Serum Ferritin 9.5 µg/L 13 - 150", ("ferritin", 9.5, "µg/L", 13, 150, False)),
    ("S. Iron 45 ug/dl 50-170", ("iron", 45, "µg/dL", 50, 170, False)),
    ("Total Iron Binding Capacity 410 µg/dL 250 - 450", ("tibc", 410, "µg/dL", 250, 450, False)),
    ("HbA1c 5.4 % Up to 5.6", ("hba1c", 5.4, "%", None, 5.6, False)),
    ("HDL Cholesterol 52 mg/dL > 40", ("hdl", 52, "mg/dL", 40, None, False)),
    ("Triglycerides 1,250 mg/dL <150", ("triglycerides", 1250, "mg/dL", None, 150, False)),
    ("* Ferritin 22 ng/mL 13-150", ("ferritin", 22, "ng/mL", 13, 150, False)),
    ("• 1. Zinc 80 µg/dL 60-120", ("zinc", 80, "µg/dL", 60, 120, False)),
    ("* Glycated Haemoglobin (HBA1C ) 5.1 % Non-diabetic: <= 5.6 %", ("hba1c", 5.1, "%", None, 5.6, False)),
    # The band the lab names as normal is used. With several bands the person is asked to look.
    ("Vitamin D 14.6 ng/mL Deficient <20 Sufficient 30-100", ("vitamin_d", 14.6, "ng/mL", 30, 100, True)),
    ("Vitamin D 14.6 ng/mL Deficiency: <20 Insufficiency: 20-30 Sufficiency: 30-100 Toxicity: >100", ("vitamin_d", 14.6, "ng/mL", 30, 100, True)),
    ("HbA1c 6.1 % Normal: <5.7 Prediabetes: 5.7-6.4 Diabetes: >=6.5", ("hba1c", 6.1, "%", None, 5.7, True)),
    ("Total Cholesterol 212 mg/dL <200 Desirable", ("total_cholesterol", 212, "mg/dL", None, 200, False)),
    ("Total Cholesterol 212 mg/dL Desirable: <200", ("total_cholesterol", 212, "mg/dL", None, 200, False)),
    # Names after their ranges, or a name that is not exactly normal, stay empty.
    ("Vitamin D 14.6 ng/mL <20 Deficient 30-100 Sufficient >100 Toxic", ("vitamin_d", 14.6, "ng/mL", None, None, True)),
    ("LDL Cholesterol 120 mg/dL Near optimal 100-129", ("ldl", 120, "mg/dL", None, None, True)),
    ("HbA1c 6.8 % Diabetic: >=6.5", ("hba1c", 6.8, "%", None, None, True)),
    # Anything doubtful becomes a gap for the person to fill.
    ("Haemoglobin 13 g/dL M: 13-17 F: 12-15", ("haemoglobin", 13, "g/dL", None, None, True)),
    ("Haemoglobin 13 g/dL Male 13-17", ("haemoglobin", 13, "g/dL", None, None, True)),
    ("Vitamin D <3.0 ng/mL 30-100", ("vitamin_d", None, "ng/mL", 30, 100, True)),
    ("Haemoglobin 12.0 - 15.0 g/dL 11.2", ("haemoglobin", None, "g/dL", 12, 15, True)),
    ("Haemoglobin 1l.2 g/dL 12.0 - 15.0", ("haemoglobin", None, None, None, None, True)),
    ("Haemoglobin 11 .2 g/dL 12.0 - 15.0", ("haemoglobin", None, "g/dL", 12, 15, True)),
    ("Haemoglobin 11.2 10.9 g/dL 12.0 - 15.0", ("haemoglobin", 11.2, "g/dL", 12, 15, True)),
    ("Vitamin B12 412 ng/mL 211-911", ("vitamin_b12", 412, None, 211, 911, True)),
])
def test_result_lines(line, expected):
    found = read_line(line)
    assert (found.test, found.value, found.unit, found.ref_low, found.ref_high, found.unclear) == expected
    assert found.source_line == line


@pytest.mark.parametrize("line", [
    "Vitamin D level less than 20 ng/mL indicates deficiency", "Vitamin D 1,25 Dihydroxy 40 pg/mL 20-79", "Vitamin D2 4 ng/mL",
    "LDL / HDL Ratio 2.1", "Total Cholesterol/HDL Ratio 4.2", "Albumin (Urine) 12 mg/L", "Calcium (Ionised) 1.2 mmol/L 1.1-1.3",
    "VLDL Cholesterol 22 mg/dL", "Mean Corpuscular Hemoglobin 28 pg 27-32", "Haemoglobin Pending", "Iron", "Iron rich foods 3 times a week",
    "Glucose (Random) 110 mg/dL", "Creatinine 0.8 mg/dL", "",
    "* Glycosylated hemoglobin is proportional to mean plasma glucose level during previous 6-12 weeks.", "* Approximate mean plasma glucose 99 mg/dL <111", "*",
])
def test_other_lines_are_ignored(line):
    assert read_line(line) is None


def test_two_different_values_are_marked_unclear():
    found = find_results(["Ferritin 9.5 ng/mL 13-150", "Ferritin 22 ng/mL 13-150"])
    assert len(found) == 1 and found[0].value == 9.5 and found[0].unclear


def test_dates():
    today = date(2026, 12, 28)
    assert find_date(["Reported: 14/03/2026", "Sample Collected 12-Mar-2026 09:10"], today) == date(2026, 3, 12)
    assert find_date(["Report date 2026-03-14"], today) == date(2026, 3, 14)
    assert find_date(["DOB 01/02/1990", "Reported 01/02/2090", "Collected 45/13/2026"], today) is None


def test_catalogue_is_consistent():
    for test in TESTS_BY_ID.values():
        assert set(test.units) <= set(UNITS), test.id
    for focus in FOCUSES:
        assert set(focus.tests) <= set(TESTS_BY_ID) and focus.nutrient in NUTRIENTS_BY_ID, focus.id
    assert set(HOLDS) <= {f.id for f in FOCUSES} and {t for tests in HOLDS.values() for t in tests} | set(STOPS) <= set(TESTS_BY_ID)


def test_pdf_is_read_checked_and_explained(client, db):
    register(client)
    response = upload(client, make_pdf())
    assert response.status_code == 201, response.text
    body = response.json()
    assert body["read_by"] == "text" and body["collected_on"] == "2026-03-12" and body["checked"] is False
    assert [(r["test"], r["value"]) for r in body["results"]] == [
        ("haemoglobin", 11.2), ("vitamin_d", 14.6), ("vitamin_b12", 412), ("total_cholesterol", 212)
    ]
    # Nothing is explained before the numbers are checked.
    assert all(r["status"] is None and r["summary"] is None for r in body["results"]) and body["notes"] == []
    assert client.get(URL).json()[0]["outside_count"] is None

    changed = answers(body)
    changed["results"][1]["value"] = 41.6
    changed["results"].append({"test": "zinc", "value": 80, "unit": "µg/dL"})
    saved = client.put(f"{URL}/{body['id']}", json=changed)
    assert saved.status_code == 200, saved.text
    results = {r["test"]: r for r in saved.json()["results"]}
    assert {t: r["status"] for t, r in results.items()} == {
        "haemoglobin": "below", "vitamin_d": "within", "vitamin_b12": "within", "total_cholesterol": "above", "zinc": "no_range"
    }
    assert results["zinc"]["source_line"] is None and "Vitamin D (25-OH)" in results["vitamin_d"]["source_line"]
    assert client.get(f"{URL}/{body['id']}").json() == saved.json()
    assert client.get(URL).json()[0] | {"created_at": 0} == {
        "id": body["id"], "created_at": 0, "collected_on": "2026-03-12", "checked": True, "result_count": 5, "outside_count": 2
    }

    # Only the result lines are stored, never the name on the report.
    assert not any("Meera" in (b.source_line or "") for b in db.scalars(select(Biomarker)))
    assert client.delete(f"{URL}/{body['id']}").status_code == 204
    assert client.get(f"{URL}/{body['id']}").status_code == 404
    assert db.scalar(select(func.count()).select_from(Biomarker)) == 0


@pytest.mark.parametrize(("kind", "tilt"), [("PNG", 0), ("JPEG", 0.8), ("PDF", 0)])
def test_scans_are_read_with_ocr(client, kind, tilt):
    register(client)
    body = upload(client, make_image(kind, tilt)).json()
    assert body["read_by"] == "ocr"
    found = {r["test"]: (r["value"], r["unit"], r["ref_low"], r["ref_high"]) for r in body["results"]}
    assert found["haemoglobin"] == (11.2, "g/dL", 12, 15)
    assert found["vitamin_d"] == (14.6, "ng/mL", 30, 100)
    assert found["vitamin_b12"] == (412, "pg/mL", 211, 911)


def test_bad_files_are_refused_and_nothing_is_saved(client, db):
    register(client)
    locked = make_pdf(encryption=pymupdf.PDF_ENCRYPT_AES_256, user_pw="secret", owner_pw="secret")
    with pymupdf.open() as doc:
        for _ in range(21):
            doc.new_page()
        long = doc.tobytes()
    cases = [
        (b"", 415, "PDF, JPG or PNG"), (b"<html>hello</html>", 415, "PDF, JPG or PNG"), (b"MZ\x90program", 415, "PDF, JPG or PNG"),
        (b"%PDF-1.7 broken", 422, "damaged"), (b"\xff\xd8\xff broken", 422, "damaged"), (locked, 422, "password"),
        (long, 422, "20 pages"), (make_pdf([("Creatinine", "0.8", "mg/dL", "0.5 - 1.1")] * 3), 422, "Nothing was saved"),
        (b"%PDF-" + b"0" * report_upload.MAX_BYTES, 413, "10 MB"),
    ]
    for data, status, message in cases:
        response = upload(client, data)
        assert response.status_code == status and message in response.json()["error"]["message"], message
    assert db.scalar(select(func.count()).select_from(Report)) == 0


def test_slow_files_are_stopped(client, monkeypatch):
    register(client)
    monkeypatch.setattr(report_upload, "TIMEOUT_SECONDS", 0.01)
    response = upload(client, make_pdf())
    assert response.status_code == 422 and "too long" in response.json()["error"]["message"]


def test_uploads_are_limited(client):
    register(client)
    codes = [upload(client, b"nope").status_code for _ in range(11)]
    assert codes == [415] * 10 + [429]


def test_reader_gets_no_secrets():
    assert not {"DATABASE_URL", "JWT_SECRET"} & set(file_worker.ENV)


def test_reports_are_private(new_client, db):
    owner, stranger, visitor = new_client(), new_client(), new_client()
    register(owner)
    register(stranger, email="ravi@example.com")
    body = upload(owner, make_pdf()).json()
    url = f"{URL}/{body['id']}"
    assert stranger.get(URL).json() == []
    for client, status in ((stranger, 404), (visitor, 401)):
        assert client.get(url).status_code == status
        assert client.put(url, json=answers(body)).status_code == status
        assert client.delete(url).status_code == status
    assert upload(visitor, make_pdf()).status_code == 401
    assert owner.get(f"{URL}/{uuid.uuid4()}").status_code == 404
    assert owner.get(url).status_code == 200
    db.delete(db.scalar(select(User).where(User.email == "asha@example.com")))
    db.flush()
    assert db.scalar(select(func.count()).select_from(Report)) == 0


def test_checked_numbers_are_validated(client):
    register(client)
    body = upload(client, make_pdf()).json()
    url, good = f"{URL}/{body['id']}", {"test": "iron", "value": 45, "unit": "µg/dL", "ref_low": 50, "ref_high": 170}
    for bad in (
        {"value": None}, {"value": -1}, {"value": 1e9}, {"unit": "kg"}, {"ref_low": 200}, {"test": "creatinine"}, {"extra": 1},
    ):
        assert client.put(url, json=answers(body, results=[good | bad])).status_code == 422, bad
    assert client.put(url, json=answers(body, results=[good, good])).status_code == 422
    assert client.put(url, json=answers(body, results=[])).status_code == 422
    assert client.put(url, json=answers(body, collected_on=str(date.today() + timedelta(days=5)))).status_code == 422
    assert client.get(url).json() == body


def add_report(client, day, *results, check=True):
    body = upload(client, make_pdf()).json()
    if check:
        response = client.put(f"{URL}/{body['id']}", json={"collected_on": day, "results": list(results)})
        assert response.status_code == 200, response.text
    return body["id"]


def test_progress_uses_only_checked_dated_results_in_one_unit(new_client):
    owner, stranger = new_client(), new_client()
    register(owner)
    register(stranger, email="ravi@example.com")
    assert owner.get(f"{URL}/progress").json() == {"series": [], "unchecked": 0, "undated": 0}
    iron, sugar = {"test": "iron", "unit": "µg/dL", "ref_low": 50, "ref_high": 170}, {"test": "hba1c", "unit": "%"}
    late = add_report(owner, "2026-06-29", iron | {"value": 62.5}, sugar | {"value": 5.3})
    early = add_report(owner, "2026-03-12", iron | {"value": 45}, sugar | {"value": 34, "unit": "mmol/mol"})
    add_report(owner, "2026-03-12", iron | {"value": 45})  # the same report again
    add_report(owner, None, iron | {"value": 99})
    add_report(owner, None, check=False)
    body = owner.get(f"{URL}/progress").json()
    assert (body["unchecked"], body["undated"]) == (1, 1)
    assert [(s["test"], s["unit"]) for s in body["series"]] == [("iron", "µg/dL")]  # HbA1c units differ, so no chart
    assert [(p["report_id"], p["date"], p["value"], p["status"]) for p in body["series"][0]["points"]] == [
        (early, "2026-03-12", 45, "below"), (late, "2026-06-29", 62.5, "within")
    ]
    assert stranger.get(f"{URL}/progress").json()["series"] == []
    assert new_client().get(f"{URL}/progress").status_code == 401
