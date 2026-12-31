import streamlit as st

from utils.ui_theme import page_header


def show_placeholder(
    title,
    message
):

    page_header(title)

    st.info(message)
