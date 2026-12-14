import datetime as dt

import httpx

from src.parser import (
    API_URL,
    REQUEST_FIELDS,
    build_query_params,
    filter_unseen_documents,
    format_cfr_reference,
    merge_seen_numbers,
    normalize_agencies,
    normalize_agency_slug,
    normalize_doc_types,
    normalize_document,
    normalize_presidential_doc_types,
)

SAMPLE_FINAL_RULE = {
    "document_number": "2026-25387",
    "title": "Streamlining Mortgage Servicing for Borrowers Experiencing Payment Difficulties; Regulation X",
    "type": "Rule",
    "subtype": None,
    "executive_order_number": None,
    "publication_date": "2026-12-14",
    "effective_on": "2027-03-01",
    "comments_close_on": None,
    "agencies": [
        {
            "raw_name": "CONSUMER FINANCIAL PROTECTION BUREAU",
            "name": "Consumer Financial Protection Bureau",
            "slug": "consumer-financial-protection-bureau",
        },
        {
            "raw_name": "DEPARTMENT OF THE TREASURY",
            "name": None,
            "slug": "treasury-department",
        },
        {
            "raw_name": "CONSUMER FINANCIAL PROTECTION BUREAU",
            "name": "Consumer Financial Protection Bureau",
            "slug": "consumer-financial-protection-bureau",
        },
    ],
    "significant": True,
    "abstract": "The CFPB is amending Regulation X to streamline loss mitigation review.",
    "action": "Final rule.",
    "cfr_references": [
        {"title": 12, "part": "1024", "chapter": None},
        {"title": 12, "part": None, "chapter": "X"},
        {"title": 12, "part": "1024", "chapter": None},
    ],
    "docket_ids": ["Docket No. CFPB-2024-0024", "Docket No. CFPB-2024-0024"],
    "citation": "91 FR 82558",
    "html_url": "https://www.federalregister.gov/documents/2026/12/14/2026-25387/streamlining",
    "pdf_url": "https://www.govinfo.gov/content/pkg/FR-2026-12-14/pdf/2026-25387.pdf",
    "body_html_url": "https://www.federalregister.gov/documents/full_text/html/2026/12/14/2026-25387.html",
    "public_inspection_pdf_url": None,
}

SAMPLE_EXECUTIVE_ORDER = {
    "document_number": "2026-25444",
    "title": "Providing an Order of Succession Within the Department of Justice",
    "type": "Presidential Document",
    "subtype": "Executive Order",
    "executive_order_number": "14441",
    "publication_date": "2026-12-14",
    "effective_on": None,
    "comments_close_on": None,
    "agencies": [
        {
            "raw_name": "EXECUTIVE OFFICE OF THE PRESIDENT",
            "name": "Executive Office of the President",
            "slug": "executive-office-of-the-president",
        }
    ],
    "significant": None,
    "abstract": None,
    "action": None,
    "cfr_references": [],
    "docket_ids": [],
    "citation": "91 FR 82639",
    "html_url": "https://www.federalregister.gov/documents/2026/12/14/2026-25444/order-of-succession",
    "pdf_url": "https://www.govinfo.gov/content/pkg/FR-2026-12-14/pdf/2026-25444.pdf",
    "body_html_url": "https://www.federalregister.gov/documents/full_text/html/2026/12/14/2026-25444.html",
    "public_inspection_pdf_url": "https://public-inspection.federalregister.gov/2026-25444.pdf",
}


def test_query_param_construction_and_normalizers():
    assert normalize_doc_types(None) == ["RULE", "PRORULE", "PRESDOCU"]
    assert normalize_doc_types(["rule", "Proposed Rule", "NOTICE", "bogus", "RULE"]) == [
        "RULE",
        "PRORULE",
        "NOTICE",
    ]
    assert normalize_presidential_doc_types(["Executive Order", "proclamation", "invalid", "executive-order"]) == [
        "executive_order",
        "proclamation",
    ]

    assert normalize_agency_slug("SEC") == "securities-and-exchange-commission"
    assert normalize_agency_slug("department-of-defense") == "defense-department"
    assert normalize_agency_slug("Department of the Treasury") == "treasury-department"
    assert normalize_agency_slug("food-and-drug-administration") == "food-and-drug-administration"
    assert normalize_agencies(["SEC", "securities-and-exchange-commission", "department-of-defense"]) == [
        "securities-and-exchange-commission",
        "defense-department",
    ]

    params = build_query_params(
        query="artificial intelligence",
        document_types=["RULE", "PRESDOCU"],
        presidential_doc_types=["executive_order"],
        agencies=["SEC", "department-of-defense"],
        significant_only=True,
        days_back=30,
        page=2,
        per_page=50,
        today=dt.date(2026, 12, 14),
    )

    assert ("per_page", "50") in params
    assert ("page", "2") in params
    assert ("order", "newest") in params
    assert ("conditions[publication_date][gte]", "2026-11-14") in params
    assert ("conditions[term]", "artificial intelligence") in params
    assert ("conditions[type][]", "RULE") in params
    assert ("conditions[type][]", "PRESDOCU") in params
    assert ("conditions[presidential_document_type][]", "executive_order") in params
    assert ("conditions[agencies][]", "securities-and-exchange-commission") in params
    assert ("conditions[agencies][]", "defense-department") in params
    assert ("conditions[significant]", "1") in params
    requested_fields = [v for k, v in params if k == "fields[]"]
    assert requested_fields == list(REQUEST_FIELDS)


