"""StayGuard Streamlit UI. Replay runs are labeled. No phone call is placed."""
from __future__ import annotations

import json
import os
from pathlib import Path

import streamlit as st

from stayguard.agent import run_agent
from stayguard.cases import case_dirs, load_case
from stayguard.language import translate_quote
from stayguard.listing_links import platform_urls
from stayguard.config import REPLAY_BANNER, TESTCASES_DIR, get_settings
from stayguard.schemas import DISCLAIMER, RISK_LEVEL_TEXT, ListingInput
from stayguard.security import extract_pdf_images, extract_pdf_text, sanitize_text, save_upload, static_block_reason
from stayguard.snapshot import load_snapshot
from stayguard.state import InvestigationState

PASTE = "(paste a listing)"
OPEN = "(open page)"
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
    if name == OPEN:
        return "Open page"
    return CASE_LABELS.get(name, name)


INPUT_MODES = ("Paste text", "Photos or PDF", "Website")


def _init_state() -> None:
    st.session_state.setdefault("listing_text", "")
    st.session_state.setdefault("website", "")
    st.session_state.setdefault("uploader_key", 0)
    st.session_state.setdefault("mode", "Paste text")
    st.session_state.setdefault("input_mode", "Paste text")
    st.session_state.setdefault("pending", None)
    st.session_state.setdefault("result", None)
    st.session_state.setdefault("form_error", "")
    st.session_state.setdefault("example_paths", [])
    st.session_state.setdefault("example_urls", [])
    st.session_state.setdefault("case_note", "")
    st.session_state.setdefault("demo_case", PASTE)
    st.session_state.setdefault("run_mode", "replay")


def _selected_input_mode() -> str:
    chosen = st.session_state.get("mode")
    if chosen in INPUT_MODES:
        return chosen
    return st.session_state.get("input_mode") or "Paste text"


def _apply_open_page() -> None:
    loaded = load_snapshot(Path("runs/inbox/latest.json"))
    st.session_state.result = None
    st.session_state.example_paths = []
    if loaded is None:
        st.session_state.listing_text = ""
        st.session_state.website = ""
        st.session_state.example_urls = []
        st.session_state.case_note = (
            "No open page yet. Start the bridge and click Check this page in the extension."
        )
        return
    st.session_state.listing_text = loaded["text"]
    st.session_state.website = loaded["page_url"]
    st.session_state.example_urls = list(loaded["image_urls"])
    if loaded["blocked_page"]:
        st.session_state.case_note = (
            "This tab is a booking platform. The text and photos are checked. The link is not opened."
        )
    else:
        st.session_state.case_note = (
            "Read from the open tab. Awards and logos are not treated as room photos."
        )


def _apply_demo_case() -> None:
    chosen = st.session_state.demo_case
    st.session_state.result = None
    if chosen == OPEN:
        _apply_open_page()
        return
    if chosen == PASTE:
        st.session_state.listing_text = ""
        st.session_state.website = ""
        st.session_state.example_paths = []
        st.session_state.example_urls = []
        st.session_state.case_note = ""
        return
    loaded = load_case(TESTCASES_DIR / chosen)
    st.session_state.listing_text = loaded.text
    st.session_state.website = loaded.optional_url or ""
    st.session_state.example_paths = list(loaded.image_paths)
    st.session_state.example_urls = list(loaded.image_urls)
    st.session_state.case_note = (
        "Synthetic test case. The names in this listing are not a real offer."
        if loaded.text.startswith("SYNTHETIC TEST CASE")
        else ""
    )


def _clear_result() -> None:
    st.session_state.result = None


def _queue_check() -> None:
    """Copy the active input, then clear the fields. Runs before the widgets render."""
    mode = _selected_input_mode()
    text = st.session_state.get("listing_text") or ""
    website = (st.session_state.get("website") or "").strip()
    file_key = f"files_{st.session_state.uploader_key}"
    uploads = list(st.session_state.get(file_key) or [])
    files = [
        (item.name, getattr(item, "type", "") or "", item.getvalue())
        for item in uploads
    ]
    if mode == "Paste text":
        ready = bool(text.strip())
        message = "Paste the listing text."
    elif mode == "Photos or PDF":
        ready = bool(files or st.session_state.example_paths or st.session_state.example_urls)
        message = "Add a photo or PDF."
    else:
        ready = bool(website)
        message = "Enter the property's own website."
    if not ready:
        st.session_state.form_error = message
        return
    st.session_state.form_error = ""
    st.session_state.input_mode = mode
    st.session_state.pending = {
        "mode": mode,
        "text": text if mode == "Paste text" else "",
        "website": website if mode == "Website" else "",
        "files": files if mode == "Photos or PDF" else [],
        "example_paths": list(st.session_state.example_paths) if mode == "Photos or PDF" else [],
        "example_urls": list(st.session_state.example_urls) if mode == "Photos or PDF" else [],
        "case_id": None if st.session_state.demo_case in {PASTE, OPEN} else st.session_state.demo_case,
    }
    st.session_state.listing_text = ""
    st.session_state.website = ""
    st.session_state.uploader_key += 1
    st.session_state.example_paths = []
    st.session_state.example_urls = []


