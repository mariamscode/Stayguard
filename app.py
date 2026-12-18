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
from stayguard.security import sanitize_text, save_upload, static_block_reason
from stayguard.state import InvestigationState

PASTE = "(paste a listing)"
CASE_LABELS = {
    "01_legit": "01 · Real hotel",
    "02_fabricated": "02 · Photo of another building",
    "03_reused": "03 · Reused photo",
    "04_contradiction": "04 · Walking time does not fit",
    "05_inconclusive": "05 · Too little information",
    "06_payment_pressure": "06 · Payment pressure",
    "07_prompt_injection": "07 · Hidden instruction",
}
STATUS_COLOR = {
    "VERIFIED": "green",
    "RISK_INDICATOR": "red",
    "MISSING": "gray",
    "INCONCLUSIVE": "orange",
}
LEVEL_STYLE = {
    "LOW_CONCERN": ("success", ":material/check_circle:"),
    "ELEVATED": ("warning", ":material/warning:"),
    "HIGH_CONCERN": ("error", ":material/error:"),
    "INSUFFICIENT_EVIDENCE": ("info", ":material/help:"),
}


def _case_label(name: str) -> str:
    if name == PASTE:
        return "Paste your own listing"
    return CASE_LABELS.get(name, name)


def _init_state() -> None:
    st.session_state.setdefault("listing_text", "")
    st.session_state.setdefault("property_url", "")
    st.session_state.setdefault("example_paths", [])
    st.session_state.setdefault("example_urls", [])
    st.session_state.setdefault("case_note", "")
    st.session_state.setdefault("last_result", None)


def _apply_demo_case() -> None:
    chosen = st.session_state.demo_case
    st.session_state.last_result = None
    if chosen == PASTE:
        st.session_state.listing_text = ""
        st.session_state.property_url = ""
        st.session_state.example_paths = []
        st.session_state.example_urls = []
        st.session_state.case_note = ""
        return
    loaded = load_case(TESTCASES_DIR / chosen)
    st.session_state.listing_text = loaded.text
    st.session_state.property_url = loaded.optional_url or ""
    st.session_state.example_paths = list(loaded.image_paths)
    st.session_state.example_urls = list(loaded.image_urls)
    st.session_state.case_note = (
        "Synthetic test case. The names in this listing are not a real offer."
        if loaded.text.startswith("SYNTHETIC TEST CASE")
        else ""
    )


def _clear_result() -> None:
    st.session_state.last_result = None


def _website_message(url: str) -> str | None:
    reason = static_block_reason(url)
    if reason == "platform is blocked":
        return (
            "This is a booking-platform link. StayGuard does not open Booking, Airbnb, "
            "Vrbo, Expedia, Agoda, or Tripadvisor. Paste the listing text instead. "
            "The check below uses the text and photos only."
        )
    if reason:
        return (
            "This website link cannot be opened. Use the property's own public "
            "http or https address. The check below uses the text and photos only."
        )
    return None


def _show_level(level: str) -> None:
    kind, icon = LEVEL_STYLE.get(level, ("info", ":material/help:"))
    text = RISK_LEVEL_TEXT.get(level, level or "No result")
    title, _, body = text.partition("–")
    alert = {"success": st.success, "warning": st.warning, "error": st.error, "info": st.info}[kind]
    alert((body or title).strip(), icon=icon, title=title.strip())


def _show_rows(title: str, rows: list[str]) -> None:
    if not rows:
        return
    st.markdown(f"**{title}**")
    for row in rows:
        st.write("- " + sanitize_text(row))


def _render_empty() -> None:
    with st.container(border=True, height="stretch"):
        st.subheader("Result", icon=":material/fact_check:")
        st.markdown("The concern level shows up here.")
        st.caption(
            "Paste the listing text, add up to two photos, and optionally the property's own website."
        )


def _render_result(bundle: dict) -> None:
    report = bundle.get("report") or {}
    with st.container(border=True):
        st.subheader("Result", icon=":material/fact_check:")
        if bundle.get("blocked_note"):
            st.error(bundle["blocked_note"], icon=":material/link_off:")
        _show_level(report.get("risk_level", ""))
        summary = sanitize_text(report.get("summary") or "")
        if summary:
            st.write(summary)
        pairs = bundle.get("pairs") or []
        if pairs:
            st.markdown("**Photos**")
            for pair in pairs:
                columns = st.columns(2, vertical_alignment="top")
                columns[0].image(
                    pair[0],
                    caption="Listing photo",
                    alt="Photo attached to this listing",
                )
                if pair[1]:
                    columns[1].caption("Possible match")
                    columns[1].write(pair[1])
        _show_rows("Consistent", report.get("verified") or [])
        _show_rows("Indicators", report.get("risk_indicators") or [])
        _show_rows("Missing", report.get("missing") or [])
        _show_rows("Inconclusive", report.get("inconclusive") or [])
        _show_rows("Next steps", report.get("next_steps") or [])
        for line in report.get("limitations") or []:
            st.caption(sanitize_text(line))
        st.caption(DISCLAIMER)

    with st.expander("How this was checked", icon=":material/timeline:"):
        signals = bundle.get("signals") or []
        if signals:
            st.caption("Text signals: " + ", ".join(signals))
        st.caption(f"Images counted: {bundle.get('image_count', 0)}")
        for event in bundle.get("events") or []:
            label = sanitize_text(event.text)
            if event.type == "final":
                continue
            if event.type == "tool_result":
                cached = (event.payload.get("result") or {}).get("cached")
                prefix = "Cached result. " if cached else ""
                st.caption(prefix + label)
            elif event.type == "error":
                st.error(label)
            elif event.type == "nudge":
                st.info(label)
            elif event.type == "evidence":
                evidence = event.payload.get("evidence") or {}
                status = evidence.get("status", "")
                st.badge(status or "Evidence", color=STATUS_COLOR.get(status, "gray"))
                st.write(sanitize_text(evidence.get("claim") or label))
            elif event.type == "plan":
                st.write(label)
            else:
                st.caption(label)