def test_document_normalization_rule_and_eo():
    rule = normalize_document(SAMPLE_FINAL_RULE)
    assert rule["documentNumber"] == "2026-25387"
    assert rule["type"] == "Rule"
    assert rule["subtype"] is None
    assert rule["executiveOrderNumber"] is None
    assert rule["publicationDate"] == "2026-12-14"
    assert rule["effectiveOn"] == "2027-03-01"
    assert rule["commentsCloseOn"] is None
    assert rule["agencies"] == ["Consumer Financial Protection Bureau", "DEPARTMENT OF THE TREASURY"]
    assert rule["agencySlugs"] == ["consumer-financial-protection-bureau", "treasury-department"]
    assert rule["significant"] is True
    assert rule["cfrReferences"] == ["12 CFR 1024", "12 CFR Ch. X"]
    assert rule["docketIds"] == ["Docket No. CFPB-2024-0024"]
    assert rule["citation"] == "91 FR 82558"
    assert rule["action"] == "Final rule."
    assert rule["htmlUrl"].startswith("https://www.federalregister.gov/documents/")
    assert rule["pdfUrl"].endswith(".pdf")

    eo = normalize_document(SAMPLE_EXECUTIVE_ORDER)
    assert eo["documentNumber"] == "2026-25444"
    assert eo["type"] == "Presidential Document"
    assert eo["subtype"] == "Executive Order"
    assert eo["executiveOrderNumber"] == "14441"
    assert eo["significant"] is None
    assert eo["agencies"] == ["Executive Office of the President"]
    assert eo["agencySlugs"] == ["executive-office-of-the-president"]
    assert eo["cfrReferences"] == []
    assert eo["publicInspectionPdfUrl"].endswith("2026-25444.pdf")

    assert format_cfr_reference({"title": 17, "part": "240"}) == "17 CFR 240"
    assert format_cfr_reference({"title": 17}) == "17 CFR"
    assert format_cfr_reference("40 CFR 60") == "40 CFR 60"
    assert format_cfr_reference({}) is None


def test_only_new_deduplication_and_seen_merge():
    docs = [
        {"documentNumber": "2026-00001", "title": "First"},
        {"documentNumber": "2026-00002", "title": "Second"},
        {"documentNumber": "2026-00002", "title": "Second duplicate"},
        {"documentNumber": "2026-00003", "title": "Third"},
    ]

    all_deduped = filter_unseen_documents(docs, {"2026-00001"}, only_new=False)
    assert [d["documentNumber"] for d in all_deduped] == ["2026-00001", "2026-00002", "2026-00003"]

    only_fresh = filter_unseen_documents(docs, {"2026-00001"}, only_new=True)
    assert [d["documentNumber"] for d in only_fresh] == ["2026-00002", "2026-00003"]

    merged = merge_seen_numbers(["2026-00001", "2026-00002"], ["2026-00002", "2026-00003", "2026-00004"], max_size=3)
    assert merged == ["2026-00002", "2026-00003", "2026-00004"]


def test_live_federal_register_api_smoke():
    params = build_query_params(
        document_types=["PRESDOCU", "RULE"],
        days_back=30,
        page=1,
        per_page=10,
    )
    with httpx.Client(headers={"User-Agent": "VImplement/1.0 (victor.berg@vimplement.com)"}, timeout=25.0) as client:
        r = client.get(API_URL, params=params)
        r.raise_for_status()
        payload = r.json()

    results = payload.get("results") or []
    assert len(results) >= 5
    normalized = [normalize_document(item) for item in results]
    expected_keys = {
        "documentNumber",
        "title",
        "type",
        "subtype",
        "executiveOrderNumber",
        "publicationDate",
        "effectiveOn",
        "commentsCloseOn",
        "agencies",
        "agencySlugs",
        "significant",
        "abstract",
        "action",
        "cfrReferences",
        "docketIds",
        "citation",
        "htmlUrl",
        "pdfUrl",
        "bodyHtmlUrl",
        "publicInspectionPdfUrl",
    }
    first = normalized[0]
    assert set(first.keys()) == expected_keys
    assert first["documentNumber"]
    assert first["title"]
    assert first["publicationDate"]
    assert first["type"] in ("Rule", "Presidential Document")
    assert first["htmlUrl"].startswith("https://www.federalregister.gov/")
    assert isinstance(first["agencies"], list) and len(first["agencies"]) >= 1
    assert isinstance(first["agencySlugs"], list)
