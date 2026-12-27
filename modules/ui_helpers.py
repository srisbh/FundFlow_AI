from pathlib import Path
import streamlit as st
from database.db_manager import get_user, update_user_profile, delete_user, authenticate_user

CSS_PATH = Path(__file__).resolve().parent.parent / "assets" / "style.css"


def apply_custom_ui() -> None:
    """Injects theme variables and centralized assets/style.css."""
    if "theme_mode" not in st.session_state:
        st.session_state["theme_mode"] = "Light"

    is_dark = st.session_state["theme_mode"] == "Dark"

    vars_css = f"""
    <style>
    :root {{
        --bg-main: {'#070B1C' if is_dark else '#EDF2FF'};
        --bg-secondary: {'#0D1430' if is_dark else '#F6F8FF'};
        --bg-card: {'#111A3A' if is_dark else '#FFFFFF'};
        --bg-elevated: {'#17234A' if is_dark else '#F6F8FF'};
        --primary: {'#4C7BFF' if is_dark else '#3D63F5'};
        --highlight: {'#6FA8FF' if is_dark else '#3D63F5'};
        --highlight-soft: {'rgba(76,123,255,0.2)' if is_dark else '#E6ECFF'};
        --text-main: {'#F1F4FF' if is_dark else '#141C3D'};
        --text-muted: {'#97A3CC' if is_dark else '#67719B'};
        --border: {'#24335F' if is_dark else '#DFE6FB'};
        --glow: {'rgba(61,99,245,0.45)' if is_dark else 'rgba(110,150,255,0.45)'};
        --shadow-card: {'0 6px 20px rgba(0, 0, 0, 0.25)' if is_dark else '0 4px 16px rgba(23, 36, 59, 0.05)'};
        --em-bg: {'#2A1419' if is_dark else '#FEF2F2'};
        --em-title: {'#FCA5A5' if is_dark else '#991B1B'};
        --em-text: {'#FECACA' if is_dark else '#7F1D1D'};
    }}
    </style>
    """
    st.markdown(vars_css, unsafe_allow_html=True)

    if CSS_PATH.exists():
        st.markdown(f"<style>{CSS_PATH.read_text(encoding='utf-8')}</style>", unsafe_allow_html=True)


def render_theme_toggle(key_suffix: str = "main") -> None:
    """Compact Sun / Moon toggle button."""
    curr = st.session_state.get("theme_mode", "Light")
    icon = "☀️" if curr == "Dark" else "🌙"
    tip = "Switch to Light Mode" if curr == "Dark" else "Switch to Dark Mode"
    if st.button(icon, key=f"theme_btn_{key_suffix}", help=tip):
        st.session_state["theme_mode"] = "Light" if curr == "Dark" else "Dark"
        st.rerun()


@st.dialog("Edit profile and settings")
def edit_profile_dialog(user: dict) -> None:
    name = st.text_input("Full name", value=user.get("name") or "", key="dlg_name")
    phone = st.text_input("Phone", value=user.get("phone") or "", key="dlg_phone")
    college = st.text_input("College", value=user.get("college") or "", key="dlg_college")
    budget = st.number_input("Monthly budget (₹)", min_value=0.0, step=100.0, value=float(user.get("monthly_budget") or 0), key="dlg_budget")
    minimum = st.number_input("Bank minimum balance (₹)", min_value=0.0, step=100.0, value=float(user.get("min_balance_required") or 0), key="dlg_min")
    if st.button("Save changes", type="primary", width="stretch", key="dlg_save"):
        if not name.strip():
            st.error("Enter your name.")
        else:
            update_user_profile(user["user_id"], name, phone, college, budget, minimum)
            st.rerun()


@st.dialog("Delete account")
def delete_account_dialog(user: dict) -> None:
    st.error("Warning: this permanently deletes your account, transactions, bills and goals. It cannot be undone.")
    password = st.text_input("Enter your password to confirm", type="password", key="del_pwd")
    agree = st.checkbox("I understand my data will be erased", key="del_ok")
    if st.button("Delete my account", type="primary", disabled=not agree, width="stretch", key="del_go"):
        match = authenticate_user(user["email"], password)
        if match and match["user_id"] == user["user_id"]:
            delete_user(user["user_id"])
            st.session_state.clear()
            st.rerun()
        else:
            st.error("Wrong password. Your account was not deleted.")


