"""
Scoring and explanation.

The model is loaded once per process and only after its md5 has been checked
against the published release. Nothing here retrains, refits or recalibrates:
every number this page shows is a forward pass through the released model, and
the encoding is the deployment preprocessor, vendored unchanged.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
import streamlit as st
from catboost import CatBoostClassifier, Pool

import config
from lis_preprocess import MODEL_FEATURES, PreprocessError, preprocess


class IntegrityError(RuntimeError):
    """Raised when the bundled artefacts are not the released ones."""


@st.cache_resource(show_spinner=False)
def load_model() -> CatBoostClassifier:
    ok, detail = config.artefacts_verified()
    if not ok:
        raise IntegrityError(str(detail))
    model = CatBoostClassifier()
    model.load_model(config.MODEL_PATH)
    return model


def score(patient: dict) -> dict:
    """Score one request.

    `patient` uses the raw field names of the laboratory system; the encoding to
    the sixteen model features is done by the vendored preprocessor, which also
    performs the same validation as the live service and raises PreprocessError
    on a request the service would refuse.
    """
    features = preprocess(patient)
    model = load_model()

    probability = float(model.predict_proba(features)[0, 1])
    binary_call = int(probability >= config.THRESHOLD)

    return {
        "features": features,
        "probability": probability,
        "binary_call": binary_call,
        "comment_es": config.lis_comment(binary_call),
        "comment_en": config.lis_comment_english(binary_call),
    }


def shap_contributions(features: pd.DataFrame) -> tuple[pd.DataFrame, float]:
    """TreeSHAP contributions for one encoded request.

    CatBoost returns one row of `n_features + 1` values, the last being the
    expected value of the raw prediction. Contributions are in log-odds, which
    is what makes them additive; they are reported as such rather than converted,
    because a converted contribution no longer sums to the prediction.
    """
    model = load_model()
    values = model.get_feature_importance(Pool(features), type="ShapValues")
    row = values[0]
    base_value = float(row[-1])

    frame = pd.DataFrame({
        "feature": MODEL_FEATURES,
        "label": [config.FEATURE_LABELS.get(f, f) for f in MODEL_FEATURES],
        "value": features.iloc[0].astype(float).values,
        "shap": row[:-1].astype(float),
    })
    frame["absolute"] = frame["shap"].abs()
    return frame.sort_values("absolute", ascending=False).reset_index(drop=True), base_value


def score_frame(frame: pd.DataFrame) -> tuple[pd.DataFrame, list[dict]]:
    """Score a table of requests, keeping the rejected rows separate.

    A rejected row is reported with the reason the deployment preprocessor gave,
    rather than being silently dropped or filled with a default, so a user can
    see exactly which requests the live service would refuse and why.
    """
    scored: list[dict] = []
    rejected: list[dict] = []

    model = load_model()
    encoded_rows = []
    keep_positions = []

    for position, (_, raw_row) in enumerate(frame.iterrows()):
        patient = {column: raw_row[column] for column in config.UPLOAD_COLUMNS}
        for text_field in ("HEMATT", "PROTT", "LEUT", "NITT", "SEXO", "BACT_INFO"):
            patient[text_field] = str(patient[text_field]).strip()
        try:
            patient["EDAD"] = int(float(patient["EDAD"]))
        except (TypeError, ValueError):
            rejected.append({"row": position + 2, "reason": "EDAD is not a number"})
            continue

        try:
            encoded_rows.append(preprocess(patient))
            keep_positions.append(position)
        except PreprocessError as error:
            # +2 because a spreadsheet's first data row is row 2 to the user.
            rejected.append({"row": position + 2, "reason": str(error)})
        except (TypeError, ValueError) as error:
            rejected.append({"row": position + 2, "reason": str(error)})

    if encoded_rows:
        encoded = pd.concat(encoded_rows, ignore_index=True)
        probabilities = model.predict_proba(encoded)[:, 1]
        for position, probability in zip(keep_positions, probabilities):
            binary_call = int(probability >= config.THRESHOLD)
            scored.append({
                "row": position + 2,
                "probability": round(float(probability), 4),
                "binary_call": binary_call,
                "comment_es": config.lis_comment(binary_call),
            })

    return pd.DataFrame(scored), rejected


def template_frame() -> pd.DataFrame:
    """An empty upload template carrying one worked example row.

    The example is the cohort median request defined in `config`, not a patient.
    """
    example = {
        "EDAD": int(config.NUMERIC_FIELDS["EDAD"]["default"]),
        "SEXO": "M",
        "DENST": config.NUMERIC_FIELDS["DENST"]["default"],
        "HEMATT": "250",
        "RBO": config.NUMERIC_FIELDS["RBO"]["default"],
        "WBCO": config.NUMERIC_FIELDS["WBCO"]["default"],
        "EC": config.NUMERIC_FIELDS["EC"]["default"],
        "BACTS": config.NUMERIC_FIELDS["BACTS"]["default"],
        "LEUT": "500",
        "NITT": "Negativo",
        "PROTT": "30",
        "BACT_INFO": config.BACT_INFO_VALUES[0],
    }
    return pd.DataFrame([example], columns=config.UPLOAD_COLUMNS)


def same_request(reference_patient: dict | None, features: pd.DataFrame) -> bool:
    """Whether an encoded request is the one a stored patient dict describes.

    Used to decide whether a bundled case's culture result still applies to what
    the form currently holds. The comparison is on the encoded features rather
    than the raw fields, because the encoded vector is exactly what the model
    responds to: a change the encoding cannot represent must not withdraw the
    outcome, and a change it can represent must.
    """
    if not reference_patient:
        return False
    try:
        reference = preprocess(dict(reference_patient,
                                    EDAD=int(float(reference_patient["EDAD"]))))
    except (PreprocessError, KeyError, TypeError, ValueError):
        return False
    return np.array_equal(
        reference.iloc[0].astype(float).values,
        features.iloc[0].astype(float).values,
    )


def at_bacteria_ceiling(patient: dict) -> bool:
    """Whether the bacteria count sits at the analyser's upper reporting limit.

    99999 is a saturation ceiling, not an error code: the analyser stops
    counting there, so the true value is censored rather than wrong. The model
    is given the censored figure, which is also what it was trained on, and the
    request is scored normally. It is worth saying on screen because the
    estimate then rests on a bounded input, unlike a red-blood-cell count of
    99999, which is an error value and is refused outright.
    """
    try:
        return float(patient.get("BACTS", 0)) >= config.BACTERIA_CEILING
    except (TypeError, ValueError):
        return False
