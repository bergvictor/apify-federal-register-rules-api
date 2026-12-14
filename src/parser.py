"""Pure US Federal Register API query builder, document normalizer, and deduplication helpers."""
from __future__ import annotations

import datetime as dt
import re
from typing import Any

API_URL = "https://www.federalregister.gov/api/v1/documents.json"

REQUEST_FIELDS: tuple[str, ...] = (
    "document_number",
    "title",
    "type",
    "subtype",
    "executive_order_number",
    "publication_date",
    "effective_on",
    "comments_close_on",
    "agencies",
    "significant",
    "abstract",
    "action",
    "cfr_references",
    "docket_ids",
    "citation",
    "html_url",
    "pdf_url",
    "body_html_url",
    "public_inspection_pdf_url",
)

DEFAULT_DOC_TYPES: tuple[str, ...] = ("RULE", "PRORULE", "PRESDOCU")
VALID_DOC_TYPES: frozenset[str] = frozenset({"RULE", "PRORULE", "NOTICE", "PRESDOCU"})
_DOC_TYPE_ALIASES: dict[str, str] = {
    "RULE": "RULE",
    "FINAL RULE": "RULE",
    "FINAL_RULE": "RULE",
    "PRORULE": "PRORULE",
    "PROPOSED RULE": "PRORULE",
    "PROPOSED_RULE": "PRORULE",
    "NOTICE": "NOTICE",
    "PRESDOCU": "PRESDOCU",
    "PRESIDENTIAL DOCUMENT": "PRESDOCU",
    "PRESIDENTIAL_DOCUMENT": "PRESDOCU",
    "EXECUTIVE ORDER": "PRESDOCU",
}

VALID_PRESIDENTIAL_TYPES: frozenset[str] = frozenset(
    {
        "executive_order",
        "proclamation",
        "memorandum",
        "determination",
        "notice",
        "presidential_order",
        "other",
    }
)

AGENCY_ALIASES: dict[str, str] = {
    "sec": "securities-and-exchange-commission",
    "fda": "food-and-drug-administration",
    "epa": "environmental-protection-agency",
    "ftc": "federal-trade-commission",
    "dod": "defense-department",
    "doj": "justice-department",
    "doc": "commerce-department",
    "doe": "energy-department",
    "hhs": "health-and-human-services-department",
    "dhs": "homeland-security-department",
    "dot": "transportation-department",
    "dol": "labor-department",
    "dos": "state-department",
    "usda": "agriculture-department",
    "hud": "housing-and-urban-development-department",
    "doi": "interior-department",
    "va": "veterans-affairs-department",
    "ed": "education-department",
    "treas": "treasury-department",
    "cfpb": "consumer-financial-protection-bureau",
    "fcc": "federal-communications-commission",
    "cftc": "commodity-futures-trading-commission",
    "fdic": "federal-deposit-insurance-corporation",
    "ferc": "federal-energy-regulatory-commission",
    "occ": "comptroller-of-the-currency",
    "irs": "internal-revenue-service",
    "faa": "federal-aviation-administration",
    "osha": "occupational-safety-and-health-administration",
    "uspto": "patent-and-trademark-office",
}

_RE_SLUG_SEP = re.compile(r"[\s_]+")
_RE_DEPT_OF = re.compile(r"^department-of-(?:the-)?(.+)$")


def _clean_str(val: Any) -> str | None:
    if val is None:
        return None
    s = str(val).strip()
    return s or None


def normalize_doc_types(raw_types: list[str] | None) -> list[str]:
    """Normalize and deduplicate Federal Register document type codes."""
    if raw_types is None:
        return list(DEFAULT_DOC_TYPES)
    out: list[str] = []
    seen: set[str] = set()
    for item in raw_types:
        key = str(item or "").strip().upper()
        code = _DOC_TYPE_ALIASES.get(key)
        if code and code in VALID_DOC_TYPES and code not in seen:
            seen.add(code)
            out.append(code)
    return out


def normalize_presidential_doc_types(raw_subtypes: list[str] | None) -> list[str]:
    """Normalize and validate presidential document subtype slugs."""
    if not raw_subtypes:
        return []
    out: list[str] = []
    seen: set[str] = set()
    for item in raw_subtypes:
        slug = re.sub(r"[\s-]+", "_", str(item or "").strip().lower()).strip("_")
        if slug in VALID_PRESIDENTIAL_TYPES and slug not in seen:
            seen.add(slug)
            out.append(slug)
    return out


def normalize_agency_slug(raw: str) -> str:
    """Normalize agency acronym, 'department-of-X' form, or slug into an official FR slug."""
    s = _RE_SLUG_SEP.sub("-", str(raw or "").strip().lower()).strip("-")
    if not s:
        return ""
    if s in AGENCY_ALIASES:
        return AGENCY_ALIASES[s]
    m = _RE_DEPT_OF.match(s)
    if m:
        return f"{m.group(1)}-department"
    return s


def normalize_agencies(raw_agencies: list[str] | None) -> list[str]:
    if not raw_agencies:
        return []
    out: list[str] = []
    seen: set[str] = set()
    for item in raw_agencies:
        slug = normalize_agency_slug(item)
        if slug and slug not in seen:
            seen.add(slug)
            out.append(slug)
    return out


