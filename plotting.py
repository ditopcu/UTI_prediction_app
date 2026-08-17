"""
The two visuals this page needs: a probability meter and a SHAP contribution
chart.

Colours follow the palette of the study's figures, so a reader moving between
the manuscript and this page sees the same semantics: ruby for the model's own
estimate, emerald for the positive-culture class, steel for everything neutral.
"""

from __future__ import annotations

import html

import pandas as pd
import plotly.graph_objects as go

RUBY = "#C0392B"
STEEL = "#5D6D7E"
PALE = "#BDC3C7"
EMERALD = "#27AE60"
INK = "#1A1A1A"

# The meter is drawn as plain HTML rather than as a chart, because a chart of a
# single number is harder to read at a glance and slower to render.
_METER = """
<div style="margin:0.2rem 0 0.6rem 0;">
  <div style="display:flex;align-items:baseline;gap:0.6rem;">
    <span style="font-size:2.6rem;font-weight:700;color:{colour};line-height:1;">{pct}</span>
    <span style="font-size:0.95rem;color:#555;">{caption}</span>
  </div>
  <div style="position:relative;height:14px;background:#ECEFF1;border-radius:7px;
              margin-top:0.5rem;overflow:hidden;">
    <div style="width:{width}%;height:100%;background:{colour};"></div>
    <div style="position:absolute;left:50%;top:-3px;width:2px;height:20px;
                background:{INK};opacity:0.75;"></div>
  </div>
  <div style="display:flex;justify-content:space-between;font-size:0.72rem;
              color:#888;margin-top:0.25rem;">
    <span>0</span><span>threshold 0.50</span><span>1</span>
  </div>
</div>
"""


def probability_meter(probability: float, caption: str) -> str:
    """A labelled bar with the fixed 0.50 threshold marked on it."""
    colour = RUBY if probability >= 0.50 else STEEL
    return _METER.format(
        pct=f"{probability:.1%}",
        caption=html.escape(caption),
        colour=colour,
        width=max(0.0, min(100.0, probability * 100.0)),
        INK=INK,
    )


def shap_bars(
    contributions: pd.DataFrame,
    up_label: str,
    down_label: str,
    top_n: int = 10,
) -> go.Figure:
    """Horizontal SHAP contributions, largest magnitude first.

    Contributions are log-odds and sign-coded: emerald pushes the estimate
    towards a positive culture, steel away from it. Features whose contribution
    is exactly zero are still shown if they make the cut, because their absence
    from the chart would otherwise read as "not used by the model".
    """
    frame = contributions.head(top_n).iloc[::-1]

    colours = [EMERALD if v > 0 else STEEL for v in frame["shap"]]
    hover = [
        f"{label}<br>encoded value {value:.4g}<br>contribution {shap:+.3f}"
        for label, value, shap in zip(frame["label"], frame["value"], frame["shap"])
    ]

    figure = go.Figure(
        go.Bar(
            x=frame["shap"],
            y=frame["label"],
            orientation="h",
            marker_color=colours,
            hovertext=hover,
            hoverinfo="text",
        )
    )
    figure.add_vline(x=0, line_width=1, line_color=INK, opacity=0.55)
    figure.update_layout(
        height=max(260, 30 * len(frame) + 90),
        margin=dict(l=10, r=10, t=34, b=34),
        paper_bgcolor="white",
        plot_bgcolor="white",
        showlegend=False,
        font=dict(color=INK, size=12),
        xaxis=dict(
            title=f"&#8592; {down_label}     {up_label} &#8594;",
            zeroline=False,
            gridcolor="#EEEEEE",
        ),
        yaxis=dict(automargin=True),
        bargap=0.28,
    )
    return figure


def band_strip(reference: float | None = None) -> go.Figure:
    """A thin strip showing where a probability falls across the six bands.

    Used on the example-case selector so that the spread of the shipped cases is
    visible without quoting any performance figure.
    """
    edges = [0.0, 0.10, 0.30, 0.50, 0.70, 0.90, 1.0]
    figure = go.Figure()
    for low, high in zip(edges[:-1], edges[1:]):
        figure.add_shape(
            type="rect", x0=low, x1=high, y0=0, y1=1,
            fillcolor=PALE if low < 0.50 else "#F3D6D2",
            line_width=0, layer="below",
        )
    if reference is not None:
        figure.add_shape(
            type="line", x0=reference, x1=reference, y0=-0.15, y1=1.15,
            line=dict(color=RUBY, width=3),
        )
    figure.update_layout(
        height=64,
        margin=dict(l=10, r=10, t=6, b=24),
        paper_bgcolor="white",
        plot_bgcolor="white",
        showlegend=False,
        xaxis=dict(range=[0, 1], tickvals=edges, tickformat=".2f",
                   showgrid=False, zeroline=False, color=INK),
        yaxis=dict(range=[0, 1], visible=False),
    )
    return figure
