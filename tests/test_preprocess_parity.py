"""
Guards on the two things this application must not get wrong: that it is running
the released artefacts, and that it encodes a request exactly as the deployed
service does.

The preprocessor here is vendored byte-identically from the deployment package
and is never edited in this repository. These tests fail loudly if it drifts, if
the model file changes, or if any of the encoding rules stop holding.
"""

import json
import os

import pytest
from catboost import CatBoostClassifier

import config
from lis_preprocess import MODEL_FEATURES, PreprocessError, preprocess

SCALED = ("DENST", "HEMATT", "RBO", "WBCO", "EC", "BACTS")

BASE_REQUEST = {
    "EDAD": 74,
    "SEXO": "M",
    "DENST": 1.016,
    "HEMATT": "250",
    "RBO": 49.7,
    "WBCO": 259.7,
    "EC": 10.2,
    "BACTS": 1793.5,
    "LEUT": "500",
    "NITT": "Negativo",
    "PROTT": "30",
    "BACT_INFO": "El escategrama sugiere la presencia de gram negativo",
}


def request_with(**overrides):
    return dict(BASE_REQUEST, **overrides)


# ── Artefact lineage ────────────────────────────────────────────────────

def test_released_artefacts_are_intact():
    ok, detail = config.artefacts_verified()
    assert ok, detail


def test_hashed_text_file_has_unix_line_endings():
    """The preprocessor's hash is taken over its bytes, so a checkout that
    rewrote its line endings silently disables scoring on an otherwise correct
    clone. `.gitattributes` marks the file `-text` to prevent that; this asserts
    the result, because the failure is invisible until the integrity gate trips.
    """
    with open(config.PREPROCESS_PATH, "rb") as handle:
        assert b"\r\n" not in handle.read()


def test_a_line_ending_mismatch_is_diagnosed_rather_than_left_bare(tmp_path,
                                                                  monkeypatch):
    """A wrong hash caused by line endings must say so. Reporting only 'mismatch'
    sends the reader looking for a tampered model instead of a checkout setting.
    """
    with open(config.PREPROCESS_PATH, "rb") as handle:
        crlf = handle.read().replace(b"\n", b"\r\n")

    decoy = tmp_path / "lis_preprocess.py"
    decoy.write_bytes(crlf)
    monkeypatch.setattr(config, "PREPROCESS_PATH", str(decoy))

    ok, detail = config.artefacts_verified()
    assert not ok
    assert detail["preprocessor"]["status"] == "mismatch: line endings"
    assert "hint" in detail["preprocessor"]


def test_scaler_parameters_match_the_released_file():
    """The preprocessor carries its own copy of the scaler; it must agree with
    the released scaler_params.json rather than quietly diverge from it."""
    from lis_preprocess import SCALER_PARAMS

    with open(os.path.join(config.BASE_DIR, "models", "scaler_params.json"),
              encoding="utf-8") as handle:
        released = json.load(handle)

    for column, params in SCALER_PARAMS.items():
        assert params["mean"] == pytest.approx(released[column]["mean"], abs=0.0)
        assert params["std"] == pytest.approx(released[column]["std"], abs=0.0)


# ── Encoding ────────────────────────────────────────────────────────────

def test_feature_order_is_the_order_the_model_expects():
    model = CatBoostClassifier()
    model.load_model(config.MODEL_PATH)
    assert list(model.feature_names_) == list(MODEL_FEATURES)


def test_encoding_shape_and_columns():
    encoded = preprocess(BASE_REQUEST)
    assert encoded.shape == (1, 16)
    assert list(encoded.columns) == list(MODEL_FEATURES)


def test_numeric_features_are_standard_scaled():
    from lis_preprocess import SCALER_PARAMS

    encoded = preprocess(BASE_REQUEST).iloc[0]
    raw = {"DENST": 1.016, "HEMATT": 250.0, "RBO": 49.7,
           "WBCO": 259.7, "EC": 10.2, "BACTS": 1793.5}
    for column in SCALED:
        params = SCALER_PARAMS[column]
        expected = (raw[column] - params["mean"]) / params["std"]
        assert encoded[column] == pytest.approx(expected, abs=1e-12)


def test_sexo_m_is_the_indicator_for_female():
    """'M' is Mujer. Reading SEXO_M as an indicator for male inverts the
    variable, which is why this is asserted rather than assumed."""
    assert preprocess(request_with(SEXO="M")).iloc[0]["SEXO_M"] == 1
    assert preprocess(request_with(SEXO="H")).iloc[0]["SEXO_M"] == 0


@pytest.mark.parametrize("value,expected", [
    ("Negativo", (0, 0, 0)),
    ("25", (1, 0, 0)),
    ("75", (0, 1, 0)),
    ("500", (0, 0, 1)),
])
def test_leukocyte_esterase_one_hot(value, expected):
    row = preprocess(request_with(LEUT=value)).iloc[0]
    assert (row["LEUT_25"], row["LEUT_75"], row["LEUT_500"]) == expected


@pytest.mark.parametrize("value,expected", [("Negativo", 0), ("Positivo", 1)])
def test_nitrite_is_binary(value, expected):
    assert preprocess(request_with(NITT=value)).iloc[0]["NITT_1"] == expected


