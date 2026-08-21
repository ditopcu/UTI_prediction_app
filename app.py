"""
UTI risk calculator - demonstration of the deployed urinalysis-only model.

Three tabs: the single-request calculator, a short description of what the model
is, and bulk scoring of an uploaded file. Layout and styling live here; the
scoring, the encoding and the artefact checks do not.
"""

from __future__ import annotations

import pandas as pd
import streamlit as st

import config
import cohort as cohort_module
import inference
import plotting
from i18n import DEFAULT_LANGUAGE, LANGUAGES, t
from lis_preprocess import PreprocessError

st.set_page_config(
    page_title="UTI risk calculator",
    page_icon="🧪",
    layout="wide",
)

st.markdown(
    """
<style>
  /* Only the sides and the bottom are set. The top padding is deliberately left
     to Streamlit, because that is what clears its fixed header, and the header
     is taller on Community Cloud than in local development. Overriding it put
     the first element, the regulatory notice, underneath the toolbar.

     The generous bottom padding is load-bearing for a different reason: the
     main area is its own scroll container, and without it the last control sits
     flush against the edge with nothing below it to scroll to. */
  .block-container { padding-left: 1.5rem !important; padding-right: 1.5rem !important;
                     padding-bottom: 4rem !important;
                     max-width: 1080px !important; margin: 0 auto !important; }
  /* Streamlit's header stays fixed, deliberately. Taking it out of fixed
     positioning puts its height back into the flow while the main section is
     still sized to the full viewport, which pushes the bottom of the page
     below the window where it cannot be scrolled to. */
  h1 { font-size: 1.65rem !important; margin: 0.1rem 0 0.1rem 0 !important; }
  h2 { font-size: 1.2rem !important; }
  h3 { font-size: 1.02rem !important; }
  [data-testid="stMarkdownContainer"] p { margin-bottom: 0.35rem !important; }
  [data-testid="stTabs"] button { font-size: 14px !important; font-weight: 600 !important; }
  /* The notice must not scroll away. A sticky div can only move within its own
     parent, and Streamlit gives every element a wrapper exactly its own height,
     so the wrapper is what gets pinned. */
  [data-testid="stElementContainer"]:has(.use-notice) {
      position: sticky;
      /* Parked below the fixed header rather than at 0, which would slide the
         notice under the toolbar as soon as the page scrolls. */
      top: 3.75rem;
      z-index: 999; background: #FFFFFF; padding-bottom: 0.2rem;
  }
  .use-notice { background: #FFF4E5; border: 1px solid #E8A33D; border-left: 5px solid #C77700;
                border-radius: 5px; padding: 0.5rem 0.8rem; margin: 0 0 0.5rem 0;
                color: #5A3A00; font-size: 0.83rem; line-height: 1.4; }
  .use-notice strong { color: #8A4B00; }
  .lis-block { background: #F5F7F9; border: 1px solid #DDE3E8; border-radius: 6px;
               padding: 0.7rem 0.9rem; margin-top: 0.3rem; }
  .lis-row { display: flex; justify-content: space-between; gap: 1rem;
             padding: 0.22rem 0; border-bottom: 1px dotted #CFD8DD; }
  .lis-row:last-of-type { border-bottom: none; }
  .lis-name { color: #37474F; font-size: 0.86rem; }
  .lis-value { font-weight: 700; color: #1A1A1A; font-size: 0.9rem; }
  .lis-comment { margin-top: 0.55rem; padding: 0.5rem 0.65rem; background: #FFFFFF;
                 border-left: 3px solid #5D6D7E; font-size: 0.85rem; color: #263238; }
  .lis-comment-en { color: #607D8B; font-style: italic; font-size: 0.8rem; margin-top: 0.3rem; }
</style>
""",
    unsafe_allow_html=True,
)


# ── Language ────────────────────────────────────────────────────────────
if "lang" not in st.session_state:
    st.session_state.lang = DEFAULT_LANGUAGE

with st.sidebar:
    # The label is bilingual rather than translated. A widget's label is an
    # argument, so it is fixed before the widget can report the language just
    # chosen; a translated label would therefore always show the previous
    # language and correct itself only on the next interaction.
    st.selectbox(
        "Language / Idioma",
        options=list(LANGUAGES),
        format_func=lambda code: LANGUAGES[code],
        key="lang",
    )

lang = st.session_state.lang


def tr(key: str, **kwargs) -> str:
    return t(key, lang, **kwargs)


# ── The notice, pinned above the tabs so it is on every screen ──────────
st.markdown(
    f'<div class="use-notice">⚠️ <strong>{tr("notice_lead")}</strong> {tr("notice_body")}</div>',
    unsafe_allow_html=True,
)

