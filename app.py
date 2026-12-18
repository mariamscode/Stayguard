# app.py – Streamlit entry (skeleton until step 6)
import streamlit as st

from stayguard.schemas import DISCLAIMER

st.set_page_config(page_title="StayGuard", layout="wide")
st.title("StayGuard")
st.caption(DISCLAIMER)

st.info("Contract frozen. Agent, tools and live UI come in the next steps.")
