"""StayGuard Streamlit UI. Replay runs are labeled. No phone call is placed."""
from __future__ import annotations

import json
import os
from pathlib import Path

import streamlit as st

from stayguard.agent import run_agent
from stayguard.cases import case_dirs, load_case
from stayguard.config import REPLAY_BANNER, TESTCASES_DIR, get_settings
from stayguard.schemas import DISCLAIMER, RISK_LEVEL_TEXT, ListingInput
from stayguard.security import sanitize_text, save_upload
from stayguard.state import InvestigationState

st.set_page_config(page_title="StayGuard", layout="wide")
st.title("StayGuard")
st.caption(DISCLAIMER)

with st.sidebar:
    st.header("Run")
    mode = st.selectbox("Mode", ["replay", "live"], index=0)
    os.environ["STAYGUARD_MODE"] = mode
    settings = get_settings()
    if settings.replay:
        st.warning(REPLAY_BANNER)
    cases = case_dirs()
    case_names = ["(paste a listing)"] + [path.name for path in cases]
    chosen = st.selectbox("Demo case", case_names)
    st.caption("Contact check is local. StayGuard does not call the number.")
    if settings.mode == "live" and not settings.xai_api_key:
        st.info("No XAI_API_KEY. Live runs fall back to the offline investigator.")

if settings.replay:
    st.warning(REPLAY_BANNER)

left, right = st.columns([1, 1])
with left:
    st.subheader("Listing")
    prefill = ""
    pre_paths: list[str] = []
    pre_urls: list[str] = []
    pre_url = ""
    if chosen != "(paste a listing)":
        loaded = load_case(TESTCASES_DIR / chosen)
        prefill = loaded.text
        pre_paths = loaded.image_paths
        pre_urls = loaded.image_urls
        pre_url = loaded.optional_url or ""
        if loaded.text.startswith("SYNTHETIC TEST CASE"):
            st.info("Synthetic test case. The names in this listing are not a real offer.")
    text = st.text_area("Listing text", value=prefill, height=280)
    uploads = st.file_uploader(
        "Photos (JPEG, PNG, or WebP, max 25 MiB)",
        type=["jpg", "jpeg", "png", "webp"],
        accept_multiple_files=True,
    )
    optional_url = st.text_input("Property website (optional)", value=pre_url)
    investigate = st.button("Investigate", type="primary")

with right:
    st.subheader("Result")
    result_box = st.container()

if investigate:
    image_paths = list(pre_paths)
    image_urls = list(pre_urls)
    errors: list[str] = []
    for upload in uploads or []:
        try:
            saved = save_upload(upload.name, upload.getvalue())
            image_paths.append(str(saved))
        except ValueError as exc:
            errors.append(f"{upload.name}: {exc}")
    for message in errors:
        st.error(message)
    listing = ListingInput(
        text=text,
        image_paths=image_paths,
        image_urls=image_urls,
        optional_url=optional_url.strip() or None,
        case_id=None if chosen == "(paste a listing)" else chosen,
    )
    image_count = len(set(listing.image_paths) | set(listing.image_urls))
    state = InvestigationState()
    events = list(run_agent(listing, state))
    report = None
    with result_box:
        st.write(f"Images counted: {image_count}")
        if state.facts and state.facts.observed_signals:
            st.write("Text signals: " + ", ".join(state.facts.observed_signals))
        for event in events:
            label = sanitize_text(event.text)
            if event.type == "final":
                report = event.payload.get("report") or {}
                continue
            if event.type == "tool_result":
                cached = (event.payload.get("result") or {}).get("cached")
                prefix = "Cached result. " if cached else ""
                st.caption(prefix + label)
            elif event.type == "evidence":
                evidence = event.payload.get("evidence") or {}
                status = evidence.get("status", "")
                st.markdown(f"**{status}** · {evidence.get('kind', '')}")
                st.write(sanitize_text(evidence.get("claim") or label))
                pair = event.payload.get("image_pair")
                if pair and pair[0] and Path(pair[0]).is_file():
                    columns = st.columns(2)
                    columns[0].image(pair[0], caption="Listing image")
                    if pair[1]:
                        columns[1].write(pair[1])
            elif event.type == "error":
                st.error(label)
            elif event.type == "nudge":
                st.info(label)
            elif event.type == "plan":
                st.write(label)
            else:
                st.caption(label)
        if report:
            level = report.get("risk_level", "")
            st.subheader(RISK_LEVEL_TEXT.get(level, level))
            st.write(sanitize_text(report.get("summary") or ""))
            for title, key in (
                ("Consistent", "verified"),
                ("Indicators", "risk_indicators"),
                ("Missing", "missing"),
                ("Inconclusive", "inconclusive"),
            ):
                rows = report.get(key) or []
                if rows:
                    st.markdown(f"**{title}**")
                    for row in rows:
                        st.write("- " + sanitize_text(row))
            st.markdown("**Next steps**")
            for row in report.get("next_steps") or []:
                st.write("- " + sanitize_text(row))
            st.caption(DISCLAIMER)

with st.expander("Mock timeline (no investigator)"):
    mock_path = Path("data/mock_events.json")
    if mock_path.exists():
        mock_events = json.loads(mock_path.read_text(encoding="utf-8"))
        st.caption(f"{len(mock_events)} saved events")
        for event in mock_events:
            cached = ((event.get("payload") or {}).get("result") or {}).get("cached")
            prefix = "Cached result. " if cached else ""
            st.caption(prefix + f"{event.get('type')}: {sanitize_text(event.get('text') or '')}")
