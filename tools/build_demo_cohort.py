"""
Builds the 50-case example cohort in data/demo_cohort.csv.

Kept in the repository so the provenance of that file is documented rather than
asserted. It needs the restricted clinical dataset and cannot be run outside the
institution.

Steps, in order:

1. Reproduce the study 60/25/15 split (random_state=42) and keep only the
   hold-out partition, so that no training row is published.
2. Score the hold-out with the released model and take an equal share from each
   of six probability bands, so the examples cover the whole decision range
   including cases either side of the 0.50 threshold.
3. Recover the human-readable urinalysis values from the raw export through
   RAW_INDEX, then verify that feeding them back through the deployment
   preprocessor reproduces the encoded model input. A row that fails is dropped
   rather than shipped.
4. Replace the exact age with the 10-year band the model already uses, and
   verify that the band midpoint scores bit-identically to the exact age.

Only the twelve model inputs, the culture outcome and the reference probability
are written out. Dates, diagnosis text, culture free text, medication history,
the previous system's outputs and RAW_INDEX itself all stay behind.

Usage:
    python tools/build_demo_cohort.py --uti-repo "path/to/working_repo"
"""

from __future__ import annotations

import argparse
import json
import os
import sys

import numpy as np
import pandas as pd
from catboost import CatBoostClassifier
from sklearn.model_selection import train_test_split

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import config  # noqa: E402
from lis_preprocess import MODEL_FEATURES, PreprocessError, preprocess  # noqa: E402

RANDOM_STATE = 42
TARGET = "CULTIVO_PATOLOGICO"
N_CASES = 50

# Six bands spanning the probability range. The two central bands sit either
# side of the 0.50 operating threshold, which is where the model's behaviour is
# most worth showing.
BANDS = [
    ("very low", 0.00, 0.10),
    ("low", 0.10, 0.30),
    ("borderline low", 0.30, 0.50),
    ("borderline high", 0.50, 0.70),
    ("high", 0.70, 0.90),
    ("very high", 0.90, 1.01),
]

# The 10-year age indicators of the encoded dataset, in the order they are
# tested. The base category (all false) is 18-27.
AGE_BAND_COLUMNS = ["EDAD_CATEGORICA_" + band for band in config.AGE_BANDS[1:]]
BASE_AGE_BAND = config.AGE_BANDS[0]

# Raw fields the preprocessor needs, and which are therefore published.
RAW_INPUT_FIELDS = [
    "EDAD", "SEXO", "DENST", "HEMATT", "RBO", "WBCO", "EC", "BACTS",
    "LEUT", "NITT", "PROTT", "BACT_INFO",
]

# Everything else in the raw export stays behind: dates, diagnosis text, culture
# result text, antibiotic history, the previous system's outputs, and the row
# index that would link a published case back to the source record.
PUBLISHED_COLUMNS = [
    "case_id", "band", "EDAD_BAND", "SEXO", "DENST", "HEMATT", "RBO", "WBCO",
    "EC", "BACTS", "LEUT", "NITT", "PROTT", "BACT_INFO",
    "culture_positive", "reference_probability",
]


def age_band(row):
    """Return the 10-year band label the encoded row belongs to."""
    for column in AGE_BAND_COLUMNS:
        if bool(row[column]):
            return column.replace("EDAD_CATEGORICA_", "")
    return BASE_AGE_BAND


