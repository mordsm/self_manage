from __future__ import annotations

from pathlib import Path
import shutil
import sys

from sqlalchemy import select

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app_old.db.engine import SessionLocal
from app_old.db.models import ContentSource, Domain, Exercise, ExerciseMedia

STATIC_DIR = PROJECT_ROOT / "training_runtime" / "web" / "static" / "img"
UPLOAD_DIR = Path.home() / "AppData" / "Local" / "hermes" / "cache" / "images"
SOURCE_NAME = "User-provided strength infographics"

EXERCISES = [
    {
        "slug": "bird_dog_hold",
        "label": "בירד־דוג עם החזקה",
        "domain": "core_posture",
        "minutes": 4,
        "image_source": "img_8d420bd256af.jpg",
        "image_target": "bird_dog_hold_infographic.jpg",
        "notes": "מטרה: חיזוק שרירי הליבה והגב, שיפור שיווי המשקל והקואורדינציה. בטיחות: שמור על גב ניטרלי ואגן יציב; אם מופיע כאב בגב, הקטן את הטווח או בצע תחילה רק עם היד או הרגל. השאר את העיניים פקוחות לשליטה בטוחה.",
        "how_to": [
            "תנוחת מוצא: עמוד על שש, כפות הידיים מתחת לכתפיים והברכיים מתחת לאגן.",
            "הושט את יד ימין קדימה ואת רגל שמאל לאחור, שמור על גב ניטרלי ואגן יציב והחזק 5 שניות.",
            "חזור באיטיות, הושט את יד שמאל קדימה ואת רגל ימין לאחור והחזק 5 שניות.",
            "חזור 5 פעמים.",
            "התקדמות: בשבוע השלישי הארך כל החזקה ל־10 שניות; בשבוע החמישי הוסף תנועה זעירה ומבוקרת.",
            "תדירות מומלצת: 3–4 פעמים בשבוע, בנשימה רגועה.",
        ],
        "measurement": "השלמת 5 חזרות לכל צד תוך שמירה על אגן יציב.",
        "mistakes": ["סיבוב האגן", "קשת מוגזמת בגב", "עצירת נשימה", "הרמת היד או הרגל מעבר לטווח נשלט"],
    },
    {
        "slug": "chair_squat_controlled",
        "label": "סקוואט לכיסא",
        "domain": "strength",
        "minutes": 3,
        "image_source": "img_c4404a9aaf83.jpg",
        "image_target": "chair_squat_controlled_infographic.jpg",
        "notes": "מטרה: חיזוק הירכיים והישבן ושיפור היכולת להתיישב ולקום. בטיחות: השתמש בכיסא יציב, שמור את כפות הרגליים יציבות ואת הברכיים בכיוון האצבעות, ועבוד בטווח שאינו מכאיב.",
        "how_to": [
            "תנוחת מוצא: עמוד מול כיסא יציב כשהכיסא מאחוריך, רגליים ברוחב האגן וידיים מושטות קדימה.",
            "העבר את הישבן לאחור, רד בשליטה במשך 3 שניות עד נגיעה קלה בכיסא, והתרומם ללא תנופה במשך 2 שניות.",
            "חזור 5 פעמים.",
            "מינון התחלתי: 5–8 חזרות; התקדם בהדרגה ל־15–20 חזרות, 3 פעמים בשבוע.",
            "התקדמות: תחילה כיסא רגיל, בהמשך כיסא מעט נמוך יותר, ולבסוף התנגדות קלה.",
        ],
        "measurement": "מספר חזרות נקיות ללא תנופה וללא כאב.",
        "mistakes": ["קריסה לתוך הכיסא", "ברכיים קורסות פנימה", "עלייה בתנופה", "ניתוק כפות הרגליים מהרצפה"],
    },
    {
        "slug": "standing_heel_raises_controlled",
        "label": "עליות עקב בעמידה",
        "domain": "strength",
        "minutes": 3,
        "image_source": "img_09c2121a0643.jpg",
        "image_target": "standing_heel_raises_controlled_infographic.jpg",
        "notes": "מטרה: חיזוק שרירי השוק והקרסול ושיפור השליטה בשיווי המשקל. בטיחות: עמוד מאחורי כיסא יציב, שמור תמיכה זמינה, מבט קדימה וגוף זקוף; אין צורך להגיע לגובה מרבי על חשבון היציבות.",
        "how_to": [
            "תנוחת מוצא: עמוד מאחורי כיסא יציב ואחוז במשענת לפי הצורך.",
            "הרם את שני העקבים, עלה על כריות כפות הרגליים והחזק 3 שניות.",
            "הורד את העקבים באיטיות ובשליטה במשך 3 שניות.",
            "חזור 10 פעמים.",
            "התקדמות: הגדל בהדרגה עד 25 חזרות; לאחר שליטה טובה הפחת תמיכה ובהמשך נסה רגל אחת עם תמיכה זמינה.",
            "תדירות מומלצת: 3 פעמים בשבוע.",
        ],
        "measurement": "מספר חזרות מבוקרות בלי לאבד שיווי משקל.",
        "mistakes": ["תנועה מהירה", "הישענות כבדה על הכיסא", "נדנוד הגוף", "עלייה גבוהה מדי ללא שליטה"],
    },
    {
        "slug": "seated_leg_raise_resistance",
        "label": "הרמת רגל בישיבה עם התנגדות",
        "domain": "strength",
        "minutes": 4,
        "image_source": "img_07ed7226abdd.jpg",
        "image_target": "seated_leg_raise_resistance_infographic.jpg",
        "notes": "מטרה: חיזוק השריר הארבע־ראשי והשרירים המשתתפים בתנועת הירך, לשיפור הליכה ועלייה במדרגות. בטיחות: שב על כיסא יציב, אל תנעל את הברך בכוח ואל תישען לאחור בתנופה; שמור על נשימה טבעית.",
        "how_to": [
            "תנוחת מוצא: שב זקוף על כיסא יציב כששתי כפות הרגליים על הרצפה.",
            "ישר את רגל ימין לגובה נוח, עצור לרגע והורד באיטיות ובשליטה במשך 5 שניות.",
            "ישר את רגל שמאל לגובה נוח, עצור לרגע והורד באיטיות ובשליטה במשך 5 שניות.",
            "חזור 10 פעמים.",
            "מינון: 10–15 חזרות לכל רגל, 2–3 סטים בהתאם ליכולת, 3 פעמים בשבוע.",
            "התקדמות: התחל ללא משקל; כשהתרגיל קל הוסף גומייה או משקולת קרסול קלה והגדל בהדרגה.",
        ],
        "measurement": "מספר חזרות לכל רגל שבוצעו בגב זקוף ובשליטה.",
        "mistakes": ["הישענות לאחור", "הרמה בתנופה", "נעילת הברך בכוח", "עצירת נשימה"],
    },
    {
        "slug": "wall_pushup_hold",
        "label": "שכיבות סמיכה על קיר עם החזקה",
        "domain": "strength",
        "minutes": 3,
        "image_source": "img_b6264e6defbc.jpg",
        "image_target": "wall_pushup_hold_infographic.jpg",
        "notes": "מטרה: חיזוק החזה, הכתפיים, הזרועות ושרירי הליבה. בטיחות: שמור גוף ישר ובטן אסופה; אם מופיע כאב בכתף, במרפק או בשורש כף היד, עצור והתאם את המרחק והטווח.",
        "how_to": [
            "תנוחת מוצא: עמוד מול קיר במרחק של כזרוע והנח את כפות הידיים בגובה וברוחב הכתפיים.",
            "כופף מרפקים והתקרב לקיר במשך 2 שניות, החזק במצב הכפוף 3 שניות ודחוף חזרה לעמידה במשך 2 שניות.",
            "חזור 5 פעמים.",
            "מינון: התחל ב־5 חזרות והתקדם בהדרגה ל־15, 3 פעמים בשבוע.",
            "התקדמות: התרחק מעט מהקיר כדי להגדיל קושי, כל עוד הגוף נשאר ישר והתנועה נשלטת.",
        ],
        "measurement": "מספר חזרות מבוקרות תוך שמירה על קו גוף ישר.",
        "mistakes": ["שקיעת האגן", "מרפקים נפתחים בחדות", "תנועה מהירה", "התקרבות לקיר מעבר לטווח נוח"],
    },
]


