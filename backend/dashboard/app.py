"""Streamlit dashboard for AskDocs observability."""

from __future__ import annotations

import asyncio
from typing import List

import streamlit as st

from askdocs.utils.database import get_session_factory


st.set_page_config(page_title="AskDocs Dashboard", layout="wide")
st.title("AskDocs Observability")


async def fetch_metrics() -> List[dict]:
    session_factory = get_session_factory()
    async with session_factory() as session:  # type: ignore[call-arg]
        # Placeholder query; replace with actual ORM once tables are defined
        return []


metrics = asyncio.run(fetch_metrics())

st.subheader("Recent Sessions")
if not metrics:
    st.info("No evaluation metrics recorded yet.")
else:
    st.dataframe(metrics)