def coerce_patient(raw_row):
    """Raw export row -> the dict shape the deployment preprocessor expects."""
    patient = {field: raw_row[field] for field in RAW_INPUT_FIELDS}
    for field in ("HEMATT", "PROTT", "LEUT", "NITT", "SEXO", "BACT_INFO"):
        patient[field] = str(patient[field]).strip()
    patient["EDAD"] = int(patient["EDAD"])
    return patient


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--uti-repo", required=True,
        help="Path to the working repository holding data/.")
    parser.add_argument(
        "--out", default=None,
        help="Output CSV (default: data/demo_cohort.csv in this repo).")
    args = parser.parse_args()

    out_path = args.out or config.DEMO_COHORT_PATH

    data_dir = os.path.join(args.uti_repo, "data")
    ml_path = os.path.join(data_dir, "03_processed", "uti_ml_final.xlsx")
    raw_path = os.path.join(data_dir, "01_raw", "uti_raw.xlsx")

    ok, detail = config.artefacts_verified()
    if not ok:
        raise SystemExit("released artefacts do not match: %s" % detail)
    print("model md5 : " + detail["model"]["found"])

    # -- 1. Reproduce the study split, keep the hold-out only -------------
    ml = pd.read_excel(ml_path)
    df_enc = ml.drop(columns=[c for c in ("ID", "EDAD", "RAW_INDEX") if c in ml.columns])
    X_enc = df_enc.drop(TARGET, axis=1)
    y_enc = df_enc[TARGET]

    X_train, X_temp, y_train, y_temp = train_test_split(
        X_enc, y_enc, test_size=0.40, random_state=RANDOM_STATE)
    X_test, X_other, y_test, y_other = train_test_split(
        X_temp, y_temp, test_size=0.375, random_state=RANDOM_STATE)
    print("train %d / test %d / hold-out %d"
          % (X_train.shape[0], X_test.shape[0], X_other.shape[0]))

    # -- 2. Score the hold-out with the released model --------------------
    model = CatBoostClassifier()
    model.load_model(config.MODEL_PATH)
    proba = model.predict_proba(X_other[MODEL_FEATURES].astype(float))[:, 1]

    holdout = pd.DataFrame({
        "ml_index": X_other.index,
        "proba": proba,
        "culture_positive": y_other.values,
    }).set_index("ml_index")
    holdout["raw_index"] = ml.loc[holdout.index, "RAW_INDEX"].values

    # -- 3. Verify the raw export reproduces the encoded model input ------
    raw = pd.read_excel(raw_path)
    print("raw export: %d rows" % raw.shape[0])

    per_band = N_CASES // len(BANDS)
    remainder = N_CASES - per_band * len(BANDS)

    records = []
    rejected = {"preprocess": 0, "feature_mismatch": 0, "age_band_shift": 0}

    for position, (label, low, high) in enumerate(BANDS):
        want = per_band + (1 if position < remainder else 0)
        pool = holdout[(holdout["proba"] >= low) & (holdout["proba"] < high)]
        pool = pool.sample(frac=1.0, random_state=RANDOM_STATE)  # deterministic order
        taken = 0

        for ml_index, row in pool.iterrows():
            if taken >= want:
                break

            # RAW_INDEX is 1-based into the raw export.
            patient = coerce_patient(raw.iloc[int(row["raw_index"]) - 1])

            try:
                built = preprocess(patient)
            except PreprocessError:
                rejected["preprocess"] += 1
                continue

            # The encoded dataset is the ground truth for what the model sees.
            expected = ml.loc[ml_index, MODEL_FEATURES].astype(float).values
            got = built.iloc[0].astype(float).values
            if not np.allclose(expected, got, atol=1e-4):
                rejected["feature_mismatch"] += 1
                continue

            # Publish the band, not the exact age, and prove it changes nothing.
            band = age_band(ml.loc[ml_index])
            banded = dict(patient, EDAD=config.representative_age(band))
            built_banded = preprocess(banded)
            if not np.array_equal(built_banded.iloc[0].astype(float).values, got):
                rejected["age_band_shift"] += 1
                continue

            probability = float(model.predict_proba(built_banded)[0, 1])
            assert probability == float(model.predict_proba(built)[0, 1]), \
                "the age band changed the probability"
            assert abs(probability - float(row["proba"])) < 1e-9, \
                "the rebuilt row scores differently from the encoded one"

            records.append({
                "case_id": "DEMO-%02d" % (len(records) + 1),
                "band": label,
                "EDAD_BAND": band,
                "SEXO": patient["SEXO"],
                "DENST": patient["DENST"],
                "HEMATT": patient["HEMATT"],
                "RBO": patient["RBO"],
                "WBCO": patient["WBCO"],
                "EC": patient["EC"],
                "BACTS": patient["BACTS"],
                "LEUT": patient["LEUT"],
                "NITT": patient["NITT"],
                "PROTT": patient["PROTT"],
                "BACT_INFO": patient["BACT_INFO"],
                "culture_positive": int(row["culture_positive"]),
                "reference_probability": round(probability, 6),
            })
            taken += 1

        print("  %-16s pool=%4d  taken=%d/%d" % (label, len(pool), taken, want))

    print("rejected: %s" % rejected)

    out = pd.DataFrame(records, columns=PUBLISHED_COLUMNS)
    out.to_csv(out_path, index=False, encoding="utf-8")
    print("\nwrote %d cases -> %s" % (len(out), out_path))
    print("positives: %d / %d" % (int(out["culture_positive"].sum()), len(out)))

    meta = {
        "n_cases": int(len(out)),
        "source_partition":
            "hold-out (Other) partition of the 60/25/15 split, random_state=42",
        "model_md5": detail["model"]["found"],
        "bands": [{"label": b[0], "low": b[1], "high": min(b[2], 1.0)} for b in BANDS],
        "published_columns": PUBLISHED_COLUMNS,
        "age": "10-year band only; exact age is not published",
        "verification":
            "every published case was rebuilt from the raw export through the "
            "deployment preprocessor and matched the encoded model input to 1e-4",
    }
    with open(config.DEMO_COHORT_META_PATH, "w", encoding="utf-8") as handle:
        json.dump(meta, handle, indent=2, ensure_ascii=False)
    print("wrote " + config.DEMO_COHORT_META_PATH)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
