"""
Constants, artefact integrity, field definitions and regulatory text.

Nothing in this module is derived at runtime. The value sets and the widget
bounds below were read off the development cohort (aggregate only) so that the
form offers exactly the values the analyser reports, rather than plausible
looking ones.
"""

import hashlib
import os

APP_VERSION = "0.1.0"

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MODEL_PATH = os.path.join(BASE_DIR, "models", "model_optuna.cbm")
PREPROCESS_PATH = os.path.join(BASE_DIR, "lis_preprocess.py")
DEMO_COHORT_PATH = os.path.join(BASE_DIR, "data", "demo_cohort.csv")
DEMO_COHORT_META_PATH = os.path.join(BASE_DIR, "data", "demo_cohort_meta.json")

# ── Artefact lineage ────────────────────────────────────────────────────
# md5 of the files as released in github.com/ditopcu/UTI_prediction. They are
# vendored here byte-identically; the app refuses to score if either has drifted,
# because a silently different model would invalidate everything the page says.
MODEL_MD5 = "dbe582f30f279fd520dc8ab7a42cc673"
PREPROCESS_MD5 = "a9e3cb792a359261484659f874d97ed5"

SOURCE_REPO_URL = "https://github.com/ditopcu/UTI_prediction"
ZENODO_CONCEPT_DOI = "https://doi.org/10.5281/zenodo.21769698"

# ── Operating point ─────────────────────────────────────────────────────
# Fixed at 0.50, exactly as deployed. It is deliberately not adjustable: a
# different threshold would no longer be the system described in the manuscript.
THRESHOLD = 0.50

# ── What the laboratory information system actually receives ────────────
LIS_TEST_PROBABILITY = "Probabilidad de ITU (catboost)"
LIS_TEST_BINARY = "Predicción de ITU (catboost)"

LIS_COMMENT_TEMPLATE = (
    "{level} probabilidad de infección de tracto urinario. Resultados obtenidos "
    "a través de la aplicación de algoritmos sin valor diagnóstico. Valore los "
    "resultados en el contexto del paciente."
)
LIS_COMMENT_LEVEL = {1: "Alta", 0: "Baja"}

LIS_COMMENT_TRANSLATION = (
    "{level} probability of urinary tract infection. Results obtained through the "
    "application of algorithms, without diagnostic value. Assess the results in "
    "the context of the patient."
)
LIS_COMMENT_LEVEL_EN = {1: "High", 0: "Low"}


def lis_comment(binary_call: int) -> str:
    """The Spanish comment written alongside the two LIS results."""
    return LIS_COMMENT_TEMPLATE.format(level=LIS_COMMENT_LEVEL[int(binary_call)])


def lis_comment_english(binary_call: int) -> str:
    """A translation, shown for readers who do not read Spanish.

    The laboratory always issues the Spanish text; this is never what a patient
    record contains.
    """
    return LIS_COMMENT_TRANSLATION.format(level=LIS_COMMENT_LEVEL_EN[int(binary_call)])


# ── Categorical value sets, as reported by the analyser ─────────────────
# SEXO follows the Spanish convention used throughout the source system:
# 'M' = Mujer (female), 'H' = Hombre (male). The encoded feature SEXO_M is
# therefore an indicator for FEMALE, not for male.
SEXO_VALUES = ["M", "H"]

LEUT_VALUES = ["Negativo", "25", "75", "500"]
NITT_VALUES = ["Negativo", "Positivo"]
PROTT_VALUES = ["Negativo", "15", "30", "100", "300", "1000"]
HEMATT_VALUES = ["Negativo", "10", "20", "50", "250"]

# The four scattergram texts the analyser emits, verbatim. The deployment
# preprocessor matches on these strings, so they must not be paraphrased. A
# fifth spelling ("gran positivo") occurs in the source system as a typographical
# variant of the mixed category and is handled by the preprocessor; it is not
# offered as a choice here.
BACT_INFO_VALUES = [
    "El escategrama sugiere la presencia de gram negativo",
    "El escategrama sugiere la presencia de gram positivo.",
    "El escategrama sugiere la presencia de gram negativo y gram positivo.",
    "Sin información GRAM",
]

# ── Numeric widget bounds and starting values ───────────────────────────
# Bounds are set beyond the observed range rather than at it, so that a user
# entering a legitimately extreme value is not silently clamped. The defaults
# are cohort medians, i.e. an unremarkable request rather than a chosen case.
NUMERIC_FIELDS = {
    "EDAD":   {"min": 18.0,  "max": 120.0,     "step": 1.0,    "default": 74.0,     "decimals": 0},
    "DENST":  {"min": 1.0,   "max": 1.06,      "step": 0.001,  "default": 1.016,    "decimals": 3},
    "RBO":    {"min": 0.0,   "max": 100000.0,  "step": 1.0,    "default": 49.7,     "decimals": 1},
    "WBCO":   {"min": 0.0,   "max": 100000.0,  "step": 1.0,    "default": 259.7,    "decimals": 1},
    "EC":     {"min": 0.0,   "max": 5000.0,    "step": 0.1,    "default": 10.2,     "decimals": 1},
    "BACTS":  {"min": 0.0,   "max": 100000.0,  "step": 1.0,    "default": 1793.5,   "decimals": 1},
}