@pytest.mark.parametrize("value,expected", [
    ("Negativo", 0), ("15", 1), ("30", 1), ("100", 1), ("300", 1), ("1000", 1),
])
def test_protein_is_binarised_not_graded(value, expected):
    assert preprocess(request_with(PROTT=value)).iloc[0]["PROTT_1"] == expected


@pytest.mark.parametrize("text,expected", [
    ("El escategrama sugiere la presencia de gram negativo", (0, 0, 0)),
    ("El escategrama sugiere la presencia de gram positivo.", (1, 0, 0)),
    ("El escategrama sugiere la presencia de gram negativo y gram positivo.", (0, 1, 0)),
    ("Sin información GRAM", (0, 0, 1)),
    # The typographical variant present in the source system must map to mixed,
    # not fall through to the gram-negative branch.
    ("El escategrama sugiere la presencia de gram negativo y gran positivo.", (0, 1, 0)),
])
def test_scattergram_text_mapping(text, expected):
    row = preprocess(request_with(BACT_INFO=text)).iloc[0]
    assert (row["BACT_INFO_baja_1"], row["BACT_INFO_baja_2"],
            row["BACT_INFO_baja_3"]) == expected


def test_every_offered_scattergram_option_is_accepted():
    for text in config.BACT_INFO_VALUES:
        preprocess(request_with(BACT_INFO=text))


# ── Age ─────────────────────────────────────────────────────────────────

@pytest.mark.parametrize("age,expected", [
    (18, 0), (27, 0), (28, 1), (33, 1), (37, 1), (38, 0), (74, 0), (101, 0),
])
def test_age_enters_only_as_the_28_37_indicator(age, expected):
    assert preprocess(request_with(EDAD=age)).iloc[0]["EDAD_CATEGORICA_28-37"] == expected


@pytest.mark.parametrize("age_a,age_b", [(38, 47), (68, 77), (78, 87), (90, 97)])
def test_ages_inside_one_band_encode_identically(age_a, age_b):
    """The example cases publish a band rather than an exact age. That is only
    safe because the encoding cannot tell two ages in the same band apart."""
    left = preprocess(request_with(EDAD=age_a)).iloc[0].tolist()
    right = preprocess(request_with(EDAD=age_b)).iloc[0].tolist()
    assert left == right


@pytest.mark.parametrize("band", config.AGE_BANDS)
def test_representative_age_falls_inside_its_own_band(band):
    """The example cases store a band and the application rebuilds an age from
    it. If that age fell outside the band the published case would no longer be
    the case that was scored."""
    age = config.representative_age(band)
    if band == ">=90":
        assert age >= 90
    else:
        low, high = (int(part) for part in band.split("-"))
        assert low <= age <= high
    assert age >= 18


@pytest.mark.parametrize("band", config.AGE_BANDS)
def test_representative_age_reproduces_the_band_indicator(band):
    """Only the 28-37 band is visible to the model, so the rebuilt age must set
    that indicator for exactly that band and for no other."""
    encoded = preprocess(request_with(EDAD=config.representative_age(band)))
    expected = 1 if band == "28-37" else 0
    assert encoded.iloc[0]["EDAD_CATEGORICA_28-37"] == expected


def test_the_28_37_band_boundary_does_change_the_encoding():
    left = preprocess(request_with(EDAD=27)).iloc[0].tolist()
    right = preprocess(request_with(EDAD=28)).iloc[0].tolist()
    assert left != right


# ── Rejections the live service also makes ──────────────────────────────

def test_equipment_error_is_rejected():
    with pytest.raises(PreprocessError, match="99999"):
        preprocess(request_with(RBO=config.EQUIPMENT_ERROR_RBO))


def test_minors_are_rejected():
    with pytest.raises(PreprocessError, match="18"):
        preprocess(request_with(EDAD=17))


def test_missing_field_is_rejected():
    incomplete = dict(BASE_REQUEST)
    del incomplete["BACTS"]
    with pytest.raises(PreprocessError, match="Missing"):
        preprocess(incomplete)


@pytest.mark.parametrize("field,value", [
    ("SEXO", "F"), ("LEUT", "1000"), ("NITT", "Neg"), ("PROTT", "50"),
    ("HEMATT", "500"), ("BACT_INFO", "no such text"),
])
def test_out_of_vocabulary_values_are_rejected(field, value):
    with pytest.raises(PreprocessError):
        preprocess(request_with(**{field: value}))


# ── Scoring ─────────────────────────────────────────────────────────────

def test_model_returns_a_probability_and_is_deterministic():
    model = CatBoostClassifier()
    model.load_model(config.MODEL_PATH)
    encoded = preprocess(BASE_REQUEST)
    first = float(model.predict_proba(encoded)[0, 1])
    second = float(model.predict_proba(encoded)[0, 1])
    assert 0.0 <= first <= 1.0
    assert first == second


def test_shap_contributions_reconstruct_the_prediction():
    """TreeSHAP is additive in log-odds: base value plus contributions must equal
    the model's raw output. If that stops holding, the explanation on the page is
    no longer an explanation of the number next to it."""
    import numpy as np
    from catboost import Pool

    model = CatBoostClassifier()
    model.load_model(config.MODEL_PATH)
    encoded = preprocess(BASE_REQUEST)

    values = model.get_feature_importance(Pool(encoded), type="ShapValues")[0]
    raw = float(model.predict(encoded, prediction_type="RawFormulaVal")[0])
    assert float(np.sum(values)) == pytest.approx(raw, abs=1e-6)