st.title(tr("app_title"))
st.caption(tr("app_subtitle"))

# ── Artefact integrity ──────────────────────────────────────────────────
# Checked before anything can be scored. The rest of the sidebar is built
# further down, once the form defaults exist, so that the example-case selector
# can sit directly under the language control.
integrity_ok, integrity_detail = config.artefacts_verified()

if not integrity_ok:
    with st.sidebar:
        st.divider()
        st.error(tr("integrity_failed_title"))
    st.error(f"**{tr('integrity_failed_title')}** — {tr('integrity_failed_body')}")
    st.json(integrity_detail)
    st.stop()


# ── Field option maps ───────────────────────────────────────────────────
SEXO_LABELS = {"M": tr("sex_female"), "H": tr("sex_male")}
NEG = tr("negative")
DIPSTICK_LABELS = {"Negativo": NEG}
NITT_LABELS = {"Negativo": NEG, "Positivo": tr("positive")}
BACT_INFO_LABELS = {
    config.BACT_INFO_VALUES[0]: tr("bact_info_gram_neg"),
    config.BACT_INFO_VALUES[1]: tr("bact_info_gram_pos"),
    config.BACT_INFO_VALUES[2]: tr("bact_info_mixed"),
    config.BACT_INFO_VALUES[3]: tr("bact_info_none"),
}