# The deployment validator rejects a request whose red-blood-cell count is the
# analyser's error value. Reproduced here so the demo refuses exactly what the
# live service refuses.
EQUIPMENT_ERROR_RBO = 99999.0

# The same figure means something different for the bacteria count: there it is
# the analyser's upper reporting limit, so the value is censored rather than
# invalid. Such requests are scored, not refused, exactly as the live service
# scores them and as the training data recorded them. The two must not be
# conflated, which is why they are separate constants.
BACTERIA_CEILING = 99999.0

# ── Age bands ───────────────────────────────────────────────────────────
# The example cases publish the 10-year band instead of the exact age. These are
# the bands of the encoded training data, reproduced verbatim: `>=90` overlaps
# `88-97` in the original encoding and is left uncorrected, because the model was
# trained on exactly these indicators.
#
# Both the cohort builder and the application convert a band back to a whole age
# through `representative_age`, so the two can never drift apart. The conversion
# is lossless as far as the model is concerned: age reaches it only as the
# `EDAD_CATEGORICA_28-37` indicator, which every age in a band shares.
AGE_BANDS = ["18-27", "28-37", "38-47", "48-57", "58-67", "68-77",
             "78-87", "88-97", ">=90"]


def representative_age(band: str) -> int:
    """A whole age inside the band."""
    band = str(band).strip()
    if band == ">=90":
        return 92
    low, high = band.split("-")
    return (int(low) + int(high)) // 2


# ── Bulk scoring limits ─────────────────────────────────────────────────
# Deliberately small. The page accepts clinical measurements, so the less it
# holds and the shorter it holds it, the better.
UPLOAD_MAX_ROWS = 500
UPLOAD_MAX_BYTES = 5 * 1024 * 1024

UPLOAD_COLUMNS = [
    "EDAD", "SEXO", "DENST", "HEMATT", "RBO", "WBCO", "EC", "BACTS",
    "LEUT", "NITT", "PROTT", "BACT_INFO",
]

# ── Feature display names ───────────────────────────────────────────────
# Units are deliberately absent: the source documentation does not state them,
# and asserting a unit that was never verified would be worse than omitting it.
FEATURE_LABELS = {
    "DENST": "Specific gravity",
    "HEMATT": "Blood (dipstick)",
    "RBO": "Red blood cells",
    "WBCO": "White blood cells",
    "EC": "Epithelial cells",
    "BACTS": "Bacteria",
    "SEXO_M": "Female",
    "LEUT_25": "Leukocyte esterase 25",
    "LEUT_75": "Leukocyte esterase 75",
    "LEUT_500": "Leukocyte esterase 500",
    "NITT_1": "Nitrite positive",
    "PROTT_1": "Protein present",
    "BACT_INFO_baja_1": "Scattergram: gram positive",
    "BACT_INFO_baja_2": "Scattergram: mixed",
    "BACT_INFO_baja_3": "Scattergram: no gram information",
    "EDAD_CATEGORICA_28-37": "Age 28-37",
}


def file_md5(path: str) -> str:
    with open(path, "rb") as handle:
        return hashlib.md5(handle.read()).hexdigest()


def _md5_with_lf_endings(path: str) -> str:
    """The file's hash as it would be with Unix line endings."""
    with open(path, "rb") as handle:
        return hashlib.md5(handle.read().replace(b"\r\n", b"\n")).hexdigest()


def artefacts_verified() -> tuple[bool, dict]:
    """Check the vendored model and preprocessor against the released lineage.

    Returns (ok, detail). The caller disables scoring when this is False rather
    than showing numbers that cannot be traced to the published model.

    A mismatch on a text file is far more often a checkout that rewrote its line
    endings than a genuinely altered file, so that case is identified by name.
    `.gitattributes` is meant to prevent it; the diagnosis is here for the paths
    that bypass Git, such as a downloaded archive or a hand-copied file.
    """
    detail = {}
    ok = True
    for name, path, expected in (
        ("model", MODEL_PATH, MODEL_MD5),
        ("preprocessor", PREPROCESS_PATH, PREPROCESS_MD5),
    ):
        if not os.path.exists(path):
            detail[name] = {"status": "missing", "expected": expected, "found": None}
            ok = False
            continue

        found = file_md5(path)
        if found == expected:
            detail[name] = {"status": "ok", "expected": expected, "found": found}
            continue

        entry = {"status": "mismatch", "expected": expected, "found": found}
        if _md5_with_lf_endings(path) == expected:
            entry["status"] = "mismatch: line endings"
            entry["hint"] = (
                "The contents are correct but the file was checked out with "
                "Windows line endings. Restore it with the repository's "
                ".gitattributes in place, for example: "
                "git rm --cached -r . && git reset --hard"
            )
        detail[name] = entry
        ok = False

    return ok, detail