def main() -> int:
    STATIC_DIR.mkdir(parents=True, exist_ok=True)
    for item in EXERCISES:
        source = UPLOAD_DIR / item["image_source"]
        if not source.is_file():
            raise FileNotFoundError(f"Missing uploaded infographic: {source}")
        shutil.copy2(source, STATIC_DIR / item["image_target"])

    with SessionLocal() as db:
        source = db.scalar(select(ContentSource).where(ContentSource.name == SOURCE_NAME))
        if source is None:
            source = ContentSource(
                name=SOURCE_NAME,
                type="user_upload",
                uri="Telegram upload",
                trust_level="trusted",
            )
            db.add(source)
            db.flush()

        domains = {
            domain.slug: domain
            for domain in db.scalars(select(Domain).where(Domain.kind == "physical"))
        }

        for item in EXERCISES:
            domain = domains.get(item["domain"])
            if domain is None:
                raise RuntimeError(f"Missing physical domain: {item['domain']}")

            exercise = db.scalar(
                select(Exercise).where(
                    Exercise.kind == "physical",
                    Exercise.slug == item["slug"],
                )
            )
            if exercise is None:
                exercise = Exercise(
                    kind="physical",
                    slug=item["slug"],
                    label=item["label"],
                    domain_id=domain.id,
                    minutes_default=item["minutes"],
                    source_id=source.id,
                )
                db.add(exercise)
                db.flush()

            exercise.domain_id = domain.id
            exercise.label = item["label"]
            exercise.minutes_default = item["minutes"]
            exercise.notes = item["notes"]
            exercise.how_to = item["how_to"]
            exercise.measurement = item["measurement"]
            exercise.common_mistakes = item["mistakes"]
            exercise.score_type = "count"
            exercise.score_prompt = item["measurement"]
            exercise.difficulty_level = 1
            exercise.is_active = True
            exercise.source_id = source.id

            url = f"/static/img/{item['image_target']}"
            media = db.scalar(
                select(ExerciseMedia).where(
                    ExerciseMedia.exercise_id == exercise.id,
                    ExerciseMedia.url == url,
                )
            )
            if media is None:
                media = ExerciseMedia(exercise_id=exercise.id, url=url)
                db.add(media)
            media.media_type = "image"
            media.title = f"אינפוגרפיקה — {item['label']}"
            media.is_local = True

        db.commit()

        for item in EXERCISES:
            exercise = db.scalar(
                select(Exercise).where(
                    Exercise.kind == "physical",
                    Exercise.slug == item["slug"],
                )
            )
            print(f"{exercise.id}\t{exercise.slug}\t{exercise.label}\tmedia={len(exercise.media_items)}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