def build_query_params(
    *,
    query: str = "",
    document_types: list[str] | None = None,
    presidential_doc_types: list[str] | None = None,
    agencies: list[str] | None = None,
    significant_only: bool = False,
    days_back: int = 30,
    page: int = 1,
    per_page: int = 50,
    today: dt.date | None = None,
) -> list[tuple[str, str]]:
    """Build query parameter pairs for Federal Register /api/v1/documents.json."""
    ref_day = today or dt.date.today()
    days_clamped = max(1, min(365, int(days_back)))
    gte_date = (ref_day - dt.timedelta(days=days_clamped)).isoformat()

    params: list[tuple[str, str]] = [
        ("per_page", str(max(1, min(1000, int(per_page))))),
        ("page", str(max(1, int(page)))),
        ("order", "newest"),
        ("conditions[publication_date][gte]", gte_date),
    ]

    q_clean = str(query or "").strip()
    if q_clean:
        params.append(("conditions[term]", q_clean))

    for dtype in normalize_doc_types(document_types):
        params.append(("conditions[type][]", dtype))

    for pdt in normalize_presidential_doc_types(presidential_doc_types):
        params.append(("conditions[presidential_document_type][]", pdt))

    for slug in normalize_agencies(agencies):
        params.append(("conditions[agencies][]", slug))

    if significant_only:
        params.append(("conditions[significant]", "1"))

    for field in REQUEST_FIELDS:
        params.append(("fields[]", field))

    return params


def format_cfr_reference(ref: Any) -> str | None:
    """Format a Federal Register cfr_references object into canonical citation (e.g. '12 CFR 1024')."""
    if isinstance(ref, str):
        return _clean_str(ref)
    if not isinstance(ref, dict):
        return None
    title = _clean_str(ref.get("title"))
    part = _clean_str(ref.get("part"))
    chapter = _clean_str(ref.get("chapter"))
    if not title:
        return None
    if part:
        return f"{title} CFR {part}"
    if chapter:
        return f"{title} CFR Ch. {chapter}"
    return f"{title} CFR"


def normalize_document(raw: dict[str, Any]) -> dict[str, Any]:
    """Normalize a raw Federal Register API document into an analyst-grade record."""
    agency_names: list[str] = []
    agency_slugs: list[str] = []
    seen_names: set[str] = set()
    seen_slugs: set[str] = set()

    for ag in raw.get("agencies") or []:
        if not isinstance(ag, dict):
            continue
        name = _clean_str(ag.get("name")) or _clean_str(ag.get("raw_name"))
        slug = _clean_str(ag.get("slug"))
        if name and name not in seen_names:
            seen_names.add(name)
            agency_names.append(name)
        if slug and slug not in seen_slugs:
            seen_slugs.add(slug)
            agency_slugs.append(slug)

    cfr_refs: list[str] = []
    seen_cfr: set[str] = set()
    for ref in raw.get("cfr_references") or []:
        formatted = format_cfr_reference(ref)
        if formatted and formatted not in seen_cfr:
            seen_cfr.add(formatted)
            cfr_refs.append(formatted)

    docket_ids: list[str] = []
    seen_dockets: set[str] = set()
    for docket in raw.get("docket_ids") or []:
        cleaned = _clean_str(docket)
        if cleaned and cleaned not in seen_dockets:
            seen_dockets.add(cleaned)
            docket_ids.append(cleaned)

    raw_sig = raw.get("significant")
    significant = raw_sig if isinstance(raw_sig, bool) else None

    return {
        "documentNumber": _clean_str(raw.get("document_number")) or "",
        "title": _clean_str(raw.get("title")) or "",
        "type": _clean_str(raw.get("type")),
        "subtype": _clean_str(raw.get("subtype")),
        "executiveOrderNumber": _clean_str(raw.get("executive_order_number")),
        "publicationDate": _clean_str(raw.get("publication_date")),
        "effectiveOn": _clean_str(raw.get("effective_on")),
        "commentsCloseOn": _clean_str(raw.get("comments_close_on")),
        "agencies": agency_names,
        "agencySlugs": agency_slugs,
        "significant": significant,
        "abstract": _clean_str(raw.get("abstract")),
        "action": _clean_str(raw.get("action")),
        "cfrReferences": cfr_refs,
        "docketIds": docket_ids,
        "citation": _clean_str(raw.get("citation")),
        "htmlUrl": _clean_str(raw.get("html_url")),
        "pdfUrl": _clean_str(raw.get("pdf_url")),
        "bodyHtmlUrl": _clean_str(raw.get("body_html_url")),
        "publicInspectionPdfUrl": _clean_str(raw.get("public_inspection_pdf_url")),
    }


def filter_unseen_documents(
    docs: list[dict[str, Any]],
    seen_numbers: set[str],
    *,
    only_new: bool,
) -> list[dict[str, Any]]:
    """Deduplicate documents within a run and drop previously seen documentNumbers when only_new=True."""
    out: list[dict[str, Any]] = []
    batch_seen: set[str] = set()
    for doc in docs:
        doc_num = str(doc.get("documentNumber") or "").strip()
        if doc_num:
            if doc_num in batch_seen:
                continue
            if only_new and doc_num in seen_numbers:
                continue
            batch_seen.add(doc_num)
        out.append(doc)
    return out


def merge_seen_numbers(
    existing: list[str],
    new_numbers: list[str],
    *,
    max_size: int = 20000,
) -> list[str]:
    """Append newly emitted document numbers without duplicates, keeping the most recent max_size entries."""
    seen = set(existing)
    merged = list(existing)
    for num in new_numbers:
        clean = str(num or "").strip()
        if clean and clean not in seen:
            seen.add(clean)
            merged.append(clean)
    return merged[-max_size:]
