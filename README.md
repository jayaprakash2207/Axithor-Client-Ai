# Axithor Client AI — Lead Generator

> **Automatically find local businesses with no website — your next clients, delivered as a CSV.**

[![Python](https://img.shields.io/badge/Python-3.9%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://python.org)
[![Google Places](https://img.shields.io/badge/Google%20Places%20API-powered-4285F4?style=for-the-badge&logo=google-maps&logoColor=white)](https://developers.google.com/maps/documentation/places/web-service)
[![License](https://img.shields.io/badge/License-MIT-green?style=for-the-badge)](LICENSE)

---

## What It Does

Axithor Client AI scans Google Maps for local businesses — clinics, salons, gyms, restaurants, and more — and filters out every business that **already has a website**. What's left is a clean, actionable list of potential clients who need one.

```
Search Area  →  Google Places API  →  Filter (no website)  →  leads.csv
```

Each lead includes the business **name**, **phone number**, **address**, and **rating** — everything you need to reach out and close the deal.

---

## Features

- **Hyper-local targeting** — search by GPS coordinates and radius (in meters)
- **Smart type aliases** — use plain English: `clinic`, `salon`, `gym`, `spa`, `restaurant`, `cafe`
- **Pagination support** — automatically fetches all result pages, not just the first 20
- **Rating filter** — optionally only keep lower-rated businesses (higher conversion potential)
- **Clean CSV export** — ready to import into any CRM or spreadsheet tool
- **Resilient** — skips individual API errors without stopping the whole run

---

## Prerequisites

- Python **3.9+**
- A **Google Places API key** with the following APIs enabled:
  - Places API (Nearby Search)
  - Places API (Place Details)

---

## Installation

```bash
# 1. Clone the repo
git clone https://github.com/jayaprakash2207/Axithor-Client-Ai.git
cd Axithor-Client-Ai

# 2. Install dependencies
pip install -r requirements.txt

# 3. Set your API key
# Windows (PowerShell)
$env:GOOGLE_PLACES_API_KEY = "your_api_key_here"

# macOS / Linux
export GOOGLE_PLACES_API_KEY="your_api_key_here"
```

---

## Usage

```bash
python lead_generator.py --lat <LATITUDE> --lng <LONGITUDE> --type <BUSINESS_TYPE> --radius <METERS>
```

### Arguments

| Argument | Required | Description |
|---|---|---|
| `--lat` | Yes | Latitude of the search center |
| `--lng` | Yes | Longitude of the search center |
| `--type` | Yes | Business type (`clinic`, `salon`, `gym`, `restaurant`, `cafe`, `spa`, …) |
| `--radius` | Yes | Search radius in meters (max 50000) |
| `--output` | No | Output CSV filename (default: `leads.csv`) |
| `--filter-rating-below` | No | Only include leads with rating below this value |

### Examples

**Find unwebsited clinics within 5 km of Salem, Tamil Nadu:**
```bash
python lead_generator.py --lat 11.6643 --lng 78.1460 --type clinic --radius 5000
```

**Find salons within 10 km, output to a custom file:**
```bash
python lead_generator.py --lat 13.0827 --lng 80.2707 --type salon --radius 10000 --output salon_leads.csv
```

**Target gyms with a rating below 4.0 (easier to pitch):**
```bash
python lead_generator.py --lat 12.9716 --lng 77.5946 --type gym --radius 8000 --filter-rating-below 4.0
```

---

## Output

The script generates a CSV file with the following columns:

| Column | Description |
|---|---|
| `name` | Business name |
| `phone` | Phone number |
| `address` | Full formatted address |
| `rating` | Google rating (e.g. `3.8`) |
| `website_status` | Always `No Website` — confirmed missing |

**Sample output (`leads.csv`):**
```
name,phone,address,rating,website_status
Sri Lakshmi Clinic,+91 98765 43210,"12, Anna Salai, Salem, Tamil Nadu 636001",3.8,No Website
Wellness Touch Spa,+91 91234 56789,"45, Periyar Nagar, Salem, Tamil Nadu 636004",4.1,No Website
```

---

## Project Structure

```
Axithor-Client-Ai/
├── lead_generator.py   # Main script
├── requirements.txt    # Python dependencies
├── .gitignore
└── README.md
```

---

## Built By

**Axithor** — We build AI tools that help agencies find and win clients faster.

---

*Star the repo if this saved you hours of manual prospecting.*
