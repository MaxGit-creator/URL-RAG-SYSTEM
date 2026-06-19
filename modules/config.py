# modules/config.py

"""
Centralized config loader.
Works both locally (.env file) and on Streamlit Community Cloud (st.secrets).
"""

import os
from dotenv import load_dotenv

load_dotenv()

try:
    import streamlit as st
    _HAS_STREAMLIT_SECRETS = hasattr(st, "secrets")
except ImportError:
    _HAS_STREAMLIT_SECRETS = False


def get_secret(key: str) -> str:
    """
    Looks up a config value first from Streamlit secrets (cloud),
    then falls back to environment variables (local .env).
    """
    # Try Streamlit Cloud secrets first
    if _HAS_STREAMLIT_SECRETS:
        try:
            if key in st.secrets:
                return st.secrets[key]
        except Exception:
            pass

    # Fall back to local .env / OS environment
    return os.getenv(key)