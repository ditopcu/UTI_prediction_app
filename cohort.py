"""
The bundled example cases.

The cohort is optional: if `data/demo_cohort.csv` is absent the calculator still
works and the selector simply reports that no examples are bundled. That keeps
the application deployable without the clinical data being present.

Ages are stored as the 10-year band the model itself uses, never as an exact
age. `representative_age` turns a band back into a whole number so the case can
be fed through the ordinary preprocessor; because the model only distinguishes
the 28-37 band, any age inside a band yields an identical feature vector.
"""

from __future__ import annotations

import json
import os

import pandas as pd
import streamlit as st

import config

BASE_AGE_BAND = "18-27"


def representative_age(band: str) -> int:
    """A whole age inside the band."""
    band = str(band).strip()
    if band == ">=90":
        return 92
    low, high = band.split("-")
    return (int(low) + int(high)) // 2


@st.cache_data(show_spinner=False)
def load_demo_cohort() -> pd.DataFrame | None:
    if not os.path.exists(config.DEMO_COHORT_PATH):
        return None
    frame = pd.read_csv(config.DEMO_COHORT_PATH, dtype={
        "HEMATT": str, "PROTT": str, "LEUT": str, "NITT": str,
        "SEXO": str, "BACT_INFO": str, "EDAD_BAND": str, "case_id": str,
    })
    return frame


@st.cache_data(show_spinner=False)
def load_demo_meta() -> dict | None:
    if not os.path.exists(config.DEMO_COHORT_META_PATH):
        return None
    with open(config.DEMO_COHORT_META_PATH, "r", encoding="utf-8") as handle:
        return json.load(handle)


def case_to_patient(case: pd.Series) -> dict:
    """Turn a stored example case into the input dict the preprocessor takes."""
    return {
        "EDAD": representative_age(case["EDAD_BAND"]),
        "SEXO": str(case["SEXO"]).strip(),
        "DENST": float(case["DENST"]),
        "HEMATT": str(case["HEMATT"]).strip(),
        "RBO": float(case["RBO"]),
        "WBCO": float(case["WBCO"]),
        "EC": float(case["EC"]),
        "BACTS": float(case["BACTS"]),
        "LEUT": str(case["LEUT"]).strip(),
        "NITT": str(case["NITT"]).strip(),
        "PROTT": str(case["PROTT"]).strip(),
        "BACT_INFO": str(case["BACT_INFO"]).strip(),
    }


def case_labels(frame: pd.DataFrame) -> dict[str, str]:
    """Selector labels: the case id, its band, and the culture that followed."""
    labels = {}
    for _, case in frame.iterrows():
        outcome = "culture +" if int(case["culture_positive"]) == 1 else "culture -"
        labels[str(case["case_id"])] = (
            f"{case['case_id']}  ·  {case['band']}  ·  {outcome}"
        )
    return labels
