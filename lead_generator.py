"""Generate business leads from Google Places.

This script uses Nearby Search followed by Place Details to collect lead
information for businesses that do not have a website.

Example:
    python lead_generator.py --lat 11.7362 --lng 78.9640 --type clinic --radius 5000

Required environment variable:
    GOOGLE_PLACES_API_KEY
"""

from __future__ import annotations

import argparse
import csv
import logging
import os
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable

import requests


NEARBY_SEARCH_URL = "https://maps.googleapis.com/maps/api/place/nearbysearch/json"
PLACE_DETAILS_URL = "https://maps.googleapis.com/maps/api/place/details/json"
DEFAULT_OUTPUT_FILE = "leads.csv"
NEXT_PAGE_TOKEN_DELAY_SECONDS = 2.0
REQUEST_TIMEOUT_SECONDS = 20
COMMON_TYPE_ALIASES = {
    "clinic": "doctor",
    "doctors": "doctor",
    "doctor": "doctor",
    "salon": "beauty_salon",
    "beauty salon": "beauty_salon",
    "gym": "gym",
    "fitness": "gym",
    "restaurant": "restaurant",
    "cafe": "cafe",
    "spa": "spa",
}


@dataclass(frozen=True)
class Lead:
    name: str
    phone: str
    address: str
    rating: str
    website_status: str


def configure_logging() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(message)s",
    )


def build_session() -> requests.Session:
    session = requests.Session()
    session.headers.update({"User-Agent": "lead-generator/1.0"})
    return session


def get_api_key() -> str:
    api_key = os.getenv("GOOGLE_PLACES_API_KEY")
    if not api_key:
        raise RuntimeError(
            "Missing GOOGLE_PLACES_API_KEY environment variable. "
            "Set it before running the script."
        )
    return api_key


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Generate business leads using Google Places Nearby Search and Place Details."
    )
    parser.add_argument("--lat", type=float, required=True, help="Latitude for the search center.")
    parser.add_argument("--lng", type=float, required=True, help="Longitude for the search center.")
    parser.add_argument(
        "--type",
        dest="business_type",
        required=True,
        help="Business type to search for, such as clinic, salon, gym, or restaurant.",
    )
    parser.add_argument(
        "--radius",
        type=int,
        required=True,
        help="Search radius in meters.",
    )
    parser.add_argument(
        "--output",
        default=DEFAULT_OUTPUT_FILE,
        help=f"Output CSV file path. Default: {DEFAULT_OUTPUT_FILE}",
    )
    parser.add_argument(
        "--filter-rating-below",
        type=float,
        default=None,
        help="Optionally keep only leads with rating below this threshold.",
    )
    return parser.parse_args()


def nearby_search_page(
    session: requests.Session,
    api_key: str,
    lat: float,
    lng: float,
    business_type: str,
    radius: int,
    page_token: str | None = None,
) -> dict[str, Any]:
    params: dict[str, Any] = {"key": api_key}
    if page_token:
        params["pagetoken"] = page_token
    else:
        resolved_type = COMMON_TYPE_ALIASES.get(business_type.strip().lower(), business_type.strip().lower())
        params.update(
            {
                "location": f"{lat},{lng}",
                "radius": radius,
                "keyword": business_type,
            }
        )
        if resolved_type:
            params["type"] = resolved_type

    response = session.get(NEARBY_SEARCH_URL, params=params, timeout=REQUEST_TIMEOUT_SECONDS)
    response.raise_for_status()
    payload = response.json()
    status = payload.get("status")

    if status not in {"OK", "ZERO_RESULTS", "INVALID_REQUEST"}:
        raise RuntimeError(
            f"Nearby Search failed with status={status}: {payload.get('error_message', 'unknown error')}"
        )

    return payload