FORM_DEFAULTS = {
    # EDAD is held as a float because its widget bounds are floats; Streamlit
    # rejects a session value whose type disagrees with min_value/max_value.
    # It is cast back to an int at scoring time.
    "EDAD": float(config.NUMERIC_FIELDS["EDAD"]["default"]),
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

for field, value in FORM_DEFAULTS.items():
    st.session_state.setdefault(f"in_{field}", value)


def invalidate_result() -> None:
    """Withdraw the displayed result as soon as any input changes.

    Without this the panel would keep showing the previous probability beside
    edited inputs, which is the one failure mode a calculator must not have.
    """
    st.session_state["show_result"] = False


def number_input(field: str, label: str) -> float:
    spec = config.NUMERIC_FIELDS[field]
    return st.number_input(
        label,
        min_value=spec["min"],
        max_value=spec["max"],
        step=spec["step"],
        format=f"%.{spec['decimals']}f",
        key=f"in_{field}",
        on_change=invalidate_result,
    )


def select_input(field: str, label: str, options: list, labels: dict) -> str:
    return st.selectbox(
        label,
        options=options,
        format_func=lambda value: labels.get(value, value),
        key=f"in_{field}",
        on_change=invalidate_result,
    )


# ── Sidebar: example cases ──────────────────────────────────────────────
# Deliberately in the sidebar rather than in the tab: picking a case is how most
# visitors will start, and from here it stays reachable while the form is being
# read. Placing it before the tabs also means the input widgets do not exist yet
# when Load writes to session state, which is the only point at which Streamlit
# permits writing to a widget-bound key.
demo = cohort_module.load_demo_cohort()


def load_selected_case() -> None:
    """Apply the picked example case to the form and score it.

    This runs as a widget callback, which Streamlit executes before the script
    body. That is what makes it legal to write the `in_*` keys here: the input
    widgets bound to them have not been created yet on this run.

    Choosing the empty option clears the case rather than leaving the previous
    one loaded, so the selector always describes what the form holds.
    """
    chosen = st.session_state.get("demo_choice")
    if demo is None or chosen is None:
        st.session_state.pop("demo_patient", None)
        st.session_state.pop("demo_outcome", None)
        st.session_state["show_result"] = False
        return

    case = demo[demo["case_id"] == chosen].iloc[0]
    loaded = cohort_module.case_to_patient(case)
    loaded["EDAD"] = float(loaded["EDAD"])
    for field, value in loaded.items():
        st.session_state[f"in_{field}"] = value

    # The stored culture belongs to this exact request. Keeping a copy lets the
    # result panel withdraw the outcome as soon as a field is edited, instead of
    # attributing a real culture to values the user has since changed.
    st.session_state["demo_patient"] = dict(loaded, EDAD=int(loaded["EDAD"]))
    st.session_state["demo_outcome"] = int(case["culture_positive"])
    st.session_state["show_result"] = True


with st.sidebar:
    st.divider()
    st.markdown(f"**{tr('demo_heading')}**")

    if demo is None:
        st.caption(tr("demo_missing"))
    else:
        labels = cohort_module.case_labels(demo)
        st.selectbox(
            tr("demo_select"),
            options=[None] + list(labels),
            format_func=lambda cid: tr("demo_none") if cid is None else labels[cid],
            key="demo_choice",
            on_change=load_selected_case,
        )

with st.sidebar:
    st.divider()
    st.success(tr("integrity_ok"))
    st.caption(f"model md5 `{integrity_detail['model']['found']}`")
    st.markdown(f"[{tr('method_source')}]({config.SOURCE_REPO_URL})")
    st.markdown(f"[Zenodo]({config.ZENODO_CONCEPT_DOI})")
    st.caption(f"v{config.APP_VERSION}")


tab_calculator, tab_method, tab_batch = st.tabs(
    [tr("tab_calculator"), tr("tab_method"), tr("tab_batch")]
)


# ════════════════════════════════════════════════════════════════════════
#  CALCULATOR
# ════════════════════════════════════════════════════════════════════════
with tab_calculator:
    # Deferred actions are applied here, before any widget is instantiated.
    # Streamlit refuses to let a widget-bound session value be reassigned after
    # its widget has been created, so a button further down the page can only
    # request a change, never make one.
    if st.session_state.pop("_reset_requested", False):
        for field, value in FORM_DEFAULTS.items():
            st.session_state[f"in_{field}"] = value
        st.session_state.pop("demo_outcome", None)
        st.session_state.pop("demo_patient", None)

    left, right = st.columns([1.05, 1])

    with left:
        st.subheader(tr("form_heading"))

        st.markdown(f"**{tr('form_demographics')}**")
        demo_a, demo_b = st.columns(2)
        with demo_a:
            number_input("EDAD", tr("field_EDAD"))
        with demo_b:
            select_input("SEXO", tr("field_SEXO"), config.SEXO_VALUES, SEXO_LABELS)

        st.markdown(f"**{tr('form_dipstick')}**")
        dip_a, dip_b = st.columns(2)
        with dip_a:
            number_input("DENST", tr("field_DENST"))
            select_input("LEUT", tr("field_LEUT"), config.LEUT_VALUES, DIPSTICK_LABELS)
            select_input("NITT", tr("field_NITT"), config.NITT_VALUES, NITT_LABELS)
        with dip_b:
            select_input("HEMATT", tr("field_HEMATT"), config.HEMATT_VALUES, DIPSTICK_LABELS)
            select_input("PROTT", tr("field_PROTT"), config.PROTT_VALUES, DIPSTICK_LABELS)

        st.markdown(f"**{tr('form_sediment')}**")
        sed_a, sed_b = st.columns(2)
        with sed_a:
            number_input("WBCO", tr("field_WBCO"))
            number_input("RBO", tr("field_RBO"))
        with sed_b:
            number_input("BACTS", tr("field_BACTS"))
            number_input("EC", tr("field_EC"))
        select_input("BACT_INFO", tr("field_BACT_INFO"),
                     config.BACT_INFO_VALUES, BACT_INFO_LABELS)

        act_a, act_b = st.columns([1, 1])
        with act_a:
            if st.button(tr("calculate"), type="primary", use_container_width=True):
                st.session_state["show_result"] = True
        with act_b:
            if st.button(tr("reset"), use_container_width=True):
                st.session_state["_reset_requested"] = True
                st.session_state["show_result"] = False
                st.rerun()

    with right:
        st.subheader(tr("result_heading"))

        patient = {field: st.session_state[f"in_{field}"] for field in FORM_DEFAULTS}
        patient["EDAD"] = int(patient["EDAD"])

        result = None
        if not st.session_state.get("show_result", False):
            st.info(tr("press_calculate"))
        else:
            try:
                result = inference.score(patient)
            except PreprocessError as error:
                message = str(error)
                st.error(f"**{tr('error_heading')}**")
                if "99999" in message:
                    st.warning(tr("error_equipment"))
                elif "EDAD" in message:
                    st.warning(tr("error_age"))
                else:
                    st.warning(message)

        if result is not None:
            call_text = tr("call_high") if result["binary_call"] else tr("call_low")
            st.markdown(
                plotting.probability_meter(result["probability"], tr("probability")),
                unsafe_allow_html=True,
            )
            st.markdown(f"**{tr('binary_call')}:** {call_text}")

            # Report the culture only while the form still encodes to the loaded
            # case. Comparing the encoded vectors rather than the raw fields is
            # both stricter and more forgiving in the right places: a display
            # rounding that the model cannot see does not withdraw the outcome,
            # while any edit the model can see does.
            if inference.same_request(st.session_state.get("demo_patient"),
                                      result["features"]):
                outcome = st.session_state.get("demo_outcome")
                label = tr("culture_positive") if outcome == 1 else tr("culture_negative")
                st.caption(f"{tr('demo_outcome')}: **{label}**")

            if inference.at_bacteria_ceiling(patient):
                st.caption(tr("bacteria_ceiling"))

            st.markdown(f"##### {tr('lis_heading')}")
            st.caption(tr("lis_explain"))
            st.markdown(
                f"""
<div class="lis-block">
  <div class="lis-row">
    <span class="lis-name">{config.LIS_TEST_PROBABILITY}</span>
    <span class="lis-value">{result['probability']:.4f}</span>
  </div>
  <div class="lis-row">
    <span class="lis-name">{config.LIS_TEST_BINARY}</span>
    <span class="lis-value">{result['binary_call']}</span>
  </div>
  <div class="lis-comment">{result['comment_es']}</div>
  <div class="lis-comment-en">{result['comment_en']}</div>
</div>
""",
                unsafe_allow_html=True,
            )

            st.markdown(f"##### {tr('shap_heading')}")
            st.caption(tr("shap_explain"))
            contributions, base_value = inference.shap_contributions(result["features"])
            st.plotly_chart(
                plotting.shap_bars(contributions, tr("shap_pushes_up"), tr("shap_pushes_down")),
                use_container_width=True,
                key="shap_chart",
            )
            st.caption(f"{tr('shap_baseline')}: {base_value:+.3f} (log-odds)")


# ════════════════════════════════════════════════════════════════════════
#  METHOD
# ════════════════════════════════════════════════════════════════════════
with tab_method:
    st.subheader(tr("method_heading"))

    for heading, body in (
        ("method_what", "method_what_body"),
        ("method_inputs", "method_inputs_body"),
        ("method_threshold", "method_threshold_body"),
        ("method_limits", "method_limits_body"),
    ):
        st.markdown(f"##### {tr(heading)}")
        st.write(tr(body))

    st.markdown(f"##### {tr('method_source')}")
    st.write(tr("method_source_body"))
    st.markdown(
        f"- {config.SOURCE_REPO_URL}\n"
        f"- {config.ZENODO_CONCEPT_DOI}"
    )

    meta = cohort_module.load_demo_meta()
    if meta is not None:
        st.markdown(f"##### {tr('method_demo_cohort')}")
        st.json(meta, expanded=False)


# ════════════════════════════════════════════════════════════════════════
#  BULK SCORING
# ════════════════════════════════════════════════════════════════════════
with tab_batch:
    st.subheader(tr("batch_heading"))
    st.write(tr("batch_explain"))
    st.warning(tr("batch_privacy"))
    st.caption(tr("batch_limits",
                  rows=config.UPLOAD_MAX_ROWS,
                  mb=config.UPLOAD_MAX_BYTES // (1024 * 1024)))

    st.download_button(
        tr("batch_template"),
        data=inference.template_frame().to_csv(index=False).encode("utf-8"),
        file_name="uti_batch_template.csv",
        mime="text/csv",
    )

    uploaded = st.file_uploader(tr("batch_upload"), type=["csv", "xlsx"])

    if uploaded is not None:
        payload = uploaded.getvalue()
        if len(payload) > config.UPLOAD_MAX_BYTES:
            st.error(tr("batch_too_large", mb=config.UPLOAD_MAX_BYTES // (1024 * 1024)))
        else:
            if uploaded.name.lower().endswith(".csv"):
                frame = pd.read_csv(uploaded)
            else:
                frame = pd.read_excel(uploaded)

            missing = [c for c in config.UPLOAD_COLUMNS if c not in frame.columns]
            if missing:
                st.error(tr("batch_missing_columns", cols=", ".join(missing)))
            elif len(frame) > config.UPLOAD_MAX_ROWS:
                st.error(tr("batch_too_many_rows", n=len(frame), rows=config.UPLOAD_MAX_ROWS))
            else:
                scored, rejected = inference.score_frame(frame)
                st.success(tr("batch_done", ok=len(scored), total=len(frame),
                              failed=len(rejected)))

                if not scored.empty:
                    st.markdown(f"##### {tr('batch_summary')}")
                    positives = int(scored["binary_call"].sum())
                    summary_a, summary_b, summary_c = st.columns(3)
                    summary_a.metric(tr("call_high"), positives)
                    summary_b.metric(tr("call_low"), len(scored) - positives)
                    summary_c.metric("median probability",
                                     f"{scored['probability'].median():.3f}")
                    st.dataframe(scored, use_container_width=True, hide_index=True)

                if rejected:
                    st.markdown(f"##### {tr('batch_rejected')}")
                    st.dataframe(
                        pd.DataFrame(rejected).rename(
                            columns={"row": tr("batch_row"), "reason": tr("batch_reason")}),
                        use_container_width=True, hide_index=True,
                    )

                st.caption(tr("batch_no_download_note"))
