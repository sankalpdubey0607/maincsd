from __future__ import annotations

from typing import Dict, List

import streamlit as st

from backend.persona_generator import generate_personas, persona_statistics
from backend.simulator import simulate_collective_response
from frontend.styles import ACCENT_COLOR, inject_base_styles


st.set_page_config(
    page_title="AI Consumer Simulator • Bharat Personas",
    page_icon="🧠",
    layout="centered",
)


@st.cache_resource(show_spinner=False)
def load_personas() -> List[Dict[str, object]]:
    return generate_personas()


def authenticate(email: str, password: str) -> bool:
    allowed_users = {
        "strategy@bharat.ai": "insights123",
        "research@bharat.ai": "desiSignals!",
    }
    return allowed_users.get(email.strip().lower()) == password.strip()


def render_login() -> bool:
    inject_base_styles()
    st.write("")
    st.markdown(
        "<div class='login-card'>"
        "<h2 style='margin-bottom:0.5rem;'>AI Consumer Simulator</h2>"
        "<p style='color:rgba(0,0,0,0.55); margin-bottom:1.5rem;'>"
        "Log in to explore 1,000 synthetic Indian consumer voices instantly."
        "</p>",
        unsafe_allow_html=True,
    )
    with st.form("login_form"):
        email = st.text_input("Work Email", placeholder="you@company.in")
        password = st.text_input("Passphrase", type="password", placeholder="••••••••")
        submit = st.form_submit_button("Enter Insights Lab", use_container_width=True)

    if submit:
        if authenticate(email, password):
            st.session_state["authenticated"] = True
            st.session_state["user_email"] = email
            st.toast("Welcome back! Loading personas…", icon="✅")
            return True
        st.toast("Login failed. Try again yaar.", icon="🚫")
    st.markdown("</div>", unsafe_allow_html=True)
    return False


def render_dashboard(personas: List[Dict[str, object]]) -> None:
    inject_base_styles()
    st.title("Bharat Synthetic Consumer Lab")
    st.markdown(
        "<div class='accent-pill'>🧠 1,000 personas from World Bank + WVS + Kaggle signals</div>",
        unsafe_allow_html=True,
    )
    st.write("")

    stats = persona_statistics(personas)
    col1, col2, col3 = st.columns(3)
    col1.metric("Persona Count", f"{stats['count']}")
    col2.metric("Median Age", f"{int(stats['age_median'])} yrs")
    col3.metric("High Income Segment", f"{stats['income_high_pct']}%")

    st.write("")
    st.markdown("#### Prompt Consumer Lab")
    st.caption("Type a product pitch, campaign idea, or policy change to test it instantly.")

    with st.form("prompt_form"):
        prompt = st.text_area(
            "What do you want to test?",
            height=140,
            placeholder="Example: Introducing a ₹299 subscription for next-day grocery delivery with 10% cashback on Indian-made products…",
        )
        run_simulation = st.form_submit_button("Run Simulation", use_container_width=True)

    if run_simulation:
        if not prompt.strip():
            st.warning("Please add a prompt first.")
            return
        with st.spinner("Synthesizing Bharat consumer reactions…"):
            results = simulate_collective_response(prompt, personas)

        dist = results["distribution"]
        st.markdown(
            "<div class='soft-card'>"
            "<h3 style='margin-top:0;'>Collective Sentiment</h3>"
            "<p style='color:rgba(0,0,0,0.55); margin-bottom:1.2rem;'>Percent of personas likely to resonate with your concept.</p>"
            "</div>",
            unsafe_allow_html=True,
        )

        distribution_cols = st.columns(len(dist))
        for (bucket, pct), col in zip(dist.items(), distribution_cols):
            color = {
                "positive": ACCENT_COLOR,
                "neutral": "#DCFDF7",
                "negative": "#FECACA",
            }[bucket]
            col.markdown(
                f"<div class='metric-chip' style='border-color:{color}; color:{color};'>{bucket.title()}: {pct}%</div>",
                unsafe_allow_html=True,
            )

        st.write("")
        st.markdown(
            "<div class='insight-card'>"
            "<h3 style='margin-top:0; color:#013b34;'>Insight Pulse</h3>"
            f"<p style='font-size:1.05rem; line-height:1.6;'>{results['insight']}</p>"
            "</div>",
            unsafe_allow_html=True,
        )

        st.write("")
        st.markdown("#### Top Persona Quotes")
        for quote in results["quotes"]:
            st.markdown(
                f"<div class='soft-card' style='margin-bottom:1rem;'>"
                f"<p style='margin:0; font-size:1rem; color:#053832;'>{quote}</p>"
                "</div>",
                unsafe_allow_html=True,
            )

        st.caption(
            "Sentiment intensity score: "
            f"**{results['intensity']}** — higher means stronger opinion polarity in the cohort."
        )


def main() -> None:
    personas = load_personas()

    if "authenticated" not in st.session_state:
        st.session_state["authenticated"] = False

    if st.session_state["authenticated"]:
        render_dashboard(personas)
    else:
        logged_in = render_login()
        if logged_in:
            st.experimental_rerun()


if __name__ == "__main__":
    main()


