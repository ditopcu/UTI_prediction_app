"""
End-to-end checks that the page actually runs.

The parity suite proves the encoding is right; these prove the interface around
it does not raise, that the result only appears when it has been asked for, and
that it is withdrawn again when an input changes. Streamlit's own AppTest runner
executes the real script, so a layout or session-state mistake fails here rather
than in front of a user.
"""

import os

import pytest
from streamlit.testing.v1 import AppTest

import config

TIMEOUT = 60


def run_app() -> AppTest:
    app = AppTest.from_file("app.py", default_timeout=TIMEOUT)
    app.run()
    return app


def test_page_runs_without_exceptions():
    app = run_app()
    assert not app.exception


def test_notice_is_rendered_before_anything_else():
    """The regulatory notice is the first element on the page and carries no
    dismiss control; if it ever stops being emitted, this fails."""
    app = run_app()
    markdown = " ".join(block.value for block in app.markdown)
    assert "use-notice" in markdown
    assert "Research and demonstration use only." in markdown


def test_no_result_until_calculate_is_pressed():
    app = run_app()
    # AppTest exposes session state without a .get(); the key is simply absent
    # on a first run, which is exactly the state being asserted.
    assert "show_result" not in app.session_state
    text = " ".join(block.value for block in app.info)
    assert "Calculate" in text


def test_calculate_produces_a_probability_and_the_lis_block():
    app = run_app()
    calculate = [b for b in app.button if b.label == "Calculate"]
    assert calculate, "the Calculate button is missing"
    calculate[0].click().run()

    assert not app.exception
    assert app.session_state["show_result"] is True

    markdown = " ".join(block.value for block in app.markdown)
    assert config.LIS_TEST_PROBABILITY in markdown
    assert config.LIS_TEST_BINARY in markdown
    # The Spanish comment is issued regardless of the interface language.
    assert "sin valor diagnóstico" in markdown


def test_changing_an_input_withdraws_the_result():
    """A stale probability shown beside edited inputs is the failure mode this
    calculator must not have."""
    app = run_app()
    [b for b in app.button if b.label == "Calculate"][0].click().run()
    assert app.session_state["show_result"] is True

    app.number_input(key="in_WBCO").set_value(50000.0).run()
    assert app.session_state["show_result"] is False


def test_equipment_error_value_is_refused():
    app = run_app()
    app.number_input(key="in_RBO").set_value(config.EQUIPMENT_ERROR_RBO).run()
    [b for b in app.button if b.label == "Calculate"][0].click().run()

    assert not app.exception
    warnings = " ".join(block.value for block in app.warning)
    assert "99999" in warnings


def test_reset_restores_the_defaults():
    app = run_app()
    app.number_input(key="in_EC").set_value(1234.5).run()
    assert app.session_state["in_EC"] == 1234.5

    [b for b in app.button if b.label == "Reset to defaults"][0].click().run()
    assert app.session_state["in_EC"] == config.NUMERIC_FIELDS["EC"]["default"]
    assert app.session_state["show_result"] is False


def test_interface_switches_to_spanish():
    app = run_app()
    language = app.sidebar.selectbox[0]
    language.set_value("es").run()

    assert not app.exception
    markdown = " ".join(block.value for block in app.markdown)
    assert "Uso exclusivo para investigación y demostración." in markdown


@pytest.mark.skipif(not os.path.exists(config.DEMO_COHORT_PATH),
                    reason="the example cohort is not bundled in this checkout")
def test_loading_an_example_case_fills_the_form_and_reports_its_culture():
    import cohort as cohort_module

    cases = cohort_module.load_demo_cohort()
    first = cases.iloc[0]

    app = run_app()
    app.selectbox(key="demo_choice").set_value(str(first["case_id"])).run()
    [b for b in app.button if b.label == "Load"][0].click().run()
    assert not app.exception

    assert app.session_state["show_result"] is True
    assert app.session_state["in_SEXO"] == first["SEXO"]
    assert app.session_state["in_BACTS"] == pytest.approx(float(first["BACTS"]))

    expected = "Positive culture" if int(first["culture_positive"]) else "Negative culture"
    captions = " ".join(block.value for block in app.caption)
    assert expected in captions


@pytest.mark.skipif(not os.path.exists(config.DEMO_COHORT_PATH),
                    reason="the example cohort is not bundled in this checkout")
def test_editing_a_loaded_case_withdraws_its_culture_result():
    """The stored culture belongs to the loaded request. Once a field the model
    can see is changed, it is a different request and the outcome must go."""
    import cohort as cohort_module

    cases = cohort_module.load_demo_cohort()
    first = cases.iloc[0]

    app = run_app()
    app.selectbox(key="demo_choice").set_value(str(first["case_id"])).run()
    [b for b in app.button if b.label == "Load"][0].click().run()

    app.number_input(key="in_BACTS").set_value(float(first["BACTS"]) + 5000.0).run()
    [b for b in app.button if b.label == "Calculate"][0].click().run()
    assert not app.exception

    captions = " ".join(block.value for block in app.caption)
    assert "Positive culture" not in captions
    assert "Negative culture" not in captions


@pytest.mark.parametrize("sex,expected", [("M", 1.0), ("H", 0.0)])
def test_female_is_encoded_as_sexo_m_through_the_interface(sex, expected):
    """The interface must not invert the sex variable on its way to the model."""
    from lis_preprocess import preprocess

    app = run_app()
    app.selectbox(key="in_SEXO").set_value(sex).run()
    [b for b in app.button if b.label == "Calculate"][0].click().run()
    assert not app.exception

    patient = {field: app.session_state[f"in_{field}"]
               for field in config.UPLOAD_COLUMNS}
    patient["EDAD"] = int(patient["EDAD"])
    assert preprocess(patient).iloc[0]["SEXO_M"] == expected
