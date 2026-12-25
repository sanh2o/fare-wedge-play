"""SEC EDGAR 10-K XBRL companyfacts parser for UBER (CIK 0001543151) and LYFT (CIK 0001759509).

Disclaimer — YMMV (Your Mileage May Vary): Trip-wedge distributions and spatial dispatch equilibria model aggregate statistical patterns from official public NYC TLC trip records and SEC filings, not individual driver earnings, rider quotes, or legal/financial advice. Real-world ride-hail fares and payouts vary widely by exact minute, traffic, multi-app incentives, tips, vehicle costs, and street conditions — YMMV. Independent computational economics and market-design research; zero private user data.
"""
from __future__ import annotations

from datetime import date
import json
from pathlib import Path
from typing import Any

import pandas as pd

TARGETS: tuple[tuple[str, str], ...] = (
    ("UBER", "0001543151"),
    ("LYFT", "0001759509"),
)

METRIC_TAG_PRIORITIES: dict[str, tuple[str, ...]] = {
    "revenue_usd": (
        "RevenueFromContractWithCustomerExcludingAssessedTax",
        "Revenues",
        "SalesRevenueNet",
    ),
    "cost_of_revenue_usd": (
        "CostOfRevenue",
        "CostOfGoodsAndServicesSold",
        "CostOfGoodsAndServiceExcludingDepreciationDepletionAndAmortization",
    ),
    "sales_marketing_usd": (
        "SellingAndMarketingExpense",
        "MarketingAndAdvertisingExpense",
        "SellingGeneralAndAdministrativeExpense",
    ),
    "rd_usd": (
        "ResearchAndDevelopmentExpense",
        "ResearchAndDevelopmentExpenseExcludingAcquiredInProcessCost",
    ),
    "ga_usd": (
        "GeneralAndAdministrativeExpense",
    ),
    "operating_income_usd": (
        "OperatingIncomeLoss",
    ),
    "net_income_usd": (
        "NetIncomeLoss",
        "ProfitLoss",
    ),
}

FISCAL_YEARS = tuple(range(2019, 2026))


def _duration_days(start_s: str | None, end_s: str | None) -> int | None:
    if not start_s or not end_s:
        return None
    try:
        d0 = date.fromisoformat(start_s)
        d1 = date.fromisoformat(end_s)
        return (d1 - d0).days
    except ValueError:
        return None


def _pick_annual_series(us_gaap: dict[str, Any], tags: tuple[str, ...], years: tuple[int, ...]) -> dict[int, dict[str, Any]]:
    """Return latest-filed 10-K/10-K/A annual USD fact per fiscal year across priority tags."""
    selected: dict[int, dict[str, Any]] = {}
    for priority_idx, tag in enumerate(tags):
        node = us_gaap.get(tag)
        if not isinstance(node, dict):
            continue
        usd_entries = node.get("units", {}).get("USD", [])
        for entry in usd_entries:
            form = str(entry.get("form", ""))
            if form not in ("10-K", "10-K/A"):
                continue
            dur = _duration_days(entry.get("start"), entry.get("end"))
            if dur is None or not (350 <= dur <= 380):
                continue
            end_s = str(entry.get("end", ""))
            if len(end_s) < 4:
                continue
            fy = int(end_s[:4])
            if fy not in years:
                continue
            val = entry.get("val")
            if val is None:
                continue
            filed = str(entry.get("filed", ""))
            accn = str(entry.get("accn", ""))
            cand = {
                "val": float(val),
                "tag": tag,
                "form": form,
                "filed": filed,
                "accn": accn,
                "start": entry.get("start"),
                "end": end_s,
                "priority_idx": priority_idx,
            }
            cur = selected.get(fy)
            if cur is None:
                selected[fy] = cand
            else:
                # Prefer highest-priority tag; within the same tag prefer latest filed accession.
                if (priority_idx < cur["priority_idx"]) or (
                    priority_idx == cur["priority_idx"] and (filed, accn) > (cur["filed"], cur["accn"])
                ):
                    selected[fy] = cand
    return selected


def parse_companyfacts_file(ticker: str, cik: str, path: Path, years: tuple[int, ...] = FISCAL_YEARS) -> list[dict[str, Any]]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    us_gaap = payload.get("facts", {}).get("us-gaap", {})
    entity_name = str(payload.get("entityName", ticker))

    extracted = {
        metric: _pick_annual_series(us_gaap, tags, years)
        for metric, tags in METRIC_TAG_PRIORITIES.items()
    }

    rows: list[dict[str, Any]] = []
    for fy in years:
        row: dict[str, Any] = {
            "ticker": ticker,
            "cik": cik,
            "entity_name": entity_name,
            "fiscal_year": fy,
        }
        tags_used: dict[str, str] = {}
        accns_used: set[str] = set()
        for metric in METRIC_TAG_PRIORITIES:
            hit = extracted[metric].get(fy)
            if hit is not None:
                row[metric] = hit["val"]
                tags_used[metric] = hit["tag"]
                accns_used.add(hit["accn"])
                if "primary_filed_date" not in row or hit["filed"] > row["primary_filed_date"]:
                    row["primary_filed_date"] = hit["filed"]
                    row["primary_accn"] = hit["accn"]
            else:
                row[metric] = None
        row.setdefault("primary_filed_date", None)
        row.setdefault("primary_accn", None)
        row["tags_used_json"] = json.dumps(tags_used, sort_keys=True)
        row["n_accessions"] = len(accns_used)

        rev = row["revenue_usd"]
        cor = row["cost_of_revenue_usd"]
        sm = row["sales_marketing_usd"]
        op_inc = row["operating_income_usd"]
        net_inc = row["net_income_usd"]

        if rev and rev > 0:
            row["gross_margin_pct"] = round(100.0 * (rev - cor) / rev, 3) if cor is not None else None
            row["sm_intensity_pct"] = round(100.0 * sm / rev, 3) if sm is not None else None
            row["operating_margin_pct"] = round(100.0 * op_inc / rev, 3) if op_inc is not None else None
            row["net_margin_pct"] = round(100.0 * net_inc / rev, 3) if net_inc is not None else None
        else:
            row["gross_margin_pct"] = None
            row["sm_intensity_pct"] = None
            row["operating_margin_pct"] = None
            row["net_margin_pct"] = None
        rows.append(row)
    return rows


def build_sec_financials(sec_raw_dir: Path, out_parquet: Path, out_json: Path) -> pd.DataFrame:
    all_rows: list[dict[str, Any]] = []
    for ticker, cik in TARGETS:
        fp = sec_raw_dir / f"sec_{ticker.lower()}_companyfacts.json"
        all_rows.extend(parse_companyfacts_file(ticker, cik, fp))
    df = pd.DataFrame(all_rows).sort_values(["ticker", "fiscal_year"]).reset_index(drop=True)
    df.to_parquet(out_parquet, index=False)
    out_json.write_text(json.dumps(df.to_dict(orient="records"), indent=2) + "\n", encoding="utf-8")
    return df
