"""
Import real, attributed reference articles from a CSV.

    python -m backend.scripts.import_references my_references.csv

CSV columns: source_name, article_title, article_url, publication_date (YYYY-MM-DD, may be blank),
article_content, source_category. Only add records you can attribute - never invent URLs/dates.
"""
import csv
import sys
from datetime import date

from backend.database.db import SessionLocal, init_db
from backend.models.orm import ReferenceSource


def main(path):
    init_db()
    n = 0
    with SessionLocal() as db, open(path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            if not row.get("source_name") or not row.get("article_content"):
                continue
            pub = date.fromisoformat(row["publication_date"]) if row.get("publication_date") else None
            db.add(ReferenceSource(source_name=row["source_name"], article_title=row.get("article_title", ""),
                                   article_url=row.get("article_url") or None, publication_date=pub,
                                   article_content=row["article_content"],
                                   source_category=row.get("source_category") or "General", is_sample=0))
            n += 1
        db.commit()
    print(f"Imported {n} reference records.")


if __name__ == "__main__":
    main(sys.argv[1])
