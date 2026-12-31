import streamlit as st

from services.auth_service import (
    authenticate_user
)

from utils.session import (
    login_session
)

from services.audit_service import (
    log_activity
)

from utils.ui_theme import (
    flash,
    login_header,
)


def show_login():
    """
    Display system login interface.
    """

    login_header(
        "AI-Assisted Early Warning System",
        "Security Threat Risk Assessment in Nigeria",
    )

    _, col2, _ = st.columns([1, 1.4, 1])

    with col2:

        with st.form("login_form"):

            st.subheader("System Login")

            email = st.text_input(
                "Email Address",
                placeholder="name@example.com",
            )

            password = st.text_input(
                "Password",
                type="password",
            )

            submit = st.form_submit_button(
                "Login",
                type="primary",
                use_container_width=True,
            )

        if submit:

            if not email or not password:

                st.warning("Enter email and password.")

                return

            user = authenticate_user(
                email.strip(),
                password
            )

            if user is None:

                st.error(
                    "Invalid login details "
                    "or inactive account."
                )

                return

            login_session(user)

            log_activity(
                user["user_id"],
                "User logged into the system."
            )

            flash("Login successful.")

            st.rerun()
