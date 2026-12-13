import streamlit as st

from ui.agent_center_page import run_agent_center_page


def _run_cecilia_page() -> None:
    original_set_page_config = st.set_page_config
    original_title = st.title
    original_caption = st.caption
    call_state = {"set_page_config": 0, "title": 0, "caption": 0}

    def _safe_set_page_config(*args, **kwargs):
        call_state["set_page_config"] += 1
        if call_state["set_page_config"] == 1:
            return None
        return original_set_page_config(*args, **kwargs)

    def _safe_title(*args, **kwargs):
        call_state["title"] += 1
        if call_state["title"] == 1:
            return None
        return original_title(*args, **kwargs)

    def _safe_caption(*args, **kwargs):
        call_state["caption"] += 1
        if call_state["caption"] == 1:
            return None
        return original_caption(*args, **kwargs)

    st.set_page_config = _safe_set_page_config
    st.title = _safe_title
    st.caption = _safe_caption
    try:
        run_agent_center_page()
    finally:
        st.set_page_config = original_set_page_config
        st.title = original_title
        st.caption = original_caption


_run_cecilia_page()