def search_places(
    session: requests.Session,
    api_key: str,
    lat: float,
    lng: float,
    business_type: str,
    radius: int,
) -> list[dict[str, Any]]:
    logging.info("Searching places near %s,%s for type '%s' within %s meters", lat, lng, business_type, radius)
    all_results: list[dict[str, Any]] = []
    page_token: str | None = None

    while True:
        if page_token:
            time.sleep(NEXT_PAGE_TOKEN_DELAY_SECONDS)

        payload = nearby_search_page(
            session=session,
            api_key=api_key,
            lat=lat,
            lng=lng,
            business_type=business_type,
            radius=radius,
            page_token=page_token,
        )

        results = payload.get("results", [])
        all_results.extend(results)
        logging.info("Fetched %d places in current page; %d total so far", len(results), len(all_results))

        page_token = payload.get("next_page_token")
        if not page_token:
            break

    return all_results


def get_place_details(
    session: requests.Session,
    api_key: str,
    place_id: str,
) -> dict[str, Any]:
    params = {
        "key": api_key,
        "place_id": place_id,
        "fields": "name,formatted_phone_number,formatted_address,website,rating",
    }
    response = session.get(PLACE_DETAILS_URL, params=params, timeout=REQUEST_TIMEOUT_SECONDS)
    response.raise_for_status()
    payload = response.json()
    status = payload.get("status")

    if status != "OK":
        raise RuntimeError(
            f"Place Details failed for {place_id} with status={status}: {payload.get('error_message', 'unknown error')}"
        )

    return payload.get("result", {})


def normalize_rating(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, (int, float)):
        return f"{value:.1f}" if isinstance(value, float) and not value.is_integer() else str(value)
    return str(value)


def filter_leads(
    places: Iterable[dict[str, Any]],
    session: requests.Session,
    api_key: str,
    rating_below: float | None = None,
) -> list[Lead]:
    leads: list[Lead] = []

    for place in places:
        place_id = place.get("place_id")
        if not place_id:
            logging.debug("Skipping place without place_id: %s", place)
            continue

        try:
            details = get_place_details(session=session, api_key=api_key, place_id=place_id)
        except Exception as exc:  # noqa: BLE001 - keep lead generation resilient to single record failures
            logging.warning("Skipping place_id=%s due to details error: %s", place_id, exc)
            continue

        website = str(details.get("website", "")).strip()
        rating = details.get("rating")

        if website:
            continue

        if rating_below is not None:
            if not isinstance(rating, (int, float)):
                continue
            if rating >= rating_below:
                continue

        lead = Lead(
            name=str(details.get("name", "")).strip(),
            phone=str(details.get("formatted_phone_number", "")).strip(),
            address=str(details.get("formatted_address", "")).strip(),
            rating=normalize_rating(rating),
            website_status="No Website",
        )
        leads.append(lead)

    logging.info("Filtered %d leads that do not have a website", len(leads))
    return leads


def save_to_csv(leads: Iterable[Lead], output_file: str | Path) -> None:
    path = Path(output_file)
    path.parent.mkdir(parents=True, exist_ok=True)

    rows = list(leads)
    with path.open("w", newline="", encoding="utf-8") as csv_file:
        writer = csv.DictWriter(
            csv_file,
            fieldnames=["name", "phone", "address", "rating", "website_status"],
        )
        writer.writeheader()
        for lead in rows:
            writer.writerow(
                {
                    "name": lead.name,
                    "phone": lead.phone,
                    "address": lead.address,
                    "rating": lead.rating,
                    "website_status": lead.website_status,
                }
            )

    logging.info("Saved %d leads to %s", len(rows), path.resolve())


def main() -> int:
    configure_logging()
    args = parse_args()

    try:
        api_key = get_api_key()
        session = build_session()

        places = search_places(
            session=session,
            api_key=api_key,
            lat=args.lat,
            lng=args.lng,
            business_type=args.business_type,
            radius=args.radius,
        )

        if not places:
            logging.info("No places found for the specified search criteria.")
            save_to_csv([], args.output)
            return 0

        leads = filter_leads(
            places=places,
            session=session,
            api_key=api_key,
            rating_below=args.filter_rating_below,
        )
        save_to_csv(leads, args.output)
        return 0
    except Exception as exc:  # noqa: BLE001 - top-level CLI should fail gracefully with a clear message
        logging.error("Lead generation failed: %s", exc)
        return 1


if __name__ == "__main__":
    sys.exit(main())