from pathlib import Path
import streamlit as st
from database.db_manager import init_db, register_user, authenticate_user
from modules.ui_helpers import apply_custom_ui, render_theme_toggle

st.set_page_config(
    page_title="FundFlow AI | Student Financial Platform",
    page_icon="₹",
    layout="wide",
    initial_sidebar_state="collapsed" if not st.session_state.get("user_id") else "expanded",
)

init_db()
apply_custom_ui()

COUNTRY_CODES = [
    "+91 (India)", "+1 (USA / Canada)", "+44 (UK)",
    "+61 (Australia)", "+971 (UAE)", "+65 (Singapore)", "+49 (Germany)",
]

JUDGE_ACCOUNTS = {
    "Rohan Verma — Demo Account": "rohan@example.test",
    "Ananya Kulkarni — Blank Demo Account": "ananya@example.test",
}

if "user_id" not in st.session_state or st.session_state["user_id"] is None:
    # Completely hide sidebar and collapse toggle before login
    st.markdown(
        """
        <style>
        section[data-testid="stSidebar"],
        div[data-testid="stSidebarCollapsedControl"],
        button[data-testid="stExpandSidebarButton"] {
            display: none !important;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )

    _, theme_col = st.columns([9, 1])
    with theme_col:
        render_theme_toggle("auth")

    st.markdown(
        '<div class="ff-top"><span class="ff-coin">₹</span><h1>FundFlow AI</h1>'
        '<p>Student Financial Risk &amp; Decision Support System</p></div>',
        unsafe_allow_html=True,
    )
    _, center_col, _ = st.columns([1, 1.35, 1])
    with center_col:
        with st.container(border=True, key="ff_card"):
            tab_login, tab_signup = st.tabs(["Sign In", "Create Account"])

            with tab_login:
                login_id = st.text_input(
                    "Email Address or Phone Number",
                    placeholder="e.g., rohan@example.test or +91 9876543210",
                    key="login_identifier",
                )
                login_pwd = st.text_input(
                    "Password",
                    type="password",
                    placeholder="Enter your password",
                    key="login_password",
                )

                if st.button("Sign In", type="primary", width="stretch"):
                    if not login_id.strip() or not login_pwd:
                        st.error("Please enter your email/phone and password.")
                    else:
                        user = authenticate_user(login_id, login_pwd)
                        if user:
                            st.session_state["user_id"] = user["user_id"]
                            st.toast(f"Welcome back, {user['name']}.")
                            st.rerun()
                        else:
                            st.error("Invalid email/phone or password.")

                st.divider()
                st.markdown("**Quick Judge Demo Switcher** (Password: `demo123`)")
                chosen_demo = st.selectbox("Select Student Account", list(JUDGE_ACCOUNTS.keys()), key="demo_picker")
                if st.button("Launch Selected Account", width="stretch"):
                    demo_user = authenticate_user(JUDGE_ACCOUNTS[chosen_demo], "demo123")
                    if demo_user:
                        st.session_state["user_id"] = demo_user["user_id"]
                        st.toast(f"Signed in as {demo_user['name']}.")
                        st.rerun()

            with tab_signup:
                s_name = st.text_input("Full Name *", placeholder="e.g., Priya Menon", key="reg_name")
                s_email = st.text_input("Personal Email Address *", placeholder="e.g., name@example.test", key="reg_email")
                cc_col, ph_col = st.columns([1.2, 2])
                selected_cc = cc_col.selectbox("Country Code", COUNTRY_CODES, index=0, key="reg_cc")
                s_phone_num = ph_col.text_input("Phone Number (Optional)", placeholder="e.g., 9876543210", key="reg_phone")
                s_college = st.text_input("College / University (Optional)", placeholder="e.g., NIE Mysuru", key="reg_college")
                s_pass = st.text_input("Create Password *", type="password", placeholder="At least 4 characters", key="reg_pass")
                s_pass2 = st.text_input("Confirm Password *", type="password", placeholder="Re-enter password", key="reg_pass2")

                if st.button("Create Account", type="primary", width="stretch"):
                    if not s_name.strip() or not s_email.strip() or not s_pass:
                        st.error("Please fill in Full Name, Email Address, and Password.")
                    elif "@" not in s_email or "." not in s_email.split("@")[-1]:
                        st.error("Please enter a valid email address.")
                    elif len(s_pass) < 4:
                        st.error("Password must be at least 4 characters.")
                    elif s_pass != s_pass2:
                        st.error("Passwords do not match.")
                    else:
                        dial_prefix = selected_cc.split(" ")[0]
                        full_phone = f"{dial_prefix} {s_phone_num.strip()}" if s_phone_num.strip() else ""
                        ok, msg, new_uid = register_user(s_name, s_email, full_phone, s_pass, s_college)
                        if ok:
                            st.session_state["user_id"] = new_uid
                            st.toast("Account created.")
                            st.rerun()
                        else:
                            st.error(msg)
    st.stop()

BASE_DIR = Path(__file__).resolve().parent
VIEWS_DIR = BASE_DIR / "views"
VIEWS_DIR.mkdir(exist_ok=True)


def resolve_view(keyword: str, fallback_filename: str) -> str:
    exact = VIEWS_DIR / fallback_filename
    if exact.exists():
        return str(exact)
    for file_path in VIEWS_DIR.glob("*.py"):
        if keyword in file_path.stem.lower():
            return str(file_path)
    raise FileNotFoundError(
        f"Required Streamlit page is missing: {exact}. Restore the existing view instead of creating a placeholder."
    )


pages = [
    st.Page(resolve_view("dashboard", "dashboard.py"), title="Dashboard", icon=":material/home:", default=True),
    st.Page(resolve_view("transaction", "transactions.py"), title="Income & Expenses", icon=":material/receipt_long:"),
    st.Page(resolve_view("risk", "risk_forecast.py"), title="AI Risk & Forecast", icon=":material/monitoring:"),
    st.Page(resolve_view("simulat", "decision_simulator.py"), title="Decision Simulator", icon=":material/calculate:"),
    st.Page(resolve_view("goal", "goals_obligations.py"), title="Goals & Obligations", icon=":material/flag:"),
    st.Page(resolve_view("sip_", "sip_education.py"), title="SIP Learning", icon=":material/savings:"),
    st.Page(resolve_view("profile", "profile_settings.py"), title="Profile & Settings", icon=":material/settings:"),
]

pg = st.navigation(pages)
pg.run()