PLATFORM_NOTICE = (
    "Booking, Airbnb, and Tripadvisor links are not opened. "
    "The information on those sites cannot be checked from the link, for data-protection reasons. "
    "Copy the listing text, upload a screenshot, or upload a PDF."
)


def _platform_notice(text: str, url: str) -> str | None:
    if url and static_block_reason(url) == "platform is blocked":
        return PLATFORM_NOTICE
    if platform_urls(text or ""):
        return PLATFORM_NOTICE
    return None


def _website_message(url: str) -> str | None:
    reason = static_block_reason(url)
    if reason == "platform is blocked":
        return PLATFORM_NOTICE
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
        st.markdown("The risk level shows up here.")
        st.caption("First the risk, then the evidence, then what is still open, and last the next steps.")


def _source_quote(quote: str) -> str:
    text = sanitize_text(quote or "").strip()
    if not text or text.startswith(("The ", "This ", "OpenStreetMap", "A ", "No ", "StayGuard ")):
        return ""
    return text


def _quote_line(quote: str, translation: str = "") -> None:
    text = _source_quote(quote)
    if not text:
        return
    english = translation or text
    st.caption(f'Quote: "{text}" (translation: "{english}")')


def _render_assessment(assessment: dict) -> None:
    risk = assessment.get("risk") or "low"
    confidence = {"low": "low", "medium": "medium", "high": "high"}.get(assessment.get("confidence"), "low")
    titles = {
        "low": "Low risk",
        "medium": "Medium risk",
        "high": "High risk",
        "not_assessed": "Not assessed",
    }
    styles = {"low": "success", "medium": "warning", "high": "error", "not_assessed": "info"}
    alert = {"success": st.success, "warning": st.warning, "error": st.error, "info": st.info}[styles.get(risk, "info")]
    alert(sanitize_text(assessment.get("summary") or ""), icon=":material/policy:", title=titles.get(risk, "Result"))
    language = assessment.get("source_language") or "und"
    st.caption(f"Confidence: {confidence}. Source language: {language}.")

    protective = assessment.get("protective_signals") or []
    if protective:
        with st.container(border=True):
            st.markdown("**In favor**")
            st.caption("This is in the text, or it was checked.")
            for item in protective:
                st.write(sanitize_text(item.get("finding") or ""))
                _quote_line(item.get("quote") or "", item.get("translation") or "")

    indicators = assessment.get("risk_indicators") or []
    if indicators:
        with st.container(border=True):
            st.markdown("**Pay attention**")
            st.caption("Each point has a quote.")
            for item in indicators:
                st.write(sanitize_text(item.get("finding") or ""))
                _quote_line(item.get("quote") or "", item.get("translation") or "")

    problems = assessment.get("input_problems") or []
    if problems:
        with st.container(border=True):
            st.markdown("**Input problem**")
            for item in problems:
                st.write(sanitize_text(item))

    pending = assessment.get("checks_not_completed") or []
    if pending:
        with st.container(border=True):
            st.markdown("**Not checked**")
            st.caption("These steps are missing. They do not raise the risk.")
            for item in pending:
                label = sanitize_text(item.get("check") or "Check")
                reason = sanitize_text(item.get("reason") or "")
                st.write(f"{label}: {reason}")

    steps = assessment.get("next_steps") or []
    if steps:
        with st.container(border=True):
            st.markdown("**Next steps**")
            st.caption("What you can do next.")
            for number, step in enumerate(steps, start=1):
                st.write(f"{number}. {sanitize_text(step)}")


_PAGE_LABELS = {
    "home": "Home",
    "imprint": "Imprint",
    "contact": "Contact",
    "terms": "Terms",
    "booking": "Booking",
    "rooms": "Rooms",
    "about": "About",
    "privacy": "Privacy",
    "other": "Page",
}


