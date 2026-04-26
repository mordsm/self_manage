import csv
import json
from pathlib import Path
from app_old.db.engine import SessionLocal
from app_old.db.models import Exercise, Domain
from sqlalchemy import select

CSV_PATH = Path("exercises_fixed.csv")

def parse_list_cell(s: str):
    s = (s or "").strip()
    if not s:
        return []
    # allow JSON list or newline separated
    if s.startswith("["):
        return json.loads(s)
    return [x.strip() for x in s.split("\\n") if x.strip()]

def main():
    with SessionLocal() as db, CSV_PATH.open("r", encoding="utf-8-sig", newline="") as f:
        r = csv.DictReader(f)
        updated = 0

        for row in r:
            if str(row.get("apply", "")).strip() not in ("1", "true", "TRUE", "yes", "YES"):
                continue

            ex_id = int(row["id"])
            ex = db.get(Exercise, ex_id)
            if not ex:
                print("missing id:", ex_id)
                continue

            # update only if column exists in CSV and not empty
            def set_if(col, attr, conv=lambda x: x):
                if col in row and row[col] is not None:
                    val = str(row[col]).strip()
                    if val == "":
                        return
                    setattr(ex, attr, conv(val))

            set_if("label", "label")
            set_if("minutes_default", "minutes_default", lambda v: int(v))
            set_if("difficulty_level", "difficulty_level", lambda v: int(v))
            set_if("notes", "notes")
            set_if("measurement", "measurement")
            set_if("score_type", "score_type")
            set_if("score_prompt", "score_prompt")
            set_if("is_active", "is_active", lambda v: v.lower() in ("1","true","yes"))

            if "how_to" in row and hasattr(ex, "how_to"):
                ex.how_to = parse_list_cell(row["how_to"])
            if "common_mistakes" in row and hasattr(ex, "common_mistakes"):
                ex.common_mistakes = parse_list_cell(row["common_mistakes"])

            updated += 1

        db.commit()
        print("updated:", updated)

if __name__ == "__main__":
    main()