def render_top_header_and_sidebar() -> dict:
    user_id = st.session_state.get("user_id")
    user = get_user(user_id)
    initials = "".join([part[0].upper() for part in user.get("name", "U").split()[:2]]) or "U"

    top_left, _, top_theme, top_profile = st.columns([4.2, 3.6, 0.9, 2.3])
    with top_left:
        st.markdown(
            '<div class="electra-brand"><span class="electra-logo-mark">₹</span> FundFlow AI</div>',
            unsafe_allow_html=True,
        )
    with top_theme:
        render_theme_toggle("topbar")
    with top_profile:
        name_parts = (user.get("name") or "Student").split()
        short_name = name_parts[0] if name_parts else "Student"
        with st.popover(f"{short_name} ({initials})", width="stretch"):
            st.markdown(f"### {user.get('name', 'Student')}")
            st.write(f"Email: {user.get('email', '')}")
            if user.get("phone"):
                st.write(f"Phone: {user.get('phone')}")
            if user.get("college"):
                st.write(f"College: {user.get('college')}")
            st.divider()
            st.write(f"**Monthly Budget:** ₹{float(user.get('monthly_budget', 0)):,.2f}")
            st.write(f"**Bank Min Balance:** ₹{float(user.get('min_balance_required', 0)):,.2f}")
            if st.button("Edit Profile & Settings", width="stretch"):
                st.session_state["dialog"] = "edit"
                st.rerun()
            if st.button("Delete Account", width="stretch"):
                st.session_state["dialog"] = "delete"
                st.rerun()
            if st.button("Sign Out", width="stretch"):
                st.session_state.clear()
                st.rerun()

    dialog = st.session_state.pop("dialog", None)
    if dialog == "edit":
        edit_profile_dialog(user)
    elif dialog == "delete":
        delete_account_dialog(user)

    st.markdown("<div style='height: 0.35rem;'></div>", unsafe_allow_html=True)

    with st.sidebar:
        st.markdown(
            '<div class="electra-brand" style="font-size:1.15rem; margin-bottom:0.5rem;">'
            '<span class="electra-logo-mark" style="width:30px;height:30px;font-size:0.95rem;">₹</span>'
            'FundFlow AI</div>',
            unsafe_allow_html=True,
        )
        st.caption(f"Signed in as {user.get('name', '')}")
        with st.expander("Quick Budget & Limits", expanded=False):
            monthly_budget = st.number_input(
                "Monthly Budget (₹)", min_value=0.0, step=1.0, format="%.2f",
                value=float(user.get("monthly_budget", 0.0)), key=f"sb_budget_{user.get('monthly_budget', 0)}",
            )
            min_bal = st.number_input(
                "Bank Minimum Balance (₹)", min_value=0.0, step=1.0, format="%.2f",
                value=float(user.get("min_balance_required", 0.0)), key=f"sb_min_bal_{user.get('min_balance_required', 0)}",
            )
            if st.button("Update Limits", width="stretch", key="sb_save_limits"):
                update_user_profile(
                    user_id, user.get("name", ""), user.get("phone", ""),
                    user.get("college", ""), monthly_budget, min_bal,
                )
                st.toast("Limits updated.")
                st.rerun()

        st.divider()
        if st.button("Sign Out", width="stretch", key="sidebar_logout"):
            st.session_state.clear()
            st.rerun()

    return get_user(user_id)


def kpi_card(title: str, value: str, subtitle: str, accent: str = "blue") -> str:
    return f"""
    <div class="electra-kpi accent-{accent}">
        <div class="electra-kpi-label">{title}</div>
        <div class="electra-kpi-value">{value}</div>
        <div class="electra-kpi-sub">{subtitle}</div>
    </div>
    """


def hero_balance_card(label: str, balance_text: str, subtitle: str, pill_text: str) -> str:
    return f"""
    <div class="electra-hero-card">
        <div class="eh-eyebrow">{label}</div>
        <div class="eh-balance">{balance_text}</div>
        <div class="eh-sub">{subtitle}</div>
        <div class="electra-hero-pill">{pill_text}</div>
    </div>
    """


def item_card(html_body: str, border_color: str = "#246BFD") -> str:
    return f'<div class="electra-item-card" style="border-left-color: {border_color};">{html_body}</div>'


def empty_state(title: str, subtitle: str) -> str:
    return f"""
    <div class="electra-empty">
        <strong style="font-size:1rem;">{title}</strong><br>
        <span style="font-size:0.88rem;">{subtitle}</span>
    </div>
    """
