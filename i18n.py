"""
English and Spanish interface text.

One dictionary, one lookup. Keys are grouped by where they appear so that a
missing translation is obvious when reading, and `t()` falls back to English
rather than raising, because a half-translated page is better than a crash.

The Spanish comment issued into the laboratory system is NOT here: it is a
clinical artefact, lives in `config`, and is shown in Spanish regardless of the
interface language.
"""

LANGUAGES = {"en": "English", "es": "Español"}
DEFAULT_LANGUAGE = "en"

TEXT = {
    # ── Page furniture ──────────────────────────────────────────────────
    "page_title": {
        "en": "UTI risk calculator",
        "es": "Calculadora de riesgo de ITU",
    },
    "app_title": {
        "en": "Urinalysis-only UTI risk calculator",
        "es": "Calculadora de riesgo de ITU basada solo en el análisis de orina",
    },
    "app_subtitle": {
        "en": "Demonstration of the model deployed at Hospital Universitario San Juan de Alicante",
        "es": "Demostración del modelo implantado en el Hospital Universitario San Juan de Alicante",
    },
    # Note: the language selector's own label is not here. It is hardcoded
    # bilingually in the page, because a widget label is fixed before the widget
    # can report the language the user just picked.

    # ── The non-dismissible notice ──────────────────────────────────────
    "notice_lead": {
        "en": "Research and demonstration use only.",
        "es": "Uso exclusivo para investigación y demostración.",
    },
    "notice_body": {
        "en": (
            "This is not a medical device and the output has no diagnostic value. "
            "The result is an algorithmic estimate of the probability of a positive "
            "urine culture, derived from routine urinalysis parameters at a fixed "
            "decision threshold of 0.50. It must not be used to guide patient care. "
            "The model was developed and validated in the emergency-department "
            "population of a single hospital; any other laboratory must validate it "
            "in its own population before any use."
        ),
        "es": (
            "No es un producto sanitario y el resultado carece de valor diagnóstico. "
            "El resultado es una estimación algorítmica de la probabilidad de "
            "urocultivo positivo, obtenida a partir de parámetros del análisis de "
            "orina rutinario con un umbral de decisión fijo de 0,50. No debe "
            "utilizarse para guiar la asistencia al paciente. El modelo se desarrolló "
            "y validó en la población de urgencias de un único hospital; cualquier "
            "otro laboratorio debe validarlo en su propia población antes de "
            "cualquier uso."
        ),
    },

    # ── Tabs ────────────────────────────────────────────────────────────
    "tab_calculator": {"en": "Calculator", "es": "Calculadora"},
    "tab_method": {"en": "Method", "es": "Método"},
    "tab_batch": {"en": "Bulk scoring", "es": "Cálculo por lotes"},

    # ── Integrity gate ──────────────────────────────────────────────────
    "integrity_failed_title": {
        "en": "Scoring is disabled",
        "es": "El cálculo está desactivado",
    },
    "integrity_failed_body": {
        "en": (
            "The bundled model or preprocessor does not match the published release, "
            "so any result would not be traceable to the model described in the "
            "manuscript. Restore the released files to enable scoring."
        ),
        "es": (
            "El modelo o el preprocesador incluidos no coinciden con la versión "
            "publicada, por lo que ningún resultado sería atribuible al modelo "
            "descrito en el manuscrito. Restaure los archivos publicados para "
            "reactivar el cálculo."
        ),
    },
    "integrity_ok": {
        "en": "Model verified against the published release",
        "es": "Modelo verificado frente a la versión publicada",
    },

    # ── Form ────────────────────────────────────────────────────────────
    "form_heading": {"en": "Urinalysis input", "es": "Datos del análisis de orina"},
    "form_demographics": {"en": "Demographics", "es": "Datos demográficos"},
    "form_dipstick": {"en": "Dipstick", "es": "Tira reactiva"},
    "form_sediment": {"en": "Automated sediment", "es": "Sedimento automatizado"},
    "calculate": {"en": "Calculate", "es": "Calcular"},
    "reset": {"en": "Reset to defaults", "es": "Restablecer valores"},
    "press_calculate": {
        "en": "Enter the urinalysis values and select Calculate. Changing any field clears the result.",
        "es": "Introduzca los valores del análisis de orina y pulse Calcular. Al modificar cualquier campo se borra el resultado.",
    },

    "field_EDAD": {"en": "Age (years)", "es": "Edad (años)"},
    "field_SEXO": {"en": "Sex", "es": "Sexo"},
    "field_DENST": {"en": "Specific gravity", "es": "Densidad"},
    "field_HEMATT": {"en": "Blood", "es": "Hemoglobina"},
    "field_LEUT": {"en": "Leukocyte esterase", "es": "Leucocitos (tira)"},
    "field_NITT": {"en": "Nitrite", "es": "Nitritos"},
    "field_PROTT": {"en": "Protein", "es": "Proteínas"},
    "field_RBO": {"en": "Red blood cells", "es": "Hematíes"},
    "field_WBCO": {"en": "White blood cells", "es": "Leucocitos"},
    "field_EC": {"en": "Epithelial cells", "es": "Células epiteliales"},
    "field_BACTS": {"en": "Bacteria", "es": "Bacterias"},
    "field_BACT_INFO": {"en": "Scattergram gram information", "es": "Información GRAM del escategrama"},

    "sex_female": {"en": "Female", "es": "Mujer"},
    "sex_male": {"en": "Male", "es": "Hombre"},
    "negative": {"en": "Negative", "es": "Negativo"},
    "positive": {"en": "Positive", "es": "Positivo"},

    "bact_info_gram_neg": {"en": "Gram negative", "es": "Gram negativo"},
    "bact_info_gram_pos": {"en": "Gram positive", "es": "Gram positivo"},
    "bact_info_mixed": {"en": "Gram negative and gram positive", "es": "Gram negativo y gram positivo"},
    "bact_info_none": {"en": "No gram information", "es": "Sin información GRAM"},

    "no_units_note": {
        "en": (
            "Sediment counts are entered as the analyser reports them. Units are not "
            "printed here because the source documentation does not state them."
        ),
        "es": (
            "Los recuentos del sedimento se introducen tal como los informa el "
            "analizador. No se indican unidades porque la documentación de origen "
            "no las especifica."
        ),
    },

    # ── Demo cases ──────────────────────────────────────────────────────
    "demo_heading": {"en": "Example cases", "es": "Casos de ejemplo"},
    "demo_select": {"en": "Load an example case", "es": "Cargar un caso de ejemplo"},
    "demo_none": {"en": "None (enter values manually)", "es": "Ninguno (introducir valores manualmente)"},
    "demo_load": {"en": "Load", "es": "Cargar"},
    "demo_missing": {
        "en": "The example cohort is not bundled with this deployment.",
        "es": "La cohorte de ejemplo no está incluida en esta instalación.",
    },
    "demo_age_note": {
        "en": (
            "The age shown is the midpoint of the case's 10-year band. Exact ages are "
            "not published, and the model only distinguishes the 28-37 band, so the "
            "probability is unaffected."
        ),
        "es": (
            "La edad mostrada es el punto medio del intervalo de 10 años del caso. No "
            "se publican edades exactas y el modelo solo distingue el intervalo 28-37, "
            "por lo que la probabilidad no se ve afectada."
        ),
    },
    "demo_outcome": {"en": "Culture result for this case", "es": "Resultado del cultivo de este caso"},
    "culture_positive": {"en": "Positive culture", "es": "Cultivo positivo"},
    "culture_negative": {"en": "Negative culture", "es": "Cultivo negativo"},

    # ── Result ──────────────────────────────────────────────────────────
    "result_heading": {"en": "Result", "es": "Resultado"},
    "probability": {"en": "Probability of a positive culture", "es": "Probabilidad de urocultivo positivo"},
    "binary_call": {"en": "Binary call at 0.50", "es": "Decisión binaria a 0,50"},
    "call_high": {"en": "High probability", "es": "Alta probabilidad"},
    "call_low": {"en": "Low probability", "es": "Baja probabilidad"},
    "lis_heading": {
        "en": "What the laboratory system receives",
        "es": "Lo que recibe el sistema de laboratorio",
    },
    "lis_explain": {
        "en": (
            "Every eligible urinalysis is reported with two additional results and one "
            "comment. The comment is always issued in Spanish; the English rendering "
            "below is for readers of this page only."
        ),
        "es": (
            "Cada análisis de orina elegible se informa con dos resultados adicionales "
            "y un comentario. El comentario se emite siempre en español; la versión "
            "inglesa que aparece más abajo es solo para los lectores de esta página."
        ),
    },
    "shap_heading": {"en": "What drove this result", "es": "Qué determinó este resultado"},
    "shap_explain": {
        "en": (
            "TreeSHAP contributions for this request, in log-odds. Bars to the right "
            "push the estimate towards a positive culture, bars to the left away from "
            "it. Only the features the model uses are shown."
        ),
        "es": (
            "Contribuciones TreeSHAP de esta petición, en log-odds. Las barras hacia la "
            "derecha desplazan la estimación hacia un cultivo positivo y las barras "
            "hacia la izquierda en sentido contrario. Solo se muestran las variables "
            "que utiliza el modelo."
        ),
    },
    "shap_baseline": {"en": "Baseline", "es": "Valor base"},
    "shap_pushes_up": {"en": "Towards positive", "es": "Hacia positivo"},
    "shap_pushes_down": {"en": "Towards negative", "es": "Hacia negativo"},

    # ── Errors ──────────────────────────────────────────────────────────
    "error_heading": {"en": "The request was rejected", "es": "La petición fue rechazada"},
    "error_equipment": {
        "en": (
            "A red-blood-cell value of 99999 is the analyser's error code. The deployed "
            "service rejects such a request instead of scoring it, and so does this page."
        ),
        "es": (
            "Un valor de hematíes de 99999 es el código de error del analizador. El "
            "servicio implantado rechaza esa petición en lugar de calcularla, y esta "
            "página hace lo mismo."
        ),
    },
    "error_age": {
        "en": "The model is for adults; requests below 18 years are rejected.",
        "es": "El modelo es para adultos; se rechazan las peticiones de menores de 18 años.",
    },
    "bacteria_ceiling": {
        "en": (
            "The bacteria count is at the analyser's upper reporting limit, so the true "
            "value is higher than the figure used. The request is scored on the reported "
            "value, as it is in routine use."
        ),
        "es": (
            "El recuento de bacterias está en el límite superior de medida del analizador, "
            "por lo que el valor real es mayor que la cifra utilizada. La petición se "
            "calcula con el valor informado, igual que en el uso rutinario."
        ),
    },

    # ── Bulk scoring ────────────────────────────────────────────────────
    "batch_heading": {"en": "Score a file", "es": "Calcular un archivo"},
    "batch_explain": {
        "en": (
            "Upload de-identified urinalysis records to score them with the same model. "
            "The file is read into memory, used for this session only, and never written "
            "to disk or retained after the session ends."
        ),
        "es": (
            "Suba registros de análisis de orina anonimizados para calcularlos con el "
            "mismo modelo. El archivo se lee en memoria, se utiliza solo durante esta "
            "sesión y nunca se escribe en disco ni se conserva al finalizar la sesión."
        ),
    },
    "batch_privacy": {
        "en": (
            "Upload de-identified data only. Do not upload names, record numbers, dates "
            "of birth or any other direct identifier: none of them is needed to score a "
            "request."
        ),
        "es": (
            "Suba únicamente datos anonimizados. No suba nombres, números de historia, "
            "fechas de nacimiento ni ningún otro identificador directo: ninguno es "
            "necesario para calcular una petición."
        ),
    },
    "batch_template": {"en": "Download the template", "es": "Descargar la plantilla"},
    "batch_upload": {"en": "Excel or CSV file", "es": "Archivo Excel o CSV"},
    "batch_limits": {
        "en": "Up to {rows} rows and {mb} MB.",
        "es": "Hasta {rows} filas y {mb} MB.",
    },
    "batch_too_large": {
        "en": "The file exceeds the {mb} MB limit and was not read.",
        "es": "El archivo supera el límite de {mb} MB y no se ha leído.",
    },
    "batch_too_many_rows": {
        "en": "The file holds {n} rows; the limit is {rows}. Nothing was scored.",
        "es": "El archivo contiene {n} filas; el límite es {rows}. No se ha calculado nada.",
    },
    "batch_missing_columns": {
        "en": "These required columns are missing: {cols}",
        "es": "Faltan estas columnas obligatorias: {cols}",
    },
    "batch_done": {
        "en": "Scored {ok} of {total} rows. {failed} were rejected.",
        "es": "Se han calculado {ok} de {total} filas. {failed} fueron rechazadas.",
    },
    "batch_summary": {"en": "Summary", "es": "Resumen"},
    "batch_rejected": {"en": "Rejected rows", "es": "Filas rechazadas"},
    "batch_row": {"en": "Row", "es": "Fila"},
    "batch_reason": {"en": "Reason", "es": "Motivo"},
    "batch_no_download_note": {
        "en": (
            "Results are shown on screen only and are not offered as a download, so that "
            "uploaded clinical values leave no file behind."
        ),
        "es": (
            "Los resultados se muestran solo en pantalla y no se ofrecen para descarga, "
            "de modo que los valores clínicos subidos no dejen ningún archivo."
        ),
    },

    # ── Method tab ──────────────────────────────────────────────────────
    "method_heading": {"en": "About this model", "es": "Acerca de este modelo"},
    "method_what": {"en": "What it estimates", "es": "Qué estima"},
    "method_what_body": {
        "en": (
            "The probability that a urine culture taken from the same request will be "
            "reported as positive, defined as growth at or above 10^4 CFU/mL. The "
            "estimate uses routine automated urinalysis together with age and sex. No "
            "clinical variable, symptom, diagnosis or laboratory result from outside the "
            "urinalysis enters the model."
        ),
        "es": (
            "La probabilidad de que el urocultivo de la misma petición se informe como "
            "positivo, definido como crecimiento igual o superior a 10^4 UFC/mL. La "
            "estimación utiliza el análisis de orina automatizado rutinario junto con la "
            "edad y el sexo. Ninguna variable clínica, síntoma, diagnóstico ni resultado "
            "de laboratorio ajeno al análisis de orina entra en el modelo."
        ),
    },
    "method_inputs": {"en": "Inputs", "es": "Variables de entrada"},
    "method_inputs_body": {
        "en": (
            "Twelve fields are collected and encoded into the sixteen features the model "
            "was trained on. Age enters only as a single indicator for the 28-37 band, so "
            "the estimate is otherwise unaffected by age. The scattergram gram field comes "
            "from the automated analyser and may not exist in laboratories using different "
            "instruments."
        ),
        "es": (
            "Se recogen doce campos que se codifican en las dieciséis variables con las "
            "que se entrenó el modelo. La edad interviene únicamente como un indicador del "
            "intervalo 28-37, por lo que la estimación no se ve afectada por la edad en "
            "ningún otro tramo. La información GRAM del escategrama procede del analizador "
            "automatizado y puede no existir en laboratorios con otros equipos."
        ),
    },
    "method_threshold": {"en": "The 0.50 threshold", "es": "El umbral de 0,50"},
    "method_threshold_body": {
        "en": (
            "The binary call is made at 0.50 and the threshold is not adjustable here. A "
            "laboratory adopting the model would be choosing its own operating point, and "
            "that choice belongs with a local validation rather than with a demonstration "
            "page."
        ),
        "es": (
            "La decisión binaria se toma en 0,50 y el umbral no es ajustable aquí. Un "
            "laboratorio que adoptase el modelo estaría eligiendo su propio punto de "
            "trabajo, y esa elección corresponde a una validación local y no a una página "
            "de demostración."
        ),
    },
    "method_limits": {"en": "Limitations", "es": "Limitaciones"},
    "method_limits_body": {
        "en": (
            "Development and validation took place in the emergency department of one "
            "hospital, with one analyser platform and one culture-reporting convention. "
            "Performance elsewhere is unknown until measured. The model estimates culture "
            "positivity, which is not the same thing as urinary tract infection: a positive "
            "culture may reflect colonisation or contamination, and a patient with symptoms "
            "may have a negative culture."
        ),
        "es": (
            "El desarrollo y la validación se realizaron en el servicio de urgencias de un "
            "único hospital, con una única plataforma analítica y una única convención de "
            "informe de cultivos. El rendimiento en otros entornos es desconocido hasta que "
            "se mida. El modelo estima la positividad del cultivo, que no equivale a "
            "infección del tracto urinario: un cultivo positivo puede reflejar colonización "
            "o contaminación, y un paciente con síntomas puede tener un cultivo negativo."
        ),
    },
    "method_source": {"en": "Code and model", "es": "Código y modelo"},
    "method_source_body": {
        "en": (
            "The model file used by this page is byte-identical to the released one and is "
            "checked on every start. Training code, the deployment path and the model card "
            "are public."
        ),
        "es": (
            "El archivo del modelo que utiliza esta página es idéntico al publicado y se "
            "verifica en cada arranque. El código de entrenamiento, la ruta de despliegue "
            "y la ficha del modelo son públicos."
        ),
    },
    "method_demo_cohort": {"en": "The example cases", "es": "Los casos de ejemplo"},
}


def t(key: str, lang: str = DEFAULT_LANGUAGE, **kwargs) -> str:
    """Look up interface text, falling back to English and then to the key."""
    entry = TEXT.get(key)
    if entry is None:
        return key
    value = entry.get(lang) or entry.get(DEFAULT_LANGUAGE) or key
    return value.format(**kwargs) if kwargs else value
