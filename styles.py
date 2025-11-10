"""Streamlit style utilities for the AI Consumer Simulator app."""

from __future__ import annotations

import streamlit as st

ACCENT_COLOR = "#2DD4BF"
CARD_BG = "#FFFFFF"
CARD_SHADOW = "0 12px 30px rgba(0, 0, 0, 0.08)"
SOFT_RADIUS = "18px"


def inject_base_styles() -> None:
    """Inject base styles into the Streamlit app to achieve a soft 3D aesthetic."""
    st.markdown(
        f"""
        <style>
        :root {{
            --accent-color: {ACCENT_COLOR};
            --card-radius: {SOFT_RADIUS};
            --card-shadow: {CARD_SHADOW};
            --card-bg: {CARD_BG};
        }}

        .main .block-container {{
            padding-top: 2rem;
            padding-bottom: 2rem;
            max-width: 960px;
        }}

        h1, h2, h3 {{
            font-family: 'Inter', sans-serif;
        }}

        .soft-card {{
            background: var(--card-bg);
            border-radius: var(--card-radius);
            box-shadow: var(--card-shadow);
            padding: 1.5rem;
            border: 1px solid rgba(45, 212, 191, 0.12);
        }}

        .login-card {{
            background: linear-gradient(145deg, #ffffff, #f8fffd);
            border-radius: var(--card-radius);
            box-shadow: 0 18px 40px rgba(45, 212, 191, 0.18);
            padding: 2rem;
            border: 1px solid rgba(45, 212, 191, 0.15);
        }}

        .accent-pill {{
            background: rgba(45, 212, 191, 0.12);
            border-radius: 999px;
            padding: 0.35rem 0.85rem;
            display: inline-flex;
            align-items: center;
            gap: 0.35rem;
            color: rgba(8, 44, 38, 0.86);
            font-size: 0.82rem;
        }}

        .insight-card {{
            background: linear-gradient(160deg, rgba(45, 212, 191, 0.16), rgba(255, 255, 255, 0.92));
            border-radius: var(--card-radius);
            padding: 1.75rem;
            box-shadow: 0 20px 45px rgba(45, 212, 191, 0.25);
            border: 1px solid rgba(45, 212, 191, 0.18);
        }}

        .metric-chip {{
            background: #ffffff;
            border-radius: 14px;
            padding: 0.5rem 1rem;
            box-shadow: 0 10px 24px rgba(0, 0, 0, 0.06);
            border: 1px solid rgba(45, 212, 191, 0.25);
            margin-right: 0.5rem;
            display: inline-block;
            font-weight: 600;
            color: #024c43;
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )


