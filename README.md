# UTI risk calculator

A demonstration of the urinalysis-only machine-learning model that predicts urine-culture
positivity and is deployed in routine laboratory reporting at Hospital Universitario San Juan de
Alicante.

**Live application: <https://cds-uti.streamlit.app/>**

> **Research and demonstration use only.** This is not a medical device and the output has no
> diagnostic value. The same notice appears, non-dismissible, on every screen of the application.
> The model was developed and validated in the emergency-department population of a single
> hospital; any other laboratory must validate it in its own population before any use.

The model, the training code and the deployment path live in a separate repository:
<https://github.com/ditopcu/UTI_prediction> (archived at
[10.5281/zenodo.21769698](https://doi.org/10.5281/zenodo.21769698)). This repository holds only
the interface.

---

## Quick start

```bash
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt   # Windows
.venv\Scripts\python -m streamlit run app.py
```

Python 3.12. No GPU, no network access at runtime, no API key.

---

## What it does

Three tabs:

| Tab | Purpose |
|-----|---------|
| **Calculator** | One request at a time. Twelve urinalysis fields in, a probability, the binary call at 0.50, the two results and the Spanish comment the laboratory system receives, and a TreeSHAP breakdown of what drove the estimate. |
| **Method** | What the model estimates, what it takes as input, why the threshold is fixed, and where it should not be trusted. No performance figures are quoted here; those belong to the manuscript. |
| **Bulk scoring** | Score an uploaded file of de-identified records with the same model. |

The interface is available in English and Spanish. The comment written into the laboratory system
is always shown in Spanish, because that is what a patient record actually contains; an English
rendering is placed beside it for readers of this page only.

---

## Project structure

```
app.py                  Streamlit UI orchestration; all layout and inline CSS
config.py               Paths, artefact hashes, field value sets, widget bounds, LIS text
i18n.py                 English and Spanish interface strings
inference.py            Model loading behind the integrity gate, scoring, SHAP, bulk scoring
plotting.py             Probability meter (HTML) and SHAP contribution chart (Plotly)
cohort.py               Loader for the bundled example cases
lis_preprocess.py       Deployment preprocessor, vendored byte-identically - never edited here

models/                 model_optuna.cbm, scaler_params.json, uti_models_meta.json
data/                   demo_cohort.csv (+ meta), when bundled
tools/                  build_demo_cohort.py - provenance of the example cases
tests/                  encoding parity and artefact-integrity guards
```

### Vendored, not reimplemented

`lis_preprocess.py` is a byte-identical copy of the preprocessor used by the deployed service. It
is never edited in this repository: to change it, change it upstream and copy it again. The same
holds for `models/model_optuna.cbm`.

Both files are checked on every start against the md5 recorded in `config.py`. On a mismatch the
application refuses to score anything and says so, rather than producing numbers that cannot be
traced to the published model. `tests/test_preprocess_parity.py` enforces the same invariant in
CI, along with every encoding rule the page depends on.

---

## Inputs

Twelve fields are collected and encoded into the sixteen features the model was trained on:

| Field | Values |
|-------|--------|
| `EDAD` | Age in years, 18 or above |
| `SEXO` | `M` = *mujer*, female · `H` = *hombre*, male |
| `DENST` | Specific gravity |
| `HEMATT` | `Negativo` · `10` · `20` · `50` · `250` |
| `LEUT` | `Negativo` · `25` · `75` · `500` |
| `NITT` | `Negativo` · `Positivo` |
| `PROTT` | `Negativo` · `15` · `30` · `100` · `300` · `1000` |
| `RBO` `WBCO` `EC` `BACTS` | Automated sediment counts, as the analyser reports them |
| `BACT_INFO` | The analyser's scattergram gram text |

Two deliberate omissions:

- **No units are printed** for the sediment counts. The source documentation does not state them,
  and asserting an unverified unit would be worse than omitting it.
- **Age is only ever a band.** The encoding reduces age to a single indicator for the 28-37 band,
  so the model cannot distinguish a 40-year-old from a 47-year-old. The Method tab says so, and
  the test suite asserts it.

The application refuses exactly what the deployed service refuses: an age below 18, and a
red-blood-cell count of 99999, which is the analyser's error value.

---

## The example cases

`data/demo_cohort.csv` holds de-identified records drawn from the study's hold-out partition, so
that no training row is published. They are spread evenly across six probability bands, including
cases either side of the 0.50 threshold, and each carries the culture result that actually
followed.

`tools/build_demo_cohort.py` documents how the file was produced. It needs the restricted clinical
dataset and cannot be run outside the institution. Every published case is rebuilt from the source
export through the deployment preprocessor and checked against the encoded model input before it
is written, so a case that does not reproduce is dropped rather than shipped. Exact ages are
replaced by the 10-year band, which the script verifies leaves the probability bit-identical.

If the file is absent the application still runs; the example selector simply reports that no
cases are bundled.

---

## Bulk scoring and privacy

Uploads are capped at 500 rows and 5 MB. A file is read into memory, used for the current session
only, and never written to disk. Results are shown on screen and are not offered as a download, so
that uploaded clinical values leave no file behind. The page asks for de-identified data only: no
identifier is needed to score a request, and none is used.

Rows the preprocessor refuses are listed with the reason rather than dropped silently, so a user
can see exactly which requests the live service would also refuse.

---

## Deployment

Deployed on Streamlit Community Cloud at <https://cds-uti.streamlit.app/>, from this repository's
`main` branch with `app.py` as the entry point. `.streamlit/config.toml` pins a light theme and
disables usage telemetry. Commits pushed to `main` are picked up automatically and appear in the
live app within moments; a change to `requirements.txt` triggers a slower full redeploy. Rebooting
from the app's management page is only needed if an update fails to appear.

---

## Licence

MIT, matching the upstream repository. The bundled model file arrives under that licence already,
so a different one here would only put the two in conflict. The licence covers the code and the
bundled model; the example cohort is released for demonstration alongside it.
