#!/usr/bin/env python3
"""
A/B: weather signals under legacy filters vs current runtime_config.json.
Does not write scan_decisions (memory=None) and skips snapshot file writes.
"""
from __future__ import annotations

import logging
import os
import sys
from unittest.mock import patch

from dotenv import load_dotenv

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
SCAN_DIR = os.path.join(REPO, "skills", "market_scanner")
sys.path.insert(0, SCAN_DIR)
os.chdir(SCAN_DIR)

load_dotenv(os.path.join(REPO, ".env"))

from runtime_config import effective_weather  # noqa: E402
import weather_scanner as ws  # noqa: E402
from market_scanner import get_poly_client  # noqa: E402


def _key(s) -> tuple:
    return (s.market_id, s.market_question[:80], round(float(s.noaa_prob), 4), round(float(s.edge), 4))


def _summarize(signals):
    return [
        {
            "market_id": s.market_id,
            "q": s.market_question[:72],
            "edge_pct": round(float(s.edge) * 100, 2),
            "noaa_pct": round(float(s.noaa_prob) * 100, 2),
            "mkt_pct": round(float(s.market_price) * 100, 2),
            "bet": round(float(s.bet_size), 2),
        }
        for s in signals
    ]


def main() -> None:
    logging.basicConfig(level=logging.WARNING)

    ew_live = effective_weather()
    ew_legacy = {
        **ew_live,
        "min_volume": 10.0,
        "max_hours_to_resolution": 72.0,
    }

    poly = get_poly_client()

    noop_snap = lambda *a, **k: None  # noqa: E731

    with patch.object(ws, "record_forecast_snapshot", noop_snap):
        with patch("weather_scanner.effective_weather", lambda: ew_legacy):
            sig_legacy = ws.scan_weather_markets_advanced(
                poly, None, 1000.0, scan_ts=None, memory=None
            )
        with patch("weather_scanner.effective_weather", lambda: ew_live):
            sig_live = ws.scan_weather_markets_advanced(
                poly, None, 1000.0, scan_ts=None, memory=None
            )

    k_legacy = {_key(s) for s in sig_legacy}
    k_live = {_key(s) for s in sig_live}

    only_legacy = k_legacy - k_live
    only_live = k_live - k_legacy

    print("=== Weather signal A/B (legacy vs live runtime_config) ===")
    print(f"legacy filters: min_volume={ew_legacy['min_volume']}, max_hours={ew_legacy['max_hours_to_resolution']}")
    print(f"live filters:   min_volume={ew_live['min_volume']}, max_hours={ew_live['max_hours_to_resolution']}")
    print()
    print(f"count legacy: {len(sig_legacy)}")
    print(f"count live:   {len(sig_live)}")
    print(f"only in legacy (dropped by stricter liquidity / narrower window): {len(only_legacy)}")
    print(f"only in live   (new with wider window / volume ok): {len(only_live)}")
    print()

    if only_legacy:
        print("--- Only legacy (sample up to 8) ---")
        for row in _summarize([s for s in sig_legacy if _key(s) in only_legacy])[:8]:
            print(row)
        print()

    if only_live:
        print("--- Only live (sample up to 8) ---")
        for row in _summarize([s for s in sig_live if _key(s) in only_live])[:8]:
            print(row)


if __name__ == "__main__":
    main()
