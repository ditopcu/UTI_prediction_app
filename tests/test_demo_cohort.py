"""
Checks on the shipped example cohort.

These verify the artefact, not the script that produced it. The builder asserts
its own work, but the builder cannot be run outside the institution, so the file
that actually reaches users is re-checked here from scratch: read through the
application's own loader, encoded through the deployment preprocessor, scored
with the released model, and compared against the probability stored beside each
case.

They also enforce what the file must NOT contain. A column added to the builder
by accident would otherwise reach a public repository unnoticed.
"""

import json
import os

import pandas as pd
import pytest
from catboost import CatBoostClassifier

import cohort as cohort_module
import config
from lis_preprocess import preprocess

pytestmark = pytest.mark.skipif(
    not os.path.exists(config.DEMO_COHORT_PATH),
    reason="the example cohort is not bundled in this checkout",
)

EXPECTED_COLUMNS = [
    "case_id", "band", "EDAD_BAND", "SEXO", "DENST", "HEMATT", "RBO", "WBCO",
    "EC", "BACTS", "LEUT", "NITT", "PROTT", "BACT_INFO",
    "culture_positive", "reference_probability",
]

# Anything that could tie a published case back to a source record, or that
# simply has no business being in a demonstration file.
FORBIDDEN_COLUMNS = [
    "RAW_INDEX", "ID", "FECHA", "EDAD", "RESULTADO_CULTIVO", "DIAGNOSTICO",
    "TTO_ATB_GAYA", "PRED_CULT_IA", "UTI_CDS", "CDS_RNA", "FECHA_CULTIVO",
    "TIPO_MICRO", "SINTOMAS_ITU", "TEMPERATURA", "PCR", "LEU", "NEUT",
]

BANDS = [
    ("very low", 0.00, 0.10),
    ("low", 0.10, 0.30),
    ("borderline low", 0.30, 0.50),
    ("borderline high", 0.50, 0.70),
    ("high", 0.70, 0.90),
    ("very high", 0.90, 1.01),
]


@pytest.fixture(scope="module")
def cases() -> pd.DataFrame:
    frame = cohort_module.load_demo_cohort()
    assert frame is not None
    return frame


@pytest.fixture(scope="module")
def model() -> CatBoostClassifier:
    loaded = CatBoostClassifier()
    loaded.load_model(config.MODEL_PATH)
    return loaded


# ── Shape and contents ──────────────────────────────────────────────────

def test_columns_are_exactly_what_was_agreed(cases):
    assert list(cases.columns) == EXPECTED_COLUMNS


@pytest.mark.parametrize("column", FORBIDDEN_COLUMNS)
def test_no_identifying_or_linking_column_is_present(column, cases):
    assert column not in cases.columns


def test_exact_age_is_not_published(cases):
    """Only the 10-year band may appear. An `EDAD` column would republish the
    exact age the band was chosen to withhold."""
    assert "EDAD" not in cases.columns
    assert set(cases["EDAD_BAND"]).issubset(set(config.AGE_BANDS))


def test_case_ids_are_unique(cases):
    assert cases["case_id"].is_unique


def test_no_missing_values(cases):
    assert not cases.isna().any().any()


# ── Values stay inside the vocabularies the model knows ─────────────────

@pytest.mark.parametrize("column,allowed", [
    ("SEXO", config.SEXO_VALUES),
    ("LEUT", config.LEUT_VALUES),
    ("NITT", config.NITT_VALUES),
    ("PROTT", config.PROTT_VALUES),
    ("HEMATT", config.HEMATT_VALUES),
])
def test_categorical_values_are_in_vocabulary(column, allowed, cases):
    assert set(cases[column].astype(str)).issubset(set(allowed))


def test_culture_outcome_is_binary(cases):
    assert set(cases["culture_positive"].unique()).issubset({0, 1})


def test_no_case_carries_the_equipment_error_value(cases):
    """A case the live service would refuse must not be shipped as an example."""
    assert (cases["RBO"] != config.EQUIPMENT_ERROR_RBO).all()


# ── The stored probability is reproducible ──────────────────────────────

def test_every_case_reproduces_its_stored_probability(cases, model):
    """The whole point of the file. Read it the way the application reads it,
    encode it the way the deployment encodes it, and score it with the released
    model; the answer must be the number stored beside the case."""
    for _, case in cases.iterrows():
        patient = cohort_module.case_to_patient(case)
        probability = float(model.predict_proba(preprocess(patient))[0, 1])
        assert probability == pytest.approx(
            float(case["reference_probability"]), abs=1e-6), case["case_id"]


def test_every_case_falls_in_the_band_it_claims(cases):
    limits = {label: (low, high) for label, low, high in BANDS}
    for _, case in cases.iterrows():
        low, high = limits[case["band"]]
        assert low <= float(case["reference_probability"]) < high, case["case_id"]


def test_the_whole_decision_range_is_covered(cases):
    """The examples exist to show the model's behaviour across the range, so
    every band must be represented and both sides of the threshold populated."""
    assert set(cases["band"]) == {label for label, _, _ in BANDS}
    below = (cases["reference_probability"] < config.THRESHOLD).sum()
    above = (cases["reference_probability"] >= config.THRESHOLD).sum()
    assert below > 0 and above > 0


# ── Metadata agrees with the artefacts ──────────────────────────────────

def test_metadata_matches_the_file_and_the_model(cases):
    with open(config.DEMO_COHORT_META_PATH, encoding="utf-8") as handle:
        meta = json.load(handle)

    assert meta["n_cases"] == len(cases)
    assert meta["model_md5"] == config.MODEL_MD5
    assert meta["published_columns"] == EXPECTED_COLUMNS
