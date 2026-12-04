from typing import List, Tuple
import streamlit as st
import plotly.graph_objects as go
from config.settings import PALETTE, CHART_SEQUENCE, CSS_PATH, LOGO_PATH


def inject_olist_css() -> None:
    if CSS_PATH.exists():
        st.markdown(f"<style>{CSS_PATH.read_text(encoding='utf-8')}</style>", unsafe_allow_html=True)


def render_sidebar_brand() -> None:
    if LOGO_PATH.exists():
        st.sidebar.image(str(LOGO_PATH), width=115)
    else:
        st.sidebar.markdown(
            """
            <div style="display:flex; align-items:center; gap:10px; padding:0.25rem 0 0.5rem 0;">
                <div style="width:36px; height:36px; border-radius:50%; background:#0C29D0;
                            display:flex; align-items:center; justify-content:center;
                            color:#FFFFFF; font-weight:800; font-size:1.15rem;">o</div>
                <div>
                    <div style="font-size:1.3rem; font-weight:800; color:#0C29D0; line-height:1;">olist</div>
                    <div style="font-size:0.72rem; color:#696D8C; margin-top:2px;">Marketplace Intelligence</div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )


def render_page_header(title: str, subtitle: str, badge_text: str = "", kicker: str = "OLIST ANALYTICS") -> None:
    badge_html = (
        f'<div style="background:#E6EEFF; color:#0C29D0; border:1px solid #ABC6FF; '
        f'padding:0.35rem 0.85rem; border-radius:999px; font-size:0.75rem; font-weight:700;">'
        f'● {badge_text}</div>'
        if badge_text
        else ""
    )
    st.markdown(
        f"""
        <div class="olist-hero-banner">
            <div>
                <div class="olist-hero-kicker">{kicker}</div>
                <h1 class="olist-hero-title">{title}</h1>
                <p class="olist-hero-subtitle">{subtitle}</p>
            </div>
            {badge_html}
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_story_callout(insight_html: str) -> None:
    """Editorial insight banner that narrates the business takeaway of the page."""
    st.markdown(
        f"""
        <div class="olist-story-callout">
            <span class="olist-story-dot"></span>
            <div class="olist-story-text">{insight_html}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_metric_strip(metrics: List[Tuple[str, str, str]]) -> None:
    """Render 4 editorial metrics inside a unified horizontal strip without Markdown indentation."""
    cells = []
    for label, value, caption in metrics:
        cells.append(
            f'<div class="olist-metric-cell">'
            f'<div class="olist-metric-label">{label}</div>'
            f'<div class="olist-metric-num">{value}</div>'
            f'<div class="olist-metric-sub">{caption}</div>'
            f'</div>'
        )
    html_str = f'<div class="olist-metric-strip">{"".join(cells)}</div>'
    st.markdown(html_str, unsafe_allow_html=True)


def render_chart_header(title: str, description: str) -> None:
    st.markdown(
        f"""
        <div>
            <div class="olist-chart-title">{title}</div>
            <div class="olist-chart-desc">{description}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def apply_olist_plotly_theme(fig: go.Figure, height: int = 340, show_legend: bool = False) -> go.Figure:
    fig.update_layout(
        height=height,
        margin=dict(l=12, r=12, t=12, b=12),
        paper_bgcolor=PALETTE["white"],
        plot_bgcolor=PALETTE["white"],
        font=dict(
            family="Soleil, Proxima Nova, Plus Jakarta Sans, Arial, sans-serif",
            size=12,
            color=PALETTE["body_text"],
        ),
        colorway=CHART_SEQUENCE,
        showlegend=show_legend,
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="right",
            x=1,
            font=dict(size=11, color=PALETTE["body_text"]),
        ),
        hoverlabel=dict(
            bgcolor=PALETTE["deep_navy"],
            font_color=PALETTE["white"],
            font_size=12,
        ),
    )
    fig.update_xaxes(
        showgrid=False,
        linecolor=PALETTE["border_gray"],
        tickfont=dict(color=PALETTE["muted_text"], size=11),
        title_font=dict(color=PALETTE["body_text"], size=12),
    )
    fig.update_yaxes(
        gridcolor=PALETTE["neutral_gray"],
        gridwidth=1,
        zeroline=False,
        linecolor=PALETTE["border_gray"],
        tickfont=dict(color=PALETTE["muted_text"], size=11),
        title_font=dict(color=PALETTE["body_text"], size=12),
    )
    return fig