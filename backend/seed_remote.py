#!/usr/bin/env python3
"""
Seed the live Render backend via HTTP POST.

Usage:
    python seed_remote.py
    python seed_remote.py --force   # deletes all existing predictions first
"""
import argparse
import sys
from datetime import datetime, timedelta, date
import urllib.request
import urllib.error
import json

BASE_URL = "https://calibration-tool-y1wy.onrender.com"

RESOLVED = [
    ("A manned mission to Mars will launch before end of 2024",             "Science",  0.05, "2024-12-31", False),
    ("An AGI breakthrough will be publicly announced in 2024",              "Tech",     0.12, "2024-12-31", False),
    ("A major US bank will face insolvency in 2024",                        "Finance",  0.20, "2024-12-31", False),
    ("Apple will release a foldable iPhone before end of 2024",             "Tech",     0.25, "2024-12-31", False),
    ("The underdog team will win their division championship",               "Sports",   0.32, "2024-06-30", True ),
    ("CRISPR gene editing will be approved to treat a second human disease", "Science",  0.38, "2024-12-31", False),
    ("Rust will overtake Go in Stack Overflow language rankings",            "Tech",     0.42, "2024-09-30", False),
    ("Meta will ship consumer AR glasses in 2024",                          "Tech",     0.45, "2024-12-31", True ),
    ("An mRNA flu vaccine will be approved by the FDA in 2024",             "Health",   0.42, "2024-12-31", False),
    ("Bitcoin will trade above $100k before end of 2024",                   "Finance",  0.55, "2024-12-31", True ),
    ("US GDP growth will exceed 2.5% in 2024",                              "Finance",  0.50, "2024-12-31", True ),
    ("The defending champion will fail to reach the final",                 "Sports",   0.52, "2024-08-31", False),
    ("Average US life expectancy will recover to pre-COVID levels",         "Health",   0.58, "2024-12-31", False),
    ("US inflation will fall below 3% in 2024",                             "Finance",  0.65, "2024-12-31", True ),
    ("Gold will hit $2,500 per ounce in 2024",                              "Finance",  0.60, "2024-12-31", True ),
    ("A world record will be broken at the 2024 Paris Olympics",            "Sports",   0.65, "2024-09-30", False),
    ("A new Alzheimer's treatment will receive FDA approval in 2024",       "Health",   0.60, "2024-12-31", False),
    ("S&P 500 will close 2024 above 5,000",                                 "Finance",  0.70, "2024-12-31", True ),
    ("OpenAI will release GPT-5 in 2024",                                   "Tech",     0.75, "2024-12-31", False),
    ("Argentina will win Copa América 2024",                                "Sports",   0.72, "2024-07-31", True ),
    ("The heavy favourite will be upset before the semi-finals",            "Sports",   0.75, "2024-08-31", True ),
    ("GLP-1 drugs will show cardiovascular benefits in clinical trials",    "Health",   0.75, "2024-12-31", True ),
    ("A nuclear fusion reactor will achieve net energy gain in 2024",       "Science",  0.70, "2024-12-31", False),
    ("US Federal Reserve will cut interest rates at least once in 2024",    "Finance",  0.85, "2024-12-31", True ),
    ("The EU AI Act will be formally enacted in 2024",                      "Tech",     0.80, "2024-12-31", True ),
    ("A major sports franchise will be sold for a record price in 2024",    "Sports",   0.80, "2024-12-31", False),
    ("COVID hospitalizations will remain below 2022 levels in 2024",        "Health",   0.88, "2024-12-31", True ),
    ("SpaceX Starship will successfully reach orbit in 2024",               "Science",  0.82, "2024-12-31", True ),
    ("VS Code will remain the most-used editor in 2024",                    "Tech",     0.88, "2024-12-31", True ),
    ("Python will remain the #1 data-science language in 2024",             "Tech",     0.90, "2024-12-31", True ),
]

PENDING = [
    ("AI will reliably pass the bar exam by end of 2025",                        "Tech",     0.78, "2025-12-31"),
    ("Electric vehicles will outsell petrol cars in Europe by 2025",             "Tech",     0.62, "2025-12-31"),
    ("Fed funds rate will fall below 3.5% by end of 2025",                      "Finance",  0.55, "2025-12-31"),
    ("A new antibiotic class targeting resistant bacteria will be approved",     "Health",   0.35, "2025-12-31"),
]


def post(path, body):
    data = json.dumps(body).encode()
    req = urllib.request.Request(
        f"{BASE_URL}{path}",
        data=data,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req) as r:
        return json.loads(r.read())


def delete(path):
    req = urllib.request.Request(f"{BASE_URL}{path}", method="DELETE")
    try:
        urllib.request.urlopen(req)
    except urllib.error.HTTPError as e:
        if e.code != 204:
            raise


def get(path):
    with urllib.request.urlopen(f"{BASE_URL}{path}") as r:
        return json.loads(r.read())


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--force", action="store_true",
                        help="Delete all existing predictions before seeding.")
    args = parser.parse_args()

    print(f"Connecting to {BASE_URL} ...")
    existing = get("/predictions")
    print(f"Found {len(existing)} existing prediction(s).")

    if existing and not args.force:
        print("Pass --force to wipe and re-seed.")
        sys.exit(0)

    if args.force and existing:
        for p in existing:
            delete(f"/predictions/{p['id']}")
        print(f"Deleted {len(existing)} prediction(s).")

    base_created  = datetime(2024, 1, 10)
    base_resolved = datetime(2024, 12, 15)

    print("Seeding resolved predictions...")
    for i, (stmt, cat, conf, deadline, outcome) in enumerate(RESOLVED):
        p = post("/predictions", {
            "statement": stmt,
            "category": cat,
            "confidence": conf,
            "deadline": deadline,
        })
        # resolve it
        req = urllib.request.Request(
            f"{BASE_URL}/predictions/{p['id']}/resolve",
            data=json.dumps({"outcome": outcome}).encode(),
            headers={"Content-Type": "application/json"},
            method="PATCH",
        )
        urllib.request.urlopen(req)
        print(f"  [{i+1:02d}/{len(RESOLVED)}] {stmt[:60]}")

    print("Seeding pending predictions...")
    for stmt, cat, conf, deadline in PENDING:
        post("/predictions", {
            "statement": stmt,
            "category": cat,
            "confidence": conf,
            "deadline": deadline,
        })
        print(f"  (pending) {stmt[:60]}")

    print(f"\nDone. Seeded {len(RESOLVED)} resolved + {len(PENDING)} pending.")


if __name__ == "__main__":
    main()
