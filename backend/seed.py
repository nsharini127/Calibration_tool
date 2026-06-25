#!/usr/bin/env python3
"""
Seed the Calibration Journal database with demo predictions.

Run from the /backend directory:
    python seed.py           # no-op if predictions already exist
    python seed.py --force   # wipes existing data and re-seeds
"""
import argparse
import sys
from collections import Counter
from datetime import date, datetime, timedelta

from sqlmodel import Session, select

from database import create_db_and_tables, engine
from models import Prediction

# ── Resolved predictions ──────────────────────────────────────────────────────
# Columns: (statement, category, confidence, deadline, outcome)
#
# Designed to produce an interesting reliability diagram:
#   - Bins 0.00-0.50: broadly well-calibrated or only slightly off
#   - Bins 0.60-0.80: overconfident zone (the most common real-world pattern)
#   - Bins 0.80-0.95: well-calibrated again
# Overall the dataset reads as "overconfident" (+5 pp), which is realistic.

RESOLVED = [
    # ── Very low confidence — well-calibrated near zero ──────────────────────
    ("A manned mission to Mars will launch before end of 2024",             "Science",  0.05, "2024-12-31", False),
    ("An AGI breakthrough will be publicly announced in 2024",              "Tech",     0.12, "2024-12-31", False),
    # ── Low confidence (0.20-0.40) ───────────────────────────────────────────
    ("A major US bank will face insolvency in 2024",                        "Finance",  0.20, "2024-12-31", False),
    ("Apple will release a foldable iPhone before end of 2024",             "Tech",     0.25, "2024-12-31", False),
    ("The underdog team will win their division championship",               "Sports",   0.32, "2024-06-30", True ),
    ("CRISPR gene editing will be approved to treat a second human disease", "Science",  0.38, "2024-12-31", False),
    # ── Mid confidence (0.40-0.60) ───────────────────────────────────────────
    ("Rust will overtake Go in Stack Overflow language rankings",            "Tech",     0.42, "2024-09-30", False),
    ("Meta will ship consumer AR glasses in 2024",                          "Tech",     0.45, "2024-12-31", True ),
    ("An mRNA flu vaccine will be approved by the FDA in 2024",             "Health",   0.42, "2024-12-31", False),
    ("Bitcoin will trade above $100k before end of 2024",                   "Finance",  0.55, "2024-12-31", True ),
    ("US GDP growth will exceed 2.5% in 2024",                              "Finance",  0.50, "2024-12-31", True ),
    ("The defending champion will fail to reach the final",                 "Sports",   0.52, "2024-08-31", False),
    ("Average US life expectancy will recover to pre-COVID levels",         "Health",   0.58, "2024-12-31", False),
    # ── Mid-high confidence (0.60-0.80) — the overconfident zone ─────────────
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
    # ── High confidence (0.80-0.95) — well-calibrated ────────────────────────
    ("US Federal Reserve will cut interest rates at least once in 2024",    "Finance",  0.85, "2024-12-31", True ),
    ("The EU AI Act will be formally enacted in 2024",                      "Tech",     0.80, "2024-12-31", True ),
    ("A major sports franchise will be sold for a record price in 2024",    "Sports",   0.80, "2024-12-31", False),
    ("COVID hospitalizations will remain below 2022 levels in 2024",        "Health",   0.88, "2024-12-31", True ),
    ("SpaceX Starship will successfully reach orbit in 2024",               "Science",  0.82, "2024-12-31", True ),
    ("VS Code will remain the most-used editor in 2024",                    "Tech",     0.88, "2024-12-31", True ),
    ("Python will remain the #1 data-science language in 2024",             "Tech",     0.90, "2024-12-31", True ),
]

# ── Pending predictions ───────────────────────────────────────────────────────
# (statement, category, confidence, deadline)
PENDING = [
    ("AI will reliably pass the bar exam by end of 2025",                        "Tech",     0.78, "2025-12-31"),
    ("Electric vehicles will outsell petrol cars in Europe by 2025",             "Tech",     0.62, "2025-12-31"),
    ("Fed funds rate will fall below 3.5% by end of 2025",                      "Finance",  0.55, "2025-12-31"),
    ("A new antibiotic class targeting resistant bacteria will be approved",     "Health",   0.35, "2025-12-31"),
]


def main() -> None:
    parser = argparse.ArgumentParser(description="Seed the Calibration Journal database.")
    parser.add_argument("--force", action="store_true",
                        help="Wipe existing predictions before seeding.")
    args = parser.parse_args()

    create_db_and_tables()

    with Session(engine) as session:
        existing = list(session.exec(select(Prediction)).all())

        if existing and not args.force:
            print(f"Database already has {len(existing)} prediction(s). "
                  f"Pass --force to wipe and re-seed.")
            sys.exit(0)

        if args.force and existing:
            for p in existing:
                session.delete(p)
            session.commit()
            print(f"Cleared {len(existing)} existing prediction(s).")

        # Spread timestamps across 2024 for realism
        base_created  = datetime(2024, 1, 10)
        base_resolved = datetime(2024, 12, 15)

        for i, (stmt, cat, conf, deadline_str, outcome) in enumerate(RESOLVED):
            session.add(Prediction(
                statement=stmt,
                category=cat,
                confidence=conf,
                deadline=date.fromisoformat(deadline_str),
                created_at=base_created + timedelta(days=i * 4),
                status="resolved",
                outcome=outcome,
                resolved_at=base_resolved + timedelta(hours=i * 6),
            ))

        base_pending = datetime(2025, 1, 5)
        for i, (stmt, cat, conf, deadline_str) in enumerate(PENDING):
            session.add(Prediction(
                statement=stmt,
                category=cat,
                confidence=conf,
                deadline=date.fromisoformat(deadline_str),
                created_at=base_pending + timedelta(days=i * 7),
                status="pending",
            ))

        session.commit()

    # ── Summary ───────────────────────────────────────────────────────────────
    truths    = [r[4] for r in RESOLVED]
    confs     = [r[2] for r in RESOLVED]
    n         = len(truths)
    mean_acc  = sum(truths) / n
    mean_conf = sum(confs) / n
    brier     = sum((p - o) ** 2 for p, o in zip(confs, truths)) / n
    bss       = 1 - brier / 0.25
    oc        = (mean_conf - mean_acc) * 100

    print(f"Seeded {n} resolved + {len(PENDING)} pending = {n + len(PENDING)} predictions.")
    print()
    print("Category breakdown:")
    for cat, count in sorted(Counter(r[1] for r in RESOLVED).items()):
        print(f"  {cat:10s} {count}")
    print()
    print("Expected dashboard metrics:")
    print(f"  Accuracy    : {mean_acc:.1%}")
    print(f"  Brier score : {brier:.3f}  (baseline 0.250)")
    print(f"  Skill score : {bss:+.1%}")
    print(f"  Overconf.   : {oc:+.1f} pp  ({'overconfident' if oc > 5 else 'underconfident' if oc < -5 else 'well-calibrated'})")


if __name__ == "__main__":
    main()
