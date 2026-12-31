import streamlit as st

from services.admin_service import (
    can_change_user_status,
    create_system_user,
    get_all_users,
    get_audit_logs,
    update_user_status,
)

from services.audit_service import (
    log_activity
)

from utils.ui_theme import (
    figures,
    flash,
    page_header,
    section,
    table,
)


def _show_user_directory():
    """User totals and the list of accounts."""

    section("User Management")

    users_df = get_all_users()

    if users_df.empty:
        return

    figures(
        [
            ("Total Users", len(users_df)),
            (
                "Active Users",
                int(users_df["status"].eq("Active").sum()),
            ),
            (
                "Inactive Users",
                int(users_df["status"].eq("Inactive").sum()),
            ),
        ]
    )

    table(
        users_df[
            [
                "user_id",
                "full_name",
                "email",
                "role",
                "status",
                "created_at",
            ]
        ].rename(
            columns={
                "user_id": "User ID",
                "full_name": "Full Name",
                "email": "Email",
                "role": "Role",
                "status": "Status",
                "created_at": "Created",
            }
        )
    )


def _show_create_user():
    """Form for adding an account."""

    section(
        "Create User",
        "The temporary password needs at least 8 characters.",
    )

    with st.form("create_user_form"):

        name_col, email_col = st.columns(2)

        full_name = name_col.text_input("Full Name")

        email = email_col.text_input("Email Address")

        password_col, confirm_col = st.columns(2)

        password = password_col.text_input(
            "Temporary Password",
            type="password"
        )

        confirm_password = confirm_col.text_input(
            "Confirm Password",
            type="password"
        )

        role = st.selectbox(
            "Role",
            ["Analyst", "Administrator"]
        )

        create_button = st.form_submit_button(
            "Create User",
            type="primary",
            use_container_width=True
        )

    if not create_button:
        return

    if (
        not full_name
        or not email
        or not password
    ):

        st.warning("Complete all required fields.")

    elif password != confirm_password:

        st.error("Passwords do not match.")

    elif len(password) < 8:

        st.error(
            "Password must contain "
            "at least 8 characters."
        )

    else:

        result = create_system_user(
            full_name=full_name,
            email=email,
            password=password,
            role_name=role
        )

        if result["success"]:

            log_activity(
                st.session_state["user_id"],
                f"Created {role} account "
                f"for {email.strip().lower()}."
            )

            flash(result["message"])

            st.rerun()

        else:

            st.error(result["message"])


def _show_user_status():
    """Activate or deactivate an account."""

    section("Activate / Deactivate User")

    users_df = get_all_users()

    if users_df.empty:

        st.info("No users are available.")

        return

    user_options = {
        f"{row['full_name']} ({row['email']})": row["user_id"]
        for _, row in users_df.iterrows()
    }

    with st.container(border=True):

        selected_label = st.selectbox(
            "Select User",
            list(user_options.keys())
        )

        selected_user_id = user_options[selected_label]

        selected_record = users_df[
            users_df["user_id"] == selected_user_id
        ].iloc[0]

        current_status = selected_record["status"]

        st.write(
            f"Current status: **{current_status}**"
        )

        new_active_status = current_status != "Active"

        button_label = (
            "Activate User"
            if new_active_status
            else "Deactivate User"
        )

        if st.button(button_label):

            if not can_change_user_status(
                selected_user_id,
                st.session_state["user_id"]
            ):

                st.error(
                    "You cannot deactivate "
                    "your own active session."
                )

            else:

                success = update_user_status(
                    selected_user_id,
                    new_active_status
                )

                if success:

                    action = (
                        "activated"
                        if new_active_status
                        else "deactivated"
                    )

                    log_activity(
                        st.session_state["user_id"],
                        f"{action.title()} user "
                        f"{selected_record['email']}."
                    )

                    flash(f"User {action} successfully.")

                    st.rerun()


def _show_audit_logs():
    """Searchable audit history."""

    section("Audit Logs")

    logs_df = get_audit_logs()

    if logs_df.empty:

        st.info(
            "No audit records "
            "are available."
        )

        return

    log_col1, log_col2 = st.columns(2)

    with log_col1:

        user_filter = st.selectbox(
            "Filter by User",
            ["All Users"]
            + sorted(
                logs_df["user"].dropna().unique().tolist()
            )
        )

    with log_col2:

        activity_filter = st.text_input(
            "Search Activity",
            placeholder="For example: logged into",
        )

    filtered_logs = logs_df.copy()

    if user_filter != "All Users":

        filtered_logs = filtered_logs[
            filtered_logs["user"] == user_filter
        ]

    if activity_filter.strip():

        filtered_logs = filtered_logs[
            filtered_logs["activity"].str.contains(
                activity_filter.strip(),
                case=False,
                na=False
            )
        ]

    st.caption(
        f"Showing "
        f"{len(filtered_logs):,} "
        f"of {len(logs_df):,} "
        "audit records."
    )

    table(
        filtered_logs[
            [
                "log_id",
                "user",
                "email",
                "activity",
                "created_at",
            ]
        ].rename(
            columns={
                "log_id": "Log ID",
                "user": "User",
                "email": "Email",
                "activity": "Activity",
                "created_at": "Date/Time",
            }
        )
    )


def show_administration():
    """
    Administrator-only interface for
    user management and audit logs.
    """

    # -----------------------------------------
    # ACCESS CONTROL
    # -----------------------------------------

    if (
        st.session_state.get("role")
        != "Administrator"
    ):

        st.error(
            "Administrator access is required."
        )

        return

    page_header(
        "System Administration",
        "Manage system users and review "
        "application audit activity.",
    )

    users_tab, logs_tab = st.tabs(
        ["Users", "Audit Logs"]
    )

    with users_tab:

        _show_user_directory()

        _show_create_user()

        _show_user_status()

    with logs_tab:

        _show_audit_logs()
