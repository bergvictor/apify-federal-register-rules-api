"""Apify Actor entry point for US Federal Register Rules & Executive Orders API."""
from __future__ import annotations

import asyncio
import datetime as dt
from typing import Any

import httpx
from apify import Actor

from .parser import (
    API_URL,
    DEFAULT_DOC_TYPES,
    build_query_params,
    filter_unseen_documents,
    merge_seen_numbers,
    normalize_agencies,
    normalize_doc_types,
    normalize_document,
    normalize_presidential_doc_types,
)

HEADERS = {
    "User-Agent": "VImplement/1.0 (victor.berg@vimplement.com)",
    "Accept": "application/json",
}
SEEN_STORE_DEFAULT = "federal-register-seen"
SEEN_KEY = "seen_document_numbers"
MAX_SEEN_NUMBERS = 20000
MAX_PAGES = 20


async def _fetch_page(
    client: httpx.AsyncClient,
    params: list[tuple[str, str]],
) -> dict[str, Any] | None:
    for attempt in range(3):
        try:
            r = await client.get(API_URL, params=params, timeout=25.0)
            if r.status_code in (429, 502, 503, 504) and attempt < 2:
                await asyncio.sleep(1.0 * (attempt + 1))
                continue
            if r.status_code != 200:
                Actor.log.warning(f"Federal Register API returned HTTP {r.status_code}: {r.text[:200]}")
                return None
            return r.json()
        except Exception as exc:
            if attempt < 2:
                await asyncio.sleep(1.0 * (attempt + 1))
                continue
            Actor.log.warning(f"Federal Register API fetch error: {exc}")
            return None
    return None


async def main() -> None:
    async with Actor:
        inp = await Actor.get_input() or {}

        query = str(inp.get("query") or "").strip()
        raw_doc_types = inp.get("documentTypes")
        if raw_doc_types is None:
            doc_types = list(DEFAULT_DOC_TYPES)
        else:
            doc_types = normalize_doc_types([str(t) for t in raw_doc_types])
        pres_doc_types = normalize_presidential_doc_types(
            [str(t) for t in (inp.get("presidentialDocTypes") or [])]
        )
        agencies = normalize_agencies([str(a) for a in (inp.get("agencies") or [])])
        significant_only = bool(inp.get("significantOnly", False))
        days_back = max(1, min(365, int(inp.get("daysBack", 30) or 30)))
        only_new = bool(inp.get("onlyNew", False))
        max_documents = max(1, min(1000, int(inp.get("maxDocuments", 50) or 50)))
        state_store_name = str(inp.get("stateStoreName") or SEEN_STORE_DEFAULT).strip() or SEEN_STORE_DEFAULT

        seen_store = None
        seen_list: list[str] = []
        seen_numbers: set[str] = set()
        if only_new:
            seen_store = await Actor.open_key_value_store(name=state_store_name)
            prev = await seen_store.get_value(SEEN_KEY)
            if isinstance(prev, list):
                seen_list = [str(x) for x in prev if str(x).strip()]
                seen_numbers = set(seen_list)

        today = dt.date.today()
        per_page = 100 if only_new else min(100, max_documents)
        pushed_docs: list[dict[str, Any]] = []
        new_doc_numbers: list[str] = []
        run_seen: set[str] = set(seen_numbers) if only_new else set()
        total_available = 0
        pages_fetched = 0
        budget_exhausted = False

        async with httpx.AsyncClient(headers=HEADERS, timeout=25.0) as client:
            for page in range(1, MAX_PAGES + 1):
                if len(pushed_docs) >= max_documents or budget_exhausted:
                    break

                params = build_query_params(
                    query=query,
                    document_types=doc_types,
                    presidential_doc_types=pres_doc_types,
                    agencies=agencies,
                    significant_only=significant_only,
                    days_back=days_back,
                    page=page,
                    per_page=per_page,
                    today=today,
                )
                payload = await _fetch_page(client, params)
                if not payload:
                    break

                pages_fetched += 1
                total_available = int(payload.get("count") or 0)
                total_pages = int(payload.get("total_pages") or 0)
                raw_results = payload.get("results") or []
                if not raw_results:
                    break

                normalized = [normalize_document(item) for item in raw_results if isinstance(item, dict)]
                fresh = filter_unseen_documents(normalized, run_seen, only_new=True)

                for doc in fresh:
                    if len(pushed_docs) >= max_documents:
                        break
                    await Actor.push_data(doc)
                    pushed_docs.append(doc)
                    doc_num = doc.get("documentNumber") or ""
                    if doc_num:
                        run_seen.add(doc_num)
                        new_doc_numbers.append(doc_num)
                    try:
                        charge_res = await Actor.charge("document", count=1)
                        if getattr(charge_res, "event_charge_limit_reached", False):
                            budget_exhausted = True
                            break
                    except Exception:
                        pass

                if total_pages and page >= total_pages:
                    break
                if len(raw_results) < per_page:
                    break

        if only_new and seen_store is not None and new_doc_numbers:
            updated = merge_seen_numbers(seen_list, new_doc_numbers, max_size=MAX_SEEN_NUMBERS)
            await seen_store.set_value(SEEN_KEY, updated)

        by_type: dict[str, int] = {}
        for doc in pushed_docs:
            dtype = doc.get("type") or "Unknown"
            by_type[dtype] = by_type.get(dtype, 0) + 1

        await Actor.set_value(
            "OUTPUT",
            {
                "ok": len(pushed_docs),
                "total": len(pushed_docs),
                "totalAvailable": total_available,
                "pagesFetched": pages_fetched,
                "byType": by_type,
                "significantCount": sum(1 for d in pushed_docs if d.get("significant") is True),
                "executiveOrdersCount": sum(1 for d in pushed_docs if d.get("executiveOrderNumber")),
                "filters": {
                    "query": query or None,
                    "documentTypes": doc_types,
                    "presidentialDocTypes": pres_doc_types,
                    "agencies": agencies,
                    "significantOnly": significant_only,
                    "daysBack": days_back,
                    "onlyNew": only_new,
                    "maxDocuments": max_documents,
                },
            },
        )
