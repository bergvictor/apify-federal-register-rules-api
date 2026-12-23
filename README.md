# US Federal Register Rules & Executive Orders API

[![Watch 60s Live Demo on YouTube](https://img.youtube.com/vi/NbVoSzd7xgM/maxresdefault.jpg)](https://youtu.be/NbVoSzd7xgM)
> **Watch the live walkthrough:** [US Federal Register Rules & Executive Orders API ($5/1k | n8n + MCP Demo)](https://youtu.be/NbVoSzd7xgM)

Fast, zero-proxy **US Federal Register API & scraper** — pull Presidential Executive Orders, Final Rules, Proposed Rules, Agency Notices, CFR citations, docket IDs, effective dates, public comment deadlines, and economically significant rule flags straight from the official US Government Federal Register REST API at **`$2.50 / 1,000` documents** (`$0.0025/document` on Free; down to **`$1.50 / 1,000`** on Gold — up to 40% off, `$0.00005` start, `$0/mo` minimum).

> **Try free & compare before you automate:**
> - **Free Live Browser Checker (zero signup):** [Free US Federal Register Rules & Executive Orders Lookup](https://vimplement-tools.pages.dev/federal-register/)
> - **Technical Guide & Comparisons:** [US Federal Register API Python Tutorial (Executive Orders & EO 12866 Alerts)](https://vimplement-tools.pages.dev/guides/federal-register-api-python-executive-orders-alerts/) · [Compliance & RegTech API Suite](https://vimplement-tools.pages.dev/compliance-sanctions-regtech-api/) · [GovCon & Public Tenders API Suite](https://vimplement-tools.pages.dev/govcon-tenders-api/)
> - **Ecosystem & Setup:** [22 Free Tools](https://vimplement-tools.pages.dev) · [22 MIT n8n Workflows](https://vimplement-tools.pages.dev/n8n-templates/) · [22 Live APIs](https://apify.com/vimplement) · [Async Done-For-You 48h Setup (`$299` flat)](https://vimplement-tools.pages.dev/dfy-setup/?preset=govcon)

## Why Use This API vs FiscalNote, LexisNexis & PoliticoPro

| Feature | This Actor (`vimplement`) | FiscalNote / LexisNexis | PoliticoPro | DIY Federal Register Polling |
| --- | --- | --- | --- | --- |
| **Pricing** | **`$2.50 / 1,000` documents** (`$0.0025/doc`; Gold **`$1.50/1k`**, `$0.00005` start, `$0/mo`) | `$300–$1,500+/mo` annual contract | `$500+/mo` enterprise seat | Engineering & hosting time |
| **Data Source** | **Official `federalregister.gov/api/v1`** | Federal Register + curated | Curated policy feed | Federal Register |
| **Proxies / API Keys** | **None required** | Enterprise license | Enterprise license | Custom script required |
| **EO 12866 Significant Filter** | **Built-in (`significantOnly`)** | Yes | Yes | Manual query params |
| **Agency Alias Normalization** | **Auto-normalizes `SEC`, `FDA`, `DOD`, `department-of-defense`** | UI dropdown | UI dropdown | Strict slugs (HTTP 400 on typos) |
| **Delta Deduplication (`onlyNew`)** | **Built-in KV store (`seen_document_numbers`, dupes free)** | Email alerts only | Email alerts only | DIY database |
| **MCP + n8n Native** | **Yes** (Official MCP Registry + MIT n8n workflows) | Custom webhook | No native MCP | Custom HTTP glue |

## 10-Second Claude Code / Cursor MCP Setup

Add this to Claude Desktop, Claude Code, Cursor, VS Code, or Windsurf (or generate multi-Actor configs at **[vimplement-tools.pages.dev/mcp-server/](https://vimplement-tools.pages.dev/mcp-server/)**):

```json
{
  "mcpServers": {
    "federal-register": {
      "type": "http",
      "url": "https://mcp.apify.com/?actors=vimplement/federal-register-rules-executive-orders-api",
      "headers": {
        "Authorization": "Bearer YOUR_APIFY_TOKEN"
      }
    }
  }
}
```

- **n8n Synchronous Endpoint:** `POST https://api.apify.com/v2/acts/vimplement~federal-register-rules-executive-orders-api/run-sync-get-dataset-items`
- **Optional Done-For-You 48h Async RegTech Pipeline (`$299` flat):** [Request an async Executive Order & Final Rule alert setup wired into Slack, Teams, or n8n](https://vimplement-tools.pages.dev/dfy-setup/?preset=govcon) — `$0` retainer, no calls required.

## What This Actor Extracts

- **Official Zero-Proxy Pipeline:** Queries `https://www.federalregister.gov/api/v1/documents.json` with explicit analyst `fields[]` so every document includes `effectiveOn`, `commentsCloseOn`, `significant`, `executiveOrderNumber`, `cfrReferences`, `docketIds`, `citation`, and full-text HTML/PDF links in a single paginated pass.
- **Presidential Executive Orders & Proclamations:** Filter `documentTypes: ["PRESDOCU"]` and optional `presidentialDocTypes` (`executive_order`, `proclamation`, `memorandum`, `determination`, `notice`, `presidential_order`) with structured `executiveOrderNumber` extraction.
- **Economically Significant Rules (`significantOnly`):** One toggle isolates Executive Order 12866 significant rules — the highest-impact regulatory changes moving markets, healthcare, fintech, energy, and defense.
- **Smart Agency Filtering:** Filter by official slugs (`securities-and-exchange-commission`, `food-and-drug-administration`, `environmental-protection-agency`, `federal-trade-commission`, `defense-department`) or shorthand (`SEC`, `FDA`, `EPA`, `FTC`, `DOD`, `department-of-defense`) — automatically normalized to valid Federal Register slugs.
- **Cross-Run Deduplication (`onlyNew`):** Stores seen `documentNumber` IDs in an Apify named Key-Value Store (`seen_document_numbers`) so daily or hourly n8n schedules emit **only newly published rules and executive orders**.

## Transparent Pay-Per-Event Pricing

- **Actor start (`apify-actor-start`):** `$0.00005` per run (per GB memory, min 1 event)
- **Per extracted document (`document`):** previously seen documents skipped by `onlyNew` are free, with automatic Apify tier discounts up to **40% off**

| Apify Plan Tier | Per Document (`document`) | Per 1,000 Documents | Volume Discount |
| --- | --- | --- | --- |
| **FREE** | `$0.0025` | **`$2.50`** | Standard |
| **BRONZE** | `$0.0021` | **`$2.10`** | 16% off |
| **SILVER** | `$0.00175` | **`$1.75`** | 30% off |
| **GOLD / PLATINUM / DIAMOND** | `$0.0015` | **`$1.50`** | **40% off** |

> **Cost example:** Extracting `1,000` US Federal Register Executive Orders, Final Rules & Notices costs **`$2.50`** on Free (or **`$1.50`** on Gold) + `$0.00005` start — vs `$300–$1,500+/mo` on FiscalNote or LexisNexis.

## Example Input

```json
{
  "query": "",
  "documentTypes": [
    "RULE",
    "PRORULE",
    "PRESDOCU"
  ],
  "presidentialDocTypes": [],
  "agencies": [],
  "significantOnly": false,
  "daysBack": 30,
  "onlyNew": false,
  "maxDocuments": 50
}
```

## Example Output Item

```json
{
  "documentNumber": "2026-25387",
  "title": "Streamlining Mortgage Servicing for Borrowers Experiencing Payment Difficulties; Regulation X",
  "type": "Rule",
  "subtype": null,
  "executiveOrderNumber": null,
  "publicationDate": "2026-12-14",
  "effectiveOn": "2027-03-01",
  "commentsCloseOn": null,
  "agencies": [
    "Consumer Financial Protection Bureau"
  ],
  "agencySlugs": [
    "consumer-financial-protection-bureau"
  ],
  "significant": true,
  "abstract": "The Consumer Financial Protection Bureau (Bureau or CFPB) is amending Regulation X to streamline the loss mitigation review process.",
  "action": "Final rule.",
  "cfrReferences": [
    "12 CFR 1024"
  ],
  "docketIds": [
    "Docket No. CFPB-2024-0024"
  ],
  "citation": "91 FR 82558",
  "htmlUrl": "https://www.federalregister.gov/documents/2026/12/14/2026-25387/streamlining-mortgage-servicing-for-borrowers-experiencing-payment-difficulties-regulation-x",
  "pdfUrl": "https://www.govinfo.gov/content/pkg/FR-2026-12-14/pdf/2026-25387.pdf",
  "bodyHtmlUrl": "https://www.federalregister.gov/documents/full_text/html/2026/12/14/2026-25387.html",
  "publicInspectionPdfUrl": null
}
```

## Quickstart: Python

```python
from apify_client import ApifyClient

client = ApifyClient("YOUR_APIFY_TOKEN")
run = client.actor("vimplement/federal-register-rules-executive-orders-api").call(
    run_input={
        "documentTypes": ["RULE", "PRESDOCU"],
        "significantOnly": True,
        "daysBack": 30,
        "maxDocuments": 25,
    }
)
for doc in client.dataset(run["defaultDatasetId"]).iterate_items():
    eo = f" [EO {doc['executiveOrderNumber']}]" if doc["executiveOrderNumber"] else ""
    print(f"{doc['publicationDate']} | {doc['type']}{eo} | {doc['title']} ({doc['htmlUrl']})")
```

## Quickstart: n8n Daily Regulatory Alerts

1. Add the **Apify -> Run Actor and Get Dataset Items** node (or `POST https://api.apify.com/v2/acts/vimplement~federal-register-rules-executive-orders-api/run-sync-get-dataset-items?token=YOUR_TOKEN`).
2. Set `onlyNew: true`, `daysBack: 7`, and your target `agencies` (e.g. `["SEC", "FDA", "FTC"]`) or `query` (e.g. `"artificial intelligence"`, `"tariffs"`).
3. Route newly published Executive Orders, Final Rules, and open comment deadlines straight to Slack, Microsoft Teams, email digests, Notion, or your compliance database.

---

## Official Global MCP Registry & Interactive Setup Hubs

Connect this Actor alongside all **22 Live APIs** in seconds:

- **Official Global MCP Registry (`v1.22.0`):** [`io.github.bergvictor/vimplement-mcp-toolkit`](https://registry.modelcontextprotocol.io/v0/servers?search=vimplement) — live listing in the official Model Context Protocol Registry.
- **Interactive MCP Config Generator:** [vimplement-tools.pages.dev/mcp-server/](https://vimplement-tools.pages.dev/mcp-server/) — 1-click copy configs for Claude Desktop, Claude Code, Cursor, VS Code, Windsurf, and n8n.
- **22 Free MIT n8n Workflows:** [vimplement-tools.pages.dev/n8n-templates/](https://vimplement-tools.pages.dev/n8n-templates/) — 1-click copy or download ready-to-import JSON templates (also on [GitHub](https://github.com/bergvictor/vimplement-mcp-toolkit)).
- **Python Technical Guide:** [US Federal Register API Python Tutorial (Executive Orders & EO 12866 Alerts)](https://vimplement-tools.pages.dev/guides/federal-register-api-python-executive-orders-alerts/) — agency filtering, comment-deadline tracking & automated alert pipelines.
- **22 Free Live Browser Tools:** [vimplement-tools.pages.dev](https://vimplement-tools.pages.dev) — instant no-signup lookups right in your browser, including our [US Federal Register Live Checker](https://vimplement-tools.pages.dev/federal-register/).
- **22 Live Zero-Proxy Apify APIs:** [apify.com/vimplement](https://apify.com/vimplement) — SEC Form 13F Hedge Fund Holdings (`$3/1k`), SEC Form 4 Insider Trades (`$3.50/1k`), SEC Form 8-K Material Events (`$3/1k`), SEC Form D Startup Funding (`$4/1k`), USASpending (`$3/1k`), SAM.gov (`$3/1k`), ClinicalTrials.gov (`$2.50/1k`), OpenFDA (`$2.50/1k`), and more.
- **Optional Done-For-You 48h Async Pipeline Setup (`$299` flat):** [Request an async Federal Register compliance monitor or executive-order alert setup](https://vimplement-tools.pages.dev/dfy-setup/?preset=govcon) — delivered async in 48 hours, fixed price, no calls or retainers.
