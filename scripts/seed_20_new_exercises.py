"""Seed 20 new cognitive and mental exercises into self_manage database with dynamic domain resolution."""
import sys
from pathlib import Path

# Add project root to sys.path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app_old.db.engine import SessionLocal
from app_old.db.models import Exercise, Domain

new_exercises = [
    # --- 10 Cognitive Exercises ---
    {
        "slug": "reverse-stroop",
        "kind": "cognitive",
        "domain_slug": "attention_focus",
        "label": "סטרופ הפוך (Reverse Stroop Drill)",
        "minutes_default": 2,
        "notes": "אימון שליטה מעכבת (אינהיביציה) וקשב סלקטיבי.",
        "how_to": ["הבט במילים של צבעים הכתובות בדיו שונה", "אמור בקול אך ורק את צבע הדיו", "אל תקרא את המילה הכתובה", "בצע ברצף 60 שניות"],
        "measurement": "דיוק / מספר מילים נכונות",
        "score_type": "1-5",
        "score_prompt": "עד כמה הצלחת לעצור את הדחף לקרוא את המילה?",
        "difficulty_level": 2,
        "is_active": True,
    },
    {
        "slug": "kims-visual-memory",
        "kind": "cognitive",
        "domain_slug": "working_memory",
        "label": "זיכרון צילום מרחבי (Kim's Memory Game)",
        "minutes_default": 3,
        "notes": "אימון זיכרון עבודה חזותי-מרחבי.",
        "how_to": ["הבט ב-8–10 חפצים על השולחן במשך 30 שניות", "כסה את החפצים במגבת", "רשום או אמור בעל-פה את כל החפצים ומיקומם המדויק"],
        "measurement": "מספר פריטים שנזכרו נכון",
        "score_type": "1-5",
        "score_prompt": "כמה פריטים ומיקומים זכרת בהצלחה?",
        "difficulty_level": 2,
        "is_active": True,
    },
    {
        "slug": "word-chain-last-letter",
        "kind": "cognitive",
        "domain_slug": "language",
        "label": "שרשרת מילים לפי אות סופית (Word Chain)",
        "minutes_default": 2,
        "notes": "זריזות מילולית ושליפה מהירה מהזיכרון.",
        "how_to": ["אמור מילה ראשונה", "המילה הבאה חייבת להתחיל באות הסופית של המילה שקדמה לה", "המשך ברצף ללא הפסקה במשך 90 שניות", "הימנע מחזרות"],
        "measurement": "מספר מילים רצופות ללא עצירה",
        "score_type": "1-5",
        "score_prompt": "כמה מילים הצלחת לחבר ברצף חלק?",
        "difficulty_level": 1,
        "is_active": True,
    },
    {
        "slug": "dual-task-beat-tap",
        "kind": "cognitive",
        "domain_slug": "attention_focus",
        "label": "חלוקת קשב וקצב (Dual-Task Beat & Tap)",
        "minutes_default": 3,
        "notes": "פיצול קשב ובקרה ביצועית.",
        "how_to": ["תופף מקצב קבוע באצבע על השולחן", "האזן לקטע דיבור או פודקאסט", "עצור את התיפוף לשנייה אחת בכל פעם שנאמר מספר או מילת מפתח מוגדרת"],
        "measurement": "שמירה על קצב רציף ותגובה מדויקת למילות מפתח",
        "score_type": "1-5",
        "score_prompt": "עד כמה המקצב נשאר יציב תוך כדי הקשבה?",
        "difficulty_level": 2,
        "is_active": True,
    },
    {
        "slug": "chunking-memory-12",
        "kind": "cognitive",
        "domain_slug": "working_memory",
        "label": "שינון מספרים בצ'אנקים (Chunking Memory 12)",
        "minutes_default": 3,
        "notes": "הגדלת קיבולת זיכרון העבודה בעזרת קיבוץ משמעותי.",
        "how_to": ["קרא רצף של 12 ספרות אקראיות", "חלק את הרצף ל-3 או 4 קבוצות בעלות משמעות אסוציאטיבית", "חזור על הרצף המלא בעל פה"],
        "measurement": "שחזור מדויק של הרצף",
        "score_type": "1-5",
        "score_prompt": "כמה ספרות זכרת בסדר הנכון?",
        "difficulty_level": 2,
        "is_active": True,
    },
    {
        "slug": "reverse-day-chronology",
        "kind": "cognitive",
        "domain_slug": "learning_ltm",
        "label": "שחזור יום לאחור (Reverse Day Chronology)",
        "minutes_default": 3,
        "notes": "אימון שליפה סדרתית מודעת מזיכרון אירועי (Episodic Memory).",
        "how_to": ["עצום עיניים ושחזר מהסוף להתחלה את 8 הפעולות האחרונות שעשית היום", "פרט שעה ומיקום לכל פעולה", "שמור על סדר כרונולוגי הפוך מדויק"],
        "measurement": "דיוק סדרתי ופירוט",
        "score_type": "1-5",
        "score_prompt": "כמה פעולות הצלחת לשחזר בסדר הפוך מדויק?",
        "difficulty_level": 2,
        "is_active": True,
    },
    {
        "slug": "visual-speed-scan",
        "kind": "cognitive",
        "domain_slug": "attention_focus",
        "label": "סריקת אותיות מהירה (Visual Speed Scan)",
        "minutes_default": 2,
        "notes": "סריקה ויזואלית מהירה ומיקוד במטרה.",
        "how_to": ["בחר אות מסוימת (למשל האות ש')", "סרוק טקסט מודפס במשך 60 שניות", "ספור וסמן כמה שיותר מופעים של האות מבלי לקרוא את הטקסט"],
        "measurement": "מספר אותיות שנמצאו",
        "score_type": "1-5",
        "score_prompt": "כמה אותיות איתרת ב-60 שניות?",
        "difficulty_level": 1,
        "is_active": True,
    },
    {
        "slug": "mental-math-chain",
        "kind": "cognitive",
        "domain_slug": "working_memory",
        "label": "חישוב שרשרת בעל-פה (Mental Math Chain)",
        "minutes_default": 3,
        "notes": "אימון זיכרון עבודה נומרי ובקרה.",
        "how_to": ["התחל מהמספר 100", "החסר 7, הוסף 12, חלק ב-3, הכפל ב-2", "בצע את החישובים ברצף בראש ללא דף ועט"],
        "measurement": "הגעה לתוצאה הנכונה",
        "score_type": "1-5",
        "score_prompt": "האם הצלחת לשמור על השרשרת ללא איבוד שלבים?",
        "difficulty_level": 2,
        "is_active": True,
    },
    {
        "slug": "semantic-pairing",
        "kind": "cognitive",
        "domain_slug": "creativity_imagery",
        "label": "איתור קווי דמיון לא שגרתיים (Semantic Pairing)",
        "minutes_default": 3,
        "notes": "חשיבה מופשטת וגמישות תפיסתית.",
        "how_to": ["קח שני מושגים רחוקים (למשל מטוס ועץ)", "מצא 3 נקודות דמיון עמוקות ולא טריוויאליות ביניהם", "הסבר את ההיגיון מאחורי כל נקודה"],
        "measurement": "מקוריות ועומק קווי הדמיון",
        "score_type": "1-5",
        "score_prompt": "עד כמה קווי הדמיון היו יצירתיים ועמוקים?",
        "difficulty_level": 2,
        "is_active": True,
    },
    {
        "slug": "triple-solution-problem",
        "kind": "cognitive",
        "domain_slug": "executive_function",
        "label": "ניתוח בעיה ב-3 חלופות (Triple Solution)",
        "minutes_default": 4,
        "notes": "פונקציות ניהוליות ופתרון בעיות שיטתי.",
        "how_to": ["הגדר אתגר או משימה מהיום", "חשוב על 3 דרכי פתרון שונות לחלוטין (אינטואיטיבי, יצירתי, מינימליסטי)", "בחר את החלופה המנצחת"],
        "measurement": "איכות והבדלה בין 3 החלופות",
        "score_type": "1-5",
        "score_prompt": "עד כמה הפתרונות היו מגוונים וישימים?",
        "difficulty_level": 2,
        "is_active": True,
    },

    # --- 10 Mental Exercises ---
    {
        "slug": "sensory-grounding-54321",
        "kind": "mental",
        "domain_slug": "awareness",
        "label": "קרקוע חושי 5-4-3-2-1 (Sensory Grounding)",
        "minutes_default": 3,
        "notes": "יציאה מידית מהצפה ומחשבות טורדניות אל הכאן והעכשיו.",
        "how_to": ["זהה 5 דברים שאתה רואה בעיניים", "זהה 4 דברים שאתה נוגע בהם פיזית", "זהה 3 צלילים שאתה שומע", "זהה 2 ריחות", "זהה טעם אחד בפה"],
        "measurement": "הורדת רמת המתח הסובייקטיבית",
        "score_type": "1-5",
        "score_prompt": "כמה רגוע ומקורקע אתה מרגיש בסיום?",
        "difficulty_level": 1,
        "is_active": True,
    },
    {
        "slug": "relaxing-breath-478",
        "kind": "mental",
        "domain_slug": "breathing",
        "label": "נשימת 4-7-8 להרגעה עמוקה (Relaxing 4-7-8 Breath)",
        "minutes_default": 3,
        "notes": "הפעלת המערכת הפארא-סימפתטית והורדת דופק.",
        "how_to": ["שאף שקט דרך האף ל-4 שניות", "החזק אוויר ל-7 שניות", "נשוף לאט דרך הפה ל-8 שניות", "חזור 4 פעמים ברציפות"],
        "measurement": "האטת קצב הנשימה והדופק",
        "score_type": "1-5",
        "score_prompt": "מידת ההרפיה הגופנית שהושגה",
        "difficulty_level": 1,
        "is_active": True,
    },
    {
        "slug": "micro-pmr-tension-release",
        "kind": "mental",
        "domain_slug": "stress_regulation",
        "label": "שחרור שרירים מתקדם מהיר (Micro PMR)",
        "minutes_default": 2,
        "notes": "פריקת מתח שרירי פסיכוסומטי שנאגר בגוף.",
        "how_to": ["כווץ בחוזקה את כפות הידיים והכתפיים ל-5 שניות", "שחרר בבת אחת את כל המתח עם נשיפה ארוכה", "הרם את הכתפיים לכיוון האוזניים ושמוט אותן מטה", "שים לב להבדל בתחושה"],
        "measurement": "הקלה מיידית בשכמות ובלסת",
        "score_type": "1-5",
        "score_prompt": "כמה מתח שוחרר מהשרירים?",
        "difficulty_level": 1,
        "is_active": True,
    },
    {
        "slug": "sensory-tactile-anchor",
        "kind": "mental",
        "domain_slug": "awareness",
        "label": "אחיזת עוגן חושי (Sensory Anchor)",
        "minutes_default": 2,
        "notes": "החזרת יציבות ובלימת סערה רגשית בעזרת גירוי מישושי.",
        "how_to": ["אחוז חפץ פיזי קטן ומוכר ביד (עט מתכת, אבן חלקה)", "התמקד בטמפרטורה, במשקל ובמרקם שלו במשך 60 שניות", "נשום לאט תוך כדי מגע בחפץ"],
        "measurement": "מיקוד המחשבה במגע הפיזי",
        "score_type": "1-5",
        "score_prompt": "כמה המגע עזר לייצב את הקשב?",
        "difficulty_level": 1,
        "is_active": True,
    },
    {
        "slug": "cognitive-thought-catch",
        "kind": "mental",
        "domain_slug": "cognitive_reframe",
        "label": "לכידת עיוות חשיבה (Cognitive Thought Catch)",
        "minutes_default": 3,
        "notes": "בלימת מחשבות אוטומטיות שליליות ותרגומן לעובדות (CBT).",
        "how_to": ["תפוס את המחשבה המתסכלת הראשונה שעלתה", "זהה את העיוות (הכללת יתר, קטסטרופיזציה, קריאת מחשבות)", "נסח משפט חלופי מדויק ועובדתי שסוגר את הסיפור בקור רוח"],
        "measurement": "מעבר ממחשבה אימפולסיבית למחשבה עובדתית",
        "score_type": "1-5",
        "score_prompt": "מידת השליטה והרוגע שהמשפט החדש העניק לך",
        "difficulty_level": 2,
        "is_active": True,
    },
    {
        "slug": "self-compassion-note",
        "kind": "mental",
        "domain_slug": "self_compassion",
        "label": "מכתב חמלה עצמית ב-3 משפטים (Self-Compassion Note)",
        "minutes_default": 3,
        "notes": "הפחתת ביקורת עצמית והגברת חוסן פנימי מול טעויות.",
        "how_to": ["זהה תסכול או ביקורת שאתה מפנה כלפי עצמך", "כתוב 3 משפטים קצרים בטון שהיית אומר לחבר טוב שמתמודד עם אותו הקושי", "קרא אותם בלב בנחת"],
        "measurement": "הקלה בביקורת העצמית",
        "score_type": "1-5",
        "score_prompt": "כמה חמלה ועידוד הרגשת כלפי עצמך?",
        "difficulty_level": 1,
        "is_active": True,
    },
    {
        "slug": "mountain-stability-meditation",
        "kind": "mental",
        "domain_slug": "calm",
        "label": "מדיטציית ההר הפנימי (Mountain Stability)",
        "minutes_default": 4,
        "notes": "תחושת עוגן ויציבות פנימית מול לחצים ושינויים סביבתיים.",
        "how_to": ["שב זקוף, כתפיים רפויות, כפות רגליים על הרצפה", "דמיין את גופך כהר עתיק ומוצק", "הדאגות והשינויים הם רק עננים ורוחות שחולפים סביבו מבלי להזיז אותו"],
        "measurement": "יציבות פנימית וקרקוע",
        "score_type": "1-5",
        "score_prompt": "עד כמה הרגשת יציב וחסין כהר?",
        "difficulty_level": 2,
        "is_active": True,
    },
    {
        "slug": "digital-stillness-5m",
        "kind": "mental",
        "domain_slug": "stress_regulation",
        "label": "דממת מסכים של 5 דקות (Digital Stillness)",
        "minutes_default": 5,
        "notes": "איפוס עומס קוגניטיבי מגירויים דיגיטליים ודופמין.",
        "how_to": ["כבה את המסך והנח את הטלפון מחוץ לטווח ראייה", "שב 5 דקות שלמות ללא מוזיקה, ללא קריאה וללא מטרה", "אפשר למערכת העצבים להתאפס בשקט"],
        "measurement": "יכולת שהייה בשקט ללא גירוי",
        "score_type": "1-5",
        "score_prompt": "כמה מרענן היה השקט הדיגיטלי?",
        "difficulty_level": 1,
        "is_active": True,
    },
    {
        "slug": "core-value-checkin",
        "kind": "mental",
        "domain_slug": "motivation_activation",
        "label": "חיבור לערך מוביל יומי (Core Value Check-in)",
        "minutes_default": 2,
        "notes": "כיוונון תודעתי ממוקד לפעולה מתוך משמעות.",
        "how_to": ["בחר ערך מוביל אחד להיום (סבלנות, אומץ, שלווה, יסודיות)", "שאל את עצמך: איך הערך הזה ישפיע על המשימה הבאה שלי?", "זכור את הערך בכל החלטה במהלך היום"],
        "measurement": "בהירות ערכית",
        "score_type": "1-5",
        "score_prompt": "כמה הערך מיקד אותך לפעולה?",
        "difficulty_level": 1,
        "is_active": True,
    },
    {
        "slug": "evening-mental-braindump",
        "kind": "mental",
        "domain_slug": "stress_regulation",
        "label": "שחרור מנטלי בסוף יום (Mental Brain Dump)",
        "minutes_default": 4,
        "notes": "ניקוי ראש ממשימות פתוחות לפני שינה.",
        "how_to": ["קח דף נייר ועט", "רשום במהירות את כל הדברים שמעסיקים אותך או שצריך לעשות מחר", "הנח את הדף במגירה ואמור: הכל שמור, אטפל בזה מחר בבוקר"],
        "measurement": "תחושת הקלה וניקיון מנטלי",
        "score_type": "1-5",
        "score_prompt": "כמה הראש שקט ומוכן לשינה?",
        "difficulty_level": 1,
        "is_active": True,
    },
]

def main():
    with SessionLocal() as db:
        domains_by_slug = {d.slug: d.id for d in db.query(Domain).all()}
        added = 0
        updated = 0
        for item in new_exercises:
            item_copy = dict(item)
            domain_slug = item_copy.pop("domain_slug")
            domain_id = domains_by_slug.get(domain_slug)
            if not domain_id:
                print(f"Warning: Domain slug {domain_slug} not found in DB! Skipping {item_copy['slug']}")
                continue
            item_copy["domain_id"] = domain_id

            existing = db.query(Exercise).filter(Exercise.slug == item_copy["slug"]).first()
            if existing:
                for k, v in item_copy.items():
                    setattr(existing, k, v)
                updated += 1
            else:
                ex = Exercise(**item_copy)
                db.add(ex)
                added += 1
        db.commit()
        print(f"Total exercises processed: {len(new_exercises)} (Added: {added}, Updated: {updated})")

if __name__ == "__main__":
    main()