st.set_page_config(page_title="StayGuard", page_icon=":material/shield:", layout="wide")
_init_state()

with st.sidebar:
    st.header("Run", icon=":material/tune:")
    mode = st.segmented_control(
        "Mode",
        ["replay", "live"],
        default="replay",
        required=True,
        key="run_mode",
        on_change=_clear_result,
        help="Replay uses saved results, so the demo does not depend on the network.",
        width="stretch",
    )
    os.environ["STAYGUARD_MODE"] = mode or "replay"
    settings = get_settings()
    if settings.replay:
        st.warning(REPLAY_BANNER, icon=":material/history:")
    folders = [path.name for path in case_dirs()]
    st.selectbox(
        "Example",
        [PASTE, *folders],
        format_func=_case_label,
        key="demo_case",
        on_change=_apply_demo_case,
        help="Loads a prepared listing. You can still edit the text before checking.",
    )
    st.caption("Contact check is local. StayGuard does not call the number or open Booking or Airbnb.")
    if settings.mode == "live" and not settings.xai_api_key:
        st.caption("No XAI_API_KEY. A live run uses the offline checks.")
    with st.expander("Example timeline", icon=":material/history:"):
        mock_path = Path("data/mock_events.json")
        if mock_path.exists():
            mock_events = json.loads(mock_path.read_text(encoding="utf-8"))
            st.caption(f"{len(mock_events)} saved events. This is a sample, not a new check.")
            for event in mock_events:
                cached = ((event.get("payload") or {}).get("result") or {}).get("cached")
                prefix = "Cached result. " if cached else ""
                st.caption(prefix + f"{event.get('type')}: {sanitize_text(event.get('text') or '')}")

st.title("StayGuard", icon=":material/shield:")
st.caption(DISCLAIMER)
st.markdown(
    "Paste a listing, add photos, and optionally the property's own website. "
    "The result is a concern level and the evidence behind it."
)

left, right = st.columns(2, vertical_alignment="top")
with left:
    with st.form("listing_form", border=True):
        st.subheader("Listing", icon=":material/description:")
        if st.session_state.case_note:
            st.info(st.session_state.case_note, icon=":material/science:")
        example_paths = list(st.session_state.example_paths)
        example_urls = list(st.session_state.example_urls)
        example_count = len(set(example_paths) | set(example_urls))
        if example_count:
            st.caption(f"{example_count} photo references from this example are included. At most 2 are checked.")
        st.text_area(
            "Listing text",
            height=280,
            key="listing_text",
            placeholder="Name, address, price, host, and how they ask to be paid.",
            help="Paste the description from the listing. StayGuard does not open Booking or Airbnb.",
        )
        uploads = st.file_uploader(
            "Photos",
            type=["jpg", "jpeg", "png", "webp"],
            accept_multiple_files=True,
            help="JPEG, PNG, or WebP, up to 25 MiB each. At most 2 photos are checked.",
        )
        st.text_input(
            "Property website",
            key="property_url",
            placeholder="https://www.hotel.example",
            help="The property's own website. Booking, Airbnb, Vrbo, Expedia, Agoda, and Tripadvisor links are not opened.",
        )
        submitted = st.form_submit_button(
            "Check this listing",
            type="primary",
            icon=":material/policy:",
            width="stretch",
        )

with right:
    result_box = st.container()

if submitted:
    text = st.session_state.listing_text
    website = (st.session_state.property_url or "").strip()
    blocked_note = _website_message(website) if website else None
    image_paths = list(st.session_state.example_paths)
    image_urls = list(st.session_state.example_urls)
    errors: list[str] = []
    for upload in uploads or []:
        try:
            saved = save_upload(upload.name, upload.getvalue())
            image_paths.append(str(saved))
        except ValueError as exc:
            errors.append(f"{upload.name}: {exc}")
    if errors or (not text.strip() and not image_paths and not image_urls):
        with result_box:
            for message in errors:
                st.error(message)
            if not text.strip() and not image_paths and not image_urls:
                st.error("Paste the listing text or add a photo first.")
            if st.session_state.last_result:
                _render_result(st.session_state.last_result)
            else:
                _render_empty()
    else:
        listing = ListingInput(
            text=text,
            image_paths=image_paths,
            image_urls=image_urls,
            optional_url=None if blocked_note else (website or None),
            case_id=None if st.session_state.demo_case == PASTE else st.session_state.demo_case,
        )
        with result_box:
            with st.spinner("Checking the listing"):
                state = InvestigationState()
                events = list(run_agent(listing, state))
            report = {}
            pairs: list[list[str]] = []
            for event in events:
                if event.type == "final":
                    report = event.payload.get("report") or {}
                elif event.type == "evidence":
                    pair = (event.payload or {}).get("image_pair")
                    if pair and pair[0] and Path(pair[0]).is_file():
                        pairs.append(pair)
            st.session_state.last_result = {
                "report": report,
                "events": events,
                "pairs": pairs,
                "signals": list(state.facts.observed_signals) if state.facts else [],
                "image_count": len(set(listing.image_paths) | set(listing.image_urls)),
                "blocked_note": blocked_note,
            }
            _render_result(st.session_state.last_result)
elif st.session_state.last_result:
    with result_box:
        _render_result(st.session_state.last_result)
else:
    with result_box:
        _render_empty()
