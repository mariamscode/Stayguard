"""Streamlit entry. Run: streamlit run app.py

The normal check comes from the browser extension, which reads the open page.
Demo cases stay available for the presentation.
"""
from __future__ import annotations

import os

import streamlit as st

from stayguard.agent import run_agent
from stayguard.cases import list_cases, listing_from_page, load_case, load_inbox
from stayguard.config import current_mode, missing_keys, reload_env
from stayguard.schemas import DISCLAIMER, RISK_LEVEL_TEXT, ListingInput
from stayguard.state import InvestigationState

st.set_page_config(page_title="StayGuard", layout="wide")
st.title("StayGuard")
st.caption("Evidence-based check of an accommodation listing.")
st.caption(DISCLAIMER)

reload_env()
STATUS_LABEL = {
    "VERIFIED": "VERIFIED",
    "RISK_INDICATOR": "RISK INDICATOR",
    "MISSING": "MISSING",
    "INCONCLUSIVE": "INCONCLUSIVE",
}


with st.sidebar:
    st.header("Run")
    mode = st.radio("Mode", ["live", "replay"], index=0 if current_mode() == "live" else 1)
    os.environ["STAYGUARD_MODE"] = mode
    if mode == "replay":
        st.warning("TOOL OUTPUTS REPLAYED. Cached results are labeled.")
    missing = missing_keys()
    if missing:
        st.error("Missing keys: " + ", ".join(missing))
    cases = ["(open page)"] + list_cases()
    chosen = st.selectbox("Demo case", cases)
    st.markdown("Keys stay in `.env` and are never shown here.")
    st.caption("Start the inbox with `python extension/bridge.py`, then use the browser extension.")

left, center, right = st.columns([1.1, 1.3, 1.2])

case_input = None
if chosen != "(open page)":
    case_input = load_case(chosen)

snapshot = load_inbox()
page_listing = None
page_error = None
if snapshot:
    try:
        page_listing = listing_from_page(snapshot)
    except ValueError as exc:
        page_error = str(exc)

with left:
    st.subheader("Open page")
    if chosen == "02_fabricated" or (case_input and case_input.text.startswith("SYNTHETIC TEST LISTING")):
        st.info("SYNTHETIC TEST LISTING")
    if chosen == "(open page)":
        if page_error:
            st.error(page_error)
        elif page_listing is None:
            st.info("No page yet. On the listing tab, click Send page to StayGuard.")
        else:
            st.write(snapshot.get("title") or "Captured page")
            if snapshot.get("phone"):
                st.write(f"Phone: {snapshot.get('phone')}")
            st.caption(snapshot.get("page_url") or "")
            st.text_area("Page text sent to the agent", value=page_listing.text, height=220, disabled=True)
            for url in page_listing.image_urls:
                st.image(url, use_container_width=True)
        run = st.button("Check this page", type="primary", disabled=page_listing is None)
    else:
        st.text_area("Demo listing", value=case_input.text, height=220, disabled=True)
        for path in case_input.image_paths:
            st.image(path, use_container_width=True)
        run = st.button("Check demo case", type="primary")

if "events" not in st.session_state:
    st.session_state.events = []
    st.session_state.report = None

if run:
    try:
        if chosen == "(open page)":
            if page_listing is None:
                st.error("No captured page.")
                st.stop()
            inp = page_listing
        else:
            inp = ListingInput(
                text=case_input.text,
                image_paths=case_input.image_paths,
                image_urls=case_input.image_urls,
                optional_url=case_input.optional_url,
                case_id=chosen,
            )
        state = InvestigationState()
        st.session_state.events = []
        st.session_state.report = None
        timeline = center.container()
        cards = right.container()
        for event in run_agent(inp, state):
            st.session_state.events.append(event.model_dump())
            with timeline:
                if event.type == "tool_call":
                    st.write(f"**{event.payload.get('tool')}** `{event.payload.get('args')}`")
                elif event.type == "tool_result":
                    result = event.payload.get("result") or {}
                    badge = " · replayed" if result.get("cached") else ""
                    st.write(f"↳ {event.payload.get('tool')} ok={result.get('ok')}{badge}")
                    if result.get("error"):
                        st.caption(result["error"])
                elif event.type in {"plan", "status", "nudge", "error"}:
                    st.write(event.text)
            if event.type == "evidence":
                evidence = event.payload.get("evidence") or {}
                with cards:
                    st.markdown(f"**{STATUS_LABEL.get(evidence.get('status'), evidence.get('status'))}** · {evidence.get('kind')}")
                    st.write(evidence.get("claim"))
                    for url in evidence.get("source_urls") or []:
                        st.markdown(f"- [{url}]({url})")
                    pair = event.payload.get("image_pair")
                    if pair:
                        cols = st.columns(2)
                        cols[0].image(pair[0], caption="Listing image")
                        cols[1].image(pair[1], caption="Matched image")
            if event.type == "final":
                st.session_state.report = event.payload.get("report")
    except Exception as exc:
        st.error(str(exc))

with center:
    st.subheader("Timeline")
    if not st.session_state.events:
        st.caption("Events appear here after the check starts.")
    elif not run:
        for event in st.session_state.events:
            st.write(f"**{event['type']}** {event.get('text', '')}")

with right:
    st.subheader("Evidence")
    evidence_events = [ev for ev in st.session_state.events if ev.get("type") == "evidence"]
    if not evidence_events:
        st.caption("Evidence cards appear here.")
    elif not run:
        for event in evidence_events:
            evidence = (event.get("payload") or {}).get("evidence") or {}
            st.markdown(f"**{STATUS_LABEL.get(evidence.get('status'), evidence.get('status'))}** · {evidence.get('kind')}")
            st.write(evidence.get("claim"))
            for url in evidence.get("source_urls") or []:
                st.markdown(f"- [{url}]({url})")
            pair = (event.get("payload") or {}).get("image_pair")
            if pair:
                cols = st.columns(2)
                cols[0].image(pair[0], caption="Listing image")
                cols[1].image(pair[1], caption="Matched image")

report = st.session_state.report
if report:
    st.divider()
    level = report.get("risk_level", "INSUFFICIENT_EVIDENCE")
    st.subheader(RISK_LEVEL_TEXT.get(level, level))
    st.write(report.get("summary", ""))
    cols = st.columns(4)
    cols[0].markdown("**Verified**")
    cols[0].write("\n".join(report.get("verified") or ["—"]))
    cols[1].markdown("**Risk indicators**")
    cols[1].write("\n".join(report.get("risk_indicators") or ["—"]))
    cols[2].markdown("**Missing**")
    cols[2].write("\n".join(report.get("missing") or ["—"]))
    cols[3].markdown("**Inconclusive**")
    cols[3].write("\n".join(report.get("inconclusive") or ["—"]))
    st.markdown("**Next steps**")
    for step in report.get("next_steps") or []:
        st.write(f"- {step}")
    st.markdown("**What could not be verified**")
    for item in report.get("limitations") or []:
        st.write(f"- {item}")
    st.caption(DISCLAIMER)