def _render_page_facts(pages: list[dict]) -> None:
    if not pages:
        return
    with st.container(border=True):
        st.markdown("**From the website**")
        st.caption("Only what is written on the page that was read. This is not a judgement.")
        for page in pages:
            kind = _PAGE_LABELS.get(page.get("page_type") or "", "Page")
            st.markdown(f"**{kind}**")
            if page.get("url"):
                st.caption(sanitize_text(page["url"]))
            address = page.get("address") or {}
            place = ", ".join(
                part
                for part in (
                    address.get("street"),
                    " ".join(bit for bit in (address.get("postal_code"), address.get("city")) if bit),
                    address.get("region"),
                    address.get("country"),
                )
                if part
            )
            rows = [
                ("Name", page.get("property_name")),
                ("Legal entity", page.get("legal_entity")),
                ("Address", place or None),
                ("Phone", ", ".join(page.get("phones") or [])),
                ("Email", ", ".join(page.get("emails") or [])),
                ("VAT ID", page.get("vat_id")),
                ("Company register", page.get("company_register_no")),
                ("Authority", page.get("chamber_or_authority")),
                ("Payment", ", ".join(page.get("payment_methods") or [])),
            ]
            bank = page.get("bank_details") or {}
            if bank.get("iban"):
                holder = bank.get("account_holder") or ""
                rows.append(("IBAN", f"{bank['iban']} {holder}".strip()))
            prepay = page.get("prepayment") or {}
            if prepay.get("required") is True:
                detail = " ".join(bit for bit in (prepay.get("share"), prepay.get("deadline")) if bit)
                rows.append(("Prepayment", detail or "mentioned"))
            elif prepay.get("required") is False:
                rows.append(("Prepayment", "not required"))
            for label, value in rows:
                if value:
                    st.write(f"{label}: {sanitize_text(str(value))}")
            for quote in page.get("pressure_language") or []:
                shown = sanitize_text(quote)
                st.caption(f'Quote: "{shown}" (translation: "{sanitize_text(translate_quote(shown))}")')


def _render_result(bundle: dict) -> None:
    report = bundle.get("report") or {}
    assessment = bundle.get("assessment") or {}
    with st.container(border=True):
        st.subheader("Result", icon=":material/fact_check:")
        if bundle.get("input_mode"):
            st.caption(f"Checked from: {bundle['input_mode']}")
        for message in bundle.get("errors") or []:
            st.error(message)
        if bundle.get("blocked_note"):
            st.error(bundle["blocked_note"], icon=":material/link_off:")
        if assessment:
            _render_assessment(assessment)
        elif report.get("risk_level"):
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
        _render_page_facts(bundle.get("page_facts") or [])
        extraction = bundle.get("extraction") or {}
        page_facts = bundle.get("page_facts") or []
        if extraction or page_facts:
            with st.expander("Extracted details"):
                st.caption("Only what is actually in the text or on the page.")
                if extraction:
                    st.json(extraction)
                if page_facts:
                    st.json(page_facts)
        st.caption(DISCLAIMER)

    with st.expander("Technical details", icon=":material/timeline:"):
        _show_rows("Consistent", report.get("verified") or [])
        _show_rows("Indicators", report.get("risk_indicators") or [])
        _show_rows("Missing", report.get("missing") or [])
        inconclusive = report.get("inconclusive") or []
        reviews = [row for row in inconclusive if "review" in row.lower()]
        _show_rows("Reviews", reviews)
        _show_rows("Inconclusive", [row for row in inconclusive if row not in reviews])
        for line in report.get("limitations") or []:
            st.caption(sanitize_text(line))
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


def _finish_check(pending: dict) -> dict:
    """Run the existing check on the copied input. The agent itself is unchanged."""
    text = pending.get("text") or ""
    website = (pending.get("website") or "").strip()
    blocked_note = _website_message(website) if website else None
    image_paths = list(pending.get("example_paths") or [])
    image_urls = list(pending.get("example_urls") or [])
    errors: list[str] = []
    for name, _kind, data in pending.get("files") or []:
        try:
            saved = save_upload(name, data)
        except ValueError as exc:
            errors.append(f"{name}: {exc}")
            continue
        if saved.suffix.lower() == ".pdf":
            extracted = extract_pdf_text(saved)
            pdf_images = extract_pdf_images(saved)
            for image_path in pdf_images:
                image_paths.append(str(image_path))
            if extracted:
                text = f"{text}\n{extracted}".strip()
            elif not pdf_images:
                errors.append(f"{name}: no readable text in this PDF")
        else:
            image_paths.append(str(saved))
    platform_note = _platform_notice(text, website)
    has_material = bool(text.strip() or image_paths or image_urls or (website and not blocked_note))
    base = {
        "input_mode": pending.get("mode") or "",
        "errors": errors,
        "blocked_note": platform_note or blocked_note,
        "report": {},
        "assessment": {},
        "extraction": {},
        "page_facts": [],
        "events": [],
        "pairs": [],
        "signals": [],
        "image_count": 0,
    }
    if errors or not has_material:
        if not (platform_note or blocked_note) and not text.strip() and not image_paths and not image_urls:
            base["errors"] = [
                *errors,
                "Paste the listing text, add a photo or PDF, or enter the property's own website.",
            ]
        return base
    listing = ListingInput(
        text=text,
        image_paths=image_paths,
        image_urls=image_urls,
        optional_url=None if blocked_note else (website or None),
        case_id=pending.get("case_id"),
    )
    state = InvestigationState()
    events = list(run_agent(listing, state))
    report = {}
    assessment = {}
    extraction = {}
    page_facts = []
    pairs: list[list[str]] = []
    for event in events:
        if event.type == "final":
            report = event.payload.get("report") or {}
            assessment = event.payload.get("assessment") or {}
            extraction = event.payload.get("extraction") or {}
            page_facts = event.payload.get("page_facts") or []
        elif event.type == "evidence":
            pair = (event.payload or {}).get("image_pair")
            if pair and pair[0] and Path(pair[0]).is_file():
                pairs.append(pair)
    base.update(
        {
            "report": report,
            "assessment": assessment,
            "extraction": extraction,
            "page_facts": page_facts,
            "events": events,
            "pairs": pairs,
            "signals": list(state.facts.observed_signals) if state.facts else [],
            "image_count": len(set(listing.image_paths) | set(listing.image_urls)),
        }
    )
    return base


