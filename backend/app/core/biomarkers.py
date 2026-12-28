"""Lab tests the app can recognise and explain.

There are no reference ranges here on purpose. Ranges differ between labs, so only the printed one is ever used.
"""

from typing import NamedTuple


class LabTest(NamedTuple):
    id: str
    label: str
    names: str  # regular expression for the names labs print
    units: tuple[str, ...]
    about: str
    nutrient: str | None = None  # food nutrient worth exploring when the value is under the printed range


_CHOLESTEROL = r"(?:[\s-]*(?:cholesterol|chol\.?|c))?"
TESTS = (
    LabTest("vitamin_d", "Vitamin D (25-OH)",
            r"(?:vitamin|vit\.?)[\s-]*d3?|25[\s-]*(?:oh|hydroxy)[\s-]*(?:vitamin|vit\.?)[\s-]*d3?|25[\s-]*hydroxycholecalciferol",
            ("ng/mL", "nmol/L"), "Vitamin D helps the body absorb calcium. Sunlight on skin is a main source, and few foods contain much.", "vitamin_d"),
    LabTest("vitamin_b12", "Vitamin B12", r"(?:vitamin|vit\.?)[\s-]*b[\s-]*12|cyanocobalamin|cobalamin", ("pg/mL", "pmol/L", "ng/L"),
            "Vitamin B12 helps keep nerve and blood cells healthy. It is found naturally in milk, eggs, fish and meat.", "vitamin_b12"),
    LabTest("folate", "Folate (B9)", r"folate|folic[\s-]*acid|(?:vitamin|vit\.?)[\s-]*b[\s-]*9", ("ng/mL", "nmol/L", "µg/L"),
            "Folate helps the body make new cells. Dals, beans and leafy greens contain it.", "folate"),
    LabTest("ferritin", "Ferritin", r"ferritin", ("ng/mL", "µg/L"),
            "Ferritin is a protein that stores iron. It can also rise for reasons other than iron, such as an infection.", "iron"),
    LabTest("iron", "Iron", r"iron", ("µg/dL", "µmol/L"),
            "This is the iron moving through the blood. It changes through the day and after meals.", "iron"),
    LabTest("tibc", "Iron binding capacity (TIBC)", r"(?:total[\s-]*)?iron[\s-]*binding[\s-]*capacity|tibc", ("µg/dL", "µmol/L"),
            "TIBC shows how much iron the blood could carry. It is read together with iron and ferritin."),
    LabTest("transferrin_saturation", "Transferrin saturation", r"(?:%\s*)?transferrin[\s-]*saturation|iron[\s-]*saturation", ("%",),
            "This is the share of iron-carrying protein that is in use. It is read together with other iron tests."),
    LabTest("haemoglobin", "Haemoglobin", r"ha?emoglobin|hgb|hb", ("g/dL", "g/L"),
            "Haemoglobin carries oxygen in red blood cells. Iron, B12 and folate all help make it, and many other things affect it.", "iron"),
    LabTest("haematocrit", "Haematocrit (PCV)", r"ha?ematocrit|packed[\s-]*cell[\s-]*volume|pcv|hct", ("%",),
            "Haematocrit is the share of blood made up of red blood cells."),
    LabTest("mcv", "Red cell size (MCV)", r"mcv|mean[\s-]*(?:corpuscular|cell)[\s-]*volume", ("fL",),
            "MCV is the average size of red blood cells. It is read together with haemoglobin and other tests."),
    LabTest("calcium", "Calcium", r"(?:total[\s-]*)?calcium", ("mg/dL", "mmol/L"),
            "Calcium supports bones, muscles and nerves. The body controls the blood level closely, so it does not show how much calcium you eat."),
    LabTest("magnesium", "Magnesium", r"magnesium", ("mg/dL", "mmol/L", "mEq/L"),
            "Magnesium helps muscles and nerves work. Nuts, seeds, whole grains and greens contain it.", "magnesium"),
    LabTest("phosphorus", "Phosphorus", r"(?:inorganic[\s-]*)?phosph(?:orus|ate)", ("mg/dL", "mmol/L"),
            "Phosphorus works with calcium in bones and teeth."),
    LabTest("zinc", "Zinc", r"zinc", ("µg/dL", "µmol/L"), "Zinc supports immunity and healing. Dals, seeds, nuts and dairy contain it.", "zinc"),
    LabTest("sodium", "Sodium", r"sodium", ("mmol/L", "mEq/L"), "Sodium helps balance fluid in the body. The blood level does not show how much salt you eat."),
    LabTest("potassium", "Potassium", r"potassium", ("mmol/L", "mEq/L"),
            "Potassium helps the heart, muscles and nerves work. Ask a doctor before changing your diet because of this result."),
    LabTest("total_protein", "Total protein", r"(?:total[\s-]*)protein|protein[\s,-]*total", ("g/dL", "g/L"),
            "This measures proteins in the blood. It does not show how much protein you eat."),
    LabTest("albumin", "Albumin", r"albumin", ("g/dL", "g/L"), "Albumin is a protein made by the liver that helps keep fluid in the blood."),
    LabTest("hba1c", "HbA1c", r"hb[\s-]*a1[\s-]*c|ha?emoglobin[\s-]*a1[\s-]*c|glyc(?:os|)ylated[\s-]*ha?emoglobin|glycated[\s-]*ha?emoglobin|a1c", ("%", "mmol/mol"),
            "HbA1c reflects average blood sugar over the past two to three months."),
    LabTest("fasting_glucose", "Fasting glucose", r"fasting[\s-]*(?:blood[\s-]*|plasma[\s-]*)?(?:glucose|sugar)|(?:glucose|sugar)[\s,(-]*fasting\)?|fbs",
            ("mg/dL", "mmol/L"), "This is blood sugar after a night without food."),
    LabTest("total_cholesterol", "Total cholesterol", r"(?:total[\s-]*)?cholesterol(?:[\s,-]*total)?", ("mg/dL", "mmol/L"),
            "Cholesterol is a fat the body needs in small amounts. Food, family history and activity can all affect it."),
    LabTest("ldl", "LDL cholesterol", r"ldl" + _CHOLESTEROL, ("mg/dL", "mmol/L"),
            "LDL carries cholesterol to the body's tissues. Eating less saturated fat and more fibre is common general advice."),
    LabTest("hdl", "HDL cholesterol", r"hdl" + _CHOLESTEROL, ("mg/dL", "mmol/L"), "HDL helps carry cholesterol back to the liver."),
    LabTest("triglycerides", "Triglycerides", r"triglycerides?", ("mg/dL", "mmol/L"),
            "Triglycerides are fats in the blood. They can rise after a meal, so labs often ask for a fasting sample."),
    LabTest("uric_acid", "Uric acid", r"uric[\s-]*acid", ("mg/dL", "µmol/L"), "Uric acid forms when the body breaks down purines, which are found in some foods and in our own cells."),
)
BY_ID = {t.id: t for t in TESTS}