st.set_page_config(page_title="StayGuard", page_icon=":material/shield:", layout="wide")
_init_state()

with st.sidebar:
    st.header("Run", icon=":material/tune:")
    mode = st.segmented_control(
        "Mode",
        ["replay", "live"],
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
        [PASTE, OPEN, *folders],
        format_func=_case_label,
        key="demo_case",
        on_change=_apply_demo_case,
        help="Loads a prepared listing. You can still edit the text before checking.",
    )
    if st.session_state.get("demo_case") == OPEN and st.button("Reload open page"):
        _apply_open_page()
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
    "Enter the property's own website, or paste the listing text and photos. "
    "The result is a concern level and the evidence behind it."
)

left, right = st.columns(2, vertical_alignment="top")
with left:
    with st.container(border=True):
        st.subheader("Listing", icon=":material/description:")
        st.segmented_control(
            "What to check",
            list(INPUT_MODES),
            key="mode",
            width="stretch",
        )
        selected = st.session_state.get("mode")
        if selected not in INPUT_MODES:
            selected = st.session_state.get("input_mode") or "Paste text"
        else:
            st.session_state.input_mode = selected
        if st.session_state.case_note:
            st.info(st.session_state.case_note, icon=":material/science:")
        if selected == "Paste text":
            st.text_area(
                "Listing text",
                height=280,
                key="listing_text",
                placeholder="Name, address, price, host, and how they ask to be paid.",
                help="Only this text is checked. A website left over from another check is not included.",
            )
            if _platform_notice(st.session_state.get("listing_text", ""), ""):
                st.error(PLATFORM_NOTICE, icon=":material/link_off:", title="Link not checked")
        elif selected == "Photos or PDF":
            example_count = len(set(st.session_state.example_paths) | set(st.session_state.example_urls))
            if example_count:
                st.caption(f"{example_count} photo references from this example are included. At most 2 are checked.")
            st.file_uploader(
                "Photos or PDF",
                type=["jpg", "jpeg", "png", "webp", "pdf"],
                accept_multiple_files=True,
                key=f"files_{st.session_state.uploader_key}",
                help="JPEG, PNG, WebP, or PDF, up to 25 MiB each. Text and up to 2 photos in a PDF are read. At most 2 photos are checked.",
            )
        else:
            st.text_input(
                "Property website",
                key="website",
                placeholder="https://www.see-villa.eu/",
                help="Only this website is checked. Pasted text and photos are not included.",
            )
            if _platform_notice("", st.session_state.get("website", "")):
                st.error(PLATFORM_NOTICE, icon=":material/link_off:", title="Link not checked")
        if st.session_state.form_error:
            st.error(st.session_state.form_error)
        st.button(
            "Check this listing",
            key="check_listing",
            type="primary",
            icon=":material/policy:",
            width="stretch",
            on_click=_queue_check,
        )

with right:
    if st.session_state.pending is not None:
        with st.status("Checking the listing", expanded=True) as check_status:
            st.write(f"Input: {st.session_state.pending.get('mode') or 'Paste text'}")
            st.session_state.result = _finish_check(st.session_state.pending)
            check_status.update(label="Check finished", state="complete", expanded=False)
        st.session_state.pending = None
    if st.session_state.result:
        _render_result(st.session_state.result)
    else:
        _render_empty()
