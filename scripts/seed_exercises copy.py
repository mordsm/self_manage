# db/seed/exercises_seed.py
# A single source of truth for seeding exercises into DB.

# Domain definitions used by exercises (auto-created if missing)
DOMAINS_SEED = [
    # mental
    {"kind": "mental", "slug": "breathing", "label": "Breathing"},
    {"kind": "mental", "slug": "calm", "label": "Calm / Regulation"},
    {"kind": "mental", "slug": "awareness", "label": "Awareness"},
    # physical
    {"kind": "physical", "slug": "mobility", "label": "Mobility"},
    {"kind": "physical", "slug": "strength", "label": "Strength (light)"},
    {"kind": "physical", "slug": "cardio", "label": "Cardio (light)"},
    {"kind": "physical", "slug": "recovery", "label": "Recovery"},
    # cognitive
    {"kind": "cognitive", "slug": "attention", "label": "Attention"},
    {"kind": "cognitive", "slug": "memory", "label": "Memory"},
    {"kind": "cognitive", "slug": "flexibility", "label": "Cognitive Flexibility"},
]

def ex(kind, domain, slug, label, minutes, difficulty, notes, how_to, measurement=None, common_mistakes=None, tags=None):
    return {
        "kind": kind,
        "domain": domain,
        "slug": slug,
        "label": label,
        "minutes_default": minutes,
        "difficulty_level": difficulty,            # 1 easy, 2 medium, 3 hard
        "notes": notes,
        "how_to": how_to,
        "measurement": measurement,
        "common_mistakes": common_mistakes or [],
        "tags": tags or [],                  # simple list[str]
    }

EXERCISES_SEED = [
    # -----------------------------
    # MENTAL (Breathing/Calm) ~20
    # -----------------------------
    ex("mental","breathing","box-breathing-4-4-4-4","Box breathing 4-4-4-4",3,1,
       "וויסות מערכת העצבים בעזרת קצב נשימה קבוע.",
       ["שאיפה 4 שניות","החזק 4 שניות","נשיפה 4 שניות","החזק 4 שניות","חזור 4–6 מחזורים"],
       "Calmness 1–5",
       ["לנשום מהר מדי","לכפות נשימה חזקה"], ["breath","calm"]),

    ex("mental","breathing","extended-exhale-4-6","Extended exhale (4–6)",4,1,
       "נשיפה ארוכה מורידה עוררות.",
       ["שאיפה 4 שניות","נשיפה 6 שניות","חזור 10–12 פעמים"],
       "Calmness 1–5",
       ["החזקת אוויר בכוח","שאיפה קצרה מדי"], ["breath","calm"]),

    ex("mental","breathing","physiological-sigh","Physiological sigh",2,1,
       "שתי שאיפות קצרות ונשיפה ארוכה – מהר ומרגיע.",
       ["שאיפה קצרה","עוד שאיפה קצרה להשלמה","נשיפה ארוכה איטית","חזור 5–8 פעמים"],
       "Tension 1–5",
       ["לבצע מהר מדי","נשיפה קצרה"], ["breath","reset"]),

    ex("mental","breathing","breath-counting-1-10","Breath counting 1–10",4,2,
       "מיקוד קשב בנשימה עם ספירה.",
       ["ספר 1 בנשיפה הראשונה","המשך עד 10","אם טעית – חזור ל-1","משך 4 דקות"],
       "Focus 1–5",
       ["להילחץ מטעויות","לספור מהר מדי"], ["breath","focus"]),

    ex("mental","breathing","nasal-only-5","Nasal-only breathing (5 min)",5,2,
       "נשימה דרך האף בלבד בזמן מנוחה/הליכה איטית.",
       ["בדוק שהפה סגור","שאיפה רגועה דרך האף","נשיפה רגועה דרך האף","אם קשה – האט"],
       "Ease 1–5",
       ["לעבור לפה מיד","קצב מהיר מדי"], ["breath","walk"]),

    ex("mental","awareness","body-scan-short","Body scan (short)",5,2,
       "סריקה קצרה של הגוף לשחרור מתח.",
       ["התחל מכפות רגליים","עלה לשוקיים/ירכיים","בטן/חזה","כתפיים/פנים","רק שים לב"],
       "Tension 1–5",
       ["לנסות 'לתקן' תחושות","לרוץ מהר מדי"], ["scan","calm"]),

    ex("mental","awareness","3-sounds-3-sensations","3 sounds + 3 sensations",3,1,
       "עוגן מהיר למציאות: שלושה קולות ושלוש תחושות.",
       ["אתר 3 קולות סביבך","אתר 3 תחושות בגוף","נשימה איטית 3 מחזורים"],
       "Grounded 1–5",
       ["לחפש קולות 'מיוחדים'","לוותר מהר"], ["grounding"]),

    ex("mental","calm","emotion-one-word","Emotion label (one word)",2,1,
       "תיוג רגש מפחית עוצמה.",
       ["עצור רגע","שאל: מה אני מרגיש?","ענה במילה אחת","חזור 3 פעמים במהלך היום"],
       "Intensity 1–5",
       ["לכתוב סיפור ארוך","לשפוט את הרגש"], ["cbt","calm"]),

    ex("mental","calm","mindful-standing","Mindful standing",3,1,
       "עמידה קשובה – מייצבת גוף-נפש.",
       ["עמוד יציב","הרגש כפות רגליים","שחרר כתפיים","נשימה רגועה 3 דקות"],
       "Stability 1–5",
       ["להינעל בברכיים","נשימה מאולצת"], ["grounding"]),

    ex("mental","awareness","listening-eyes-closed","Eyes-closed listening",4,2,
       "תרגול קשב שמיעתי ללא גירוי חזותי.",
       ["עצום עיניים","הקשב לצלילים קרובים","ואז רחוקים","סיים בנשימה עמוקה"],
       "Focus 1–5",
       ["להירדם","להיאבק במחשבות"], ["focus"]),

    ex("mental","calm","stillness-2m","Stillness challenge (2 min)",2,2,
       "שתי דקות בלי לזוז – בונה סבילות לאי-נוחות.",
       ["כוון טיימר ל-2 דקות","שב/עמוד","אל תזוז בכוונה","שים לב לדחפים"],
       "Urge 1–5",
       ["לשנות תנוחה כל רגע","להילחץ מהדחף"], ["discipline"]),

    ex("mental","calm","visual-anchor","Calm visual anchor",3,1,
       "מבט על נקודה קבועה להרגעה.",
       ["בחר נקודה בקיר","הסתכל בעדינות","נשום לאט","כשמחשבה באה – חוזרים לנקודה"],
       "Calmness 1–5",
       ["לבחון את הנקודה","להקשיח מבט"], ["focus","calm"]),

    # extra mental (8 more)
    ex("mental","breathing","coherent-breath-6bpm","Coherent breathing (6 bpm)",5,2,
       "נשימה בקצב ~5 שניות שאיפה/5 שניות נשיפה.",
       ["שאיפה 5 שניות","נשיפה 5 שניות","חזור 5 דקות"],
       "Calmness 1–5",
       ["קצב לא אחיד","החזקה באמצע"], ["breath","hrv"]),

    ex("mental","breathing","hand-on-belly","Hand on belly breathing",3,1,
       "נשימה סרעפתית עם משוב מגע.",
       ["יד על הבטן","שאיפה – הבטן עולה","נשיפה – הבטן יורדת","חזור 3 דקות"],
       "Ease 1–5", ["ניפוח חזה במקום בטן"], ["breath"]),

    ex("mental","breathing","hand-on-chest","Hand on chest softening",3,1,
       "הורדת מתח בחזה.",
       ["יד על החזה","נשיפה ארוכה יותר מהשאיפה","שחרר כתפיים"],
       "Tension 1–5", ["הקשחה של הכתפיים"], ["calm"]),

    ex("mental","awareness","pulse-awareness","Pulse awareness",3,2,
       "הקשבה לדופק ללא שיפוט.",
       ["מצא דופק ביד/צוואר","ספר 30 שניות","רק התבונן","סיים בנשיפה ארוכה"],
       "Anxiety 1–5", ["לחפש מספר 'נכון'"], ["interoception"]),

    ex("mental","awareness","temperature-awareness","Temperature awareness",2,1,
       "הבחנה בחום/קור בגוף.",
       ["שים לב לידיים","פנים","רגליים","תאר במילים קצרות"],
       "Grounded 1–5", [], ["grounding"]),

    ex("mental","calm","mini-meditation-3","Mini meditation (3 min)",3,1,
       "מדיטציה קצרה עם עוגן נשימה.",
       ["שב נוח","שימי לב לנשימה","תן למחשבות לחלוף","חזור לעוגן"],
       "Calmness 1–5", [], ["meditation"]),

    ex("mental","awareness","tension-release-face","Face release",2,1,
       "שחרור לסת/מצח.",
       ["שחרר לסת","הרפה מצח","נשיפה איטית","חזור 6 פעמים"],
       "Tension 1–5", [], ["relaxation"]),

    ex("mental","calm","name-3-good","Name 3 good things",2,1,
       "שינוי הטיית קשב לטוב.",
       ["כתוב 3 דברים טובים קטנים","משפט אחד לכל דבר"],
       "Mood 1–5", ["לחפש 'גדול' מדי"], ["cbt","gratitude"]),

    # -----------------------------
    # PHYSICAL ~25
    # -----------------------------
    ex("physical","cardio","slow-walk-feet","Slow walk (attention on feet)",8,1,
       "הליכה איטית עם קשב לכפות הרגליים.",
       ["התחל בהליכה איטית","הרגש מגע עקב-אצבעות","שמור נשימה רגועה"],
       "RPE 1–5", ["קצב מהיר מדי"], ["walk","outdoor"]),

    ex("physical","mobility","shoulder-rolls","Shoulder rolls",3,1,
       "שחרור כתפיים.",
       ["10 סיבובים לאחור","10 קדימה","נשימה רגועה"],
       "Tension 1–5", ["להרים כתפיים לאוזניים"], ["mobility"]),

    ex("physical","mobility","neck-gentle","Neck mobility gentle",3,1,
       "תנועתיות צוואר עדינה.",
       ["הטיה ימינה/שמאל","סיבוב איטי","ללא כאב"],
       "Pain 0–3", ["לסובב מהר","להגיע לכאב"], ["mobility"]),

    ex("physical","mobility","hip-circles","Hip circles",3,1,
       "פתיחת אגן קלה.",
       ["עמידה יציבה","סיבובי אגן איטיים 10 לכל כיוון"],
       "Ease 1–5", [], ["mobility"]),

    ex("physical","strength","wall-pushups","Wall push-ups",5,1,
       "דחיקות קיר להפעלה קלה.",
       ["ידיים על קיר","10–20 חזרות","קצב איטי"],
       "Reps", ["לקרוס בגב"], ["strength"]),

    ex("physical","strength","chair-squats","Chair squats",6,2,
       "סקוואטים לכיסא.",
       ["שב/קום באיטיות","8–15 חזרות","ברכיים לא קורסות פנימה"],
       "Reps", ["מהירות גבוהה","ברכיים פנימה"], ["strength"]),

    ex("physical","strength","calf-raises","Calf raises",4,1,
       "עליות עקב.",
       ["היאחז במשהו","15–25 חזרות","2 סטים"],
       "Reps", [], ["strength"]),

    ex("physical","cardio","stairs-light","Stairs intervals (light)",10,2,
       "מדרגות קלות – כבר יש לך, אבל נשאיר כווריאנט.",
       ["עליה קלה דקה","ירידה דקה","חזור 5 פעמים"],
       "RPE 1–5", ["לרוץ במדרגות"], ["cardio"]),

    ex("physical","recovery","legs-up-wall","Legs up the wall (short)",6,1,
       "רגליים על הקיר להרגעה.",
       ["שכב ליד קיר","הרם רגליים","נשימה איטית 6 דקות"],
       "Relax 1–5", [], ["recovery","calm"]),

    ex("physical","recovery","shake-limbs","Shake limbs gently",2,1,
       "שחרור מתחים דרך רעד עדין.",
       ["נער ידיים 30 שניות","נער רגליים 30 שניות","נשיפה ארוכה"],
       "Relax 1–5", ["להפוך לאגרסיבי"], ["recovery"]),

    # add 15 more physical (compact)
    ex("physical","mobility","ankle-mobility","Ankle mobility",3,1,"קרסול חופשי משפר הליכה.",
       ["סיבובים איטיים","כיפוף קדימה ברך מעל אצבעות (ללא כאב)"],"Ease 1–5",[],["mobility"]),
    ex("physical","mobility","spine-flex-extend","Spine flex/extend",4,1,"עמוד שדרה בתנועה עדינה.",
       ["קימור קל","יישור קל","10–12 חזרות"],"Ease 1–5",[],["mobility"]),
    ex("physical","cardio","march-in-place","March in place",5,1,"הפעלה קלה במקום.",
       ["הרם ברכיים נמוך","קצב שיחה","5 דקות"],"RPE 1–5",[],["cardio"]),
    ex("physical","strength","band-pull-aparts","Band pull-aparts",5,2,"גב עליון ומנח כתפיים.",
       ["גומיה מול החזה","משוך לצדדים","12–20 חזרות"],"Reps",[],["strength"]),
    ex("physical","recovery","self-massage-hands","Self-massage hands",3,1,"עיסוי כפות ידיים להורדת מתח.",
       ["לחץ אגודלים בכף","עבור על כל האצבעות"],"Relax 1–5",[],["recovery"]),
    ex("physical","recovery","knee-sways","Lying knee sways",4,1,"שחרור גב תחתון.",
       ["שכב ברכיים כפופות","העבר ברכיים מצד לצד","איטי"],"Ease 1–5",[],["recovery"]),
    ex("physical","mobility","arm-swings","Arm swings relaxed",3,1,"שחרור חגורת כתפיים.",
       ["נענע ידיים קדימה/אחורה","נשימה רגועה"],"Ease 1–5",[],["mobility"]),
    ex("physical","cardio","heel-to-toe-walk","Heel-to-toe walk",6,2,"שיווי משקל + קשב.",
       ["הנח עקב מול אצבעות","10–20 צעדים","חזור"],"Stability 1–5",[],["balance"]),
    ex("physical","strength","wall-sit","Wall sit (supported)",3,2,"החזקת קיר קצרה.",
       ["גב לקיר","ברכיים 45–60°","20–40 שניות","2 סטים"],"Seconds",["כאב ברכיים"],["strength"]),
    ex("physical","mobility","posture-reset","Posture reset standing",2,1,"איפוס יציבה.",
       ["הארך עורף","משוך שכמות בעדינות","נשיפה ארוכה"],"Ease 1–5",[],["posture"]),
    ex("physical","cardio","light-stretch-flow","Light stretch flow",8,1,"זרימה קלה לכל הגוף.",
       ["צוואר","כתפיים","ירכיים","שוקיים"],"Ease 1–5",[],["recovery"]),
    ex("physical","strength","shadow-boxing-slow","Shadow boxing (slow)",5,2,"קואורדינציה + חימום.",
       ["אגרופים איטיים","סיבוב גוף קל","5 דקות"],"RPE 1–5",[],["cardio"]),
    ex("physical","mobility","balance-one-leg","Balance one leg",4,2,"שיווי משקל.",
       ["עמוד על רגל אחת 20–30 שניות","החלף","2 סטים"],"Stability 1–5",[],["balance"]),
    ex("physical","strength","sit-stand-slow","Sit-stand slow",5,1,"תנועה פונקציונלית.",
       ["שב/קום בקצב איטי","10–15 חזרות"],"Reps",[],["strength"]),
    ex("physical","recovery","neck-self-massage","Self-massage neck",3,1,"שחרור צוואר עדין.",
       ["לישה עדינה בטרפז","נשיפה ארוכה"],"Tension 1–5",[],["recovery"]),

    # -----------------------------
    # COGNITIVE ~20
    # -----------------------------
    ex("cognitive","attention","visual-scan-5","Visual scan (find 5 objects)",4,1,
       "מיקוד קשב על העולם החיצון.",
       ["מצא 5 דברים בצבע אחד","מצא 5 צורות","מצא 5 פריטים קטנים"],
       "Focus 1–5", ["להסיח דעת לטלפון"], ["attention"]),

    ex("cognitive","attention","single-point-dot","Single-point focus (dot on wall)",3,2,
       "מיקוד עין-מחשבה.",
       ["סמן נקודה","מבט רך","כשמחשבה באה – חזור לנקודה"],
       "Focus 1–5", [], ["attention"]),

    ex("cognitive","attention","sound-counting","Sound counting",3,1,
       "ספר קולות/רכבים/ציוצים בדקה.",
       ["כוון דקה","ספר קולות","כתוב מספר"],
       "Count", [], ["attention"]),

    ex("cognitive","memory","recall-yesterday-meals","Recall yesterday meals",5,2,
       "שליפה מזיכרון קרוב.",
       ["ארוחה ראשונה","שנייה","שלישית","פרטים קטנים"],
       "Detail 1–5", ["לנחש במקום לזכור"], ["memory"]),

    ex("cognitive","flexibility","reverse-count-by-3","Reverse counting by 3",4,3,
       "אימון פונקציות ניהוליות.",
       ["התחל מ-99","הפחת 3 כל פעם","אם טעית – חזור צעד אחד אחורה"],
       "Accuracy 1–5", [], ["executive"]),

    # add 15 more cognitive (compact)
    ex("cognitive","memory","recall-5-facts-today","Recall 5 facts from today",4,2,"שליפה מובנית.",
       ["כתוב 5 עובדות קטנות מהיום"],"Count",[],["memory"]),
    ex("cognitive","attention","color-spotting","Color spotting",3,1,"קשב ממוקד.",
       ["מצא 10 דברים ירוקים/כחולים סביבך"],"Count",[],["attention"]),
    ex("cognitive","flexibility","category-switching","Category switching",5,3,"גמישות: קטגוריות מתחלפות.",
       ["אמור חיה","אחריה מקצוע","אחריה עיר","חזור"],"Smooth 1–5",[],["flexibility"]),
    ex("cognitive","flexibility","rule-switch-odd-even","Rule switch counting",5,3,"חוק משתנה.",
       ["אם מספר זוגי – אמור 'טאק'","אם אי-זוגי – 'טיק'","ספור 1–40"],"Accuracy 1–5",[],["flexibility"]),
    ex("cognitive","attention","inhibit-5s","Inhibit impulse (wait 5s)",3,2,"עצירה לפני פעולה.",
       ["לפני כל פעולה – ספר 5 שניות","שים לב לדחף"],"Urge 1–5",[],["executive"]),
    ex("cognitive","memory","spaced-recall-mini","Spaced recall (mini)",8,2,"שליפה מרווחת קצרה.",
       ["בחר 10 כרטיסיות","ענה","חזור לאחר 5 דקות על אלו שטעית"],"Recalled",[],["memory"]),
    ex("cognitive","attention","reading-2min-recall","Read 2 min + recall",6,2,"קריאה ושליפה.",
       ["קרא 2 דקות","כתוב 5 נקודות","בדוק"],"Count",[],["memory"]),
    ex("cognitive","flexibility","tap-patterns","Tapping patterns",4,2,"תבניות הקשה.",
       ["ימין-ימין-שמאל","ימין-שמאל-ימין","החלף כל 30 שניות"],"Accuracy 1–5",[],["coordination"]),
    ex("cognitive","attention","object-details","Object details",4,1,"תיאור פריט.",
       ["בחר חפץ","תאר 10 פרטים","אחרי דקה תאר שוב"],"Count",[],["attention"]),
    ex("cognitive","memory","name-animals-a-z","Animals A–Z",5,2,"שליפה קטגוריאלית.",
       ["כתוב חיות לפי אותיות","אם נתקעת – דלג"],"Count",[],["memory"]),
    ex("cognitive","flexibility","opposite-movements","Opposite hand-leg move",4,2,"גמישות מוטורית-קוגניטיבית.",
       ["יד ימין עולה כשברך שמאל עולה","החלף"],"Smooth 1–5",[],["coordination"]),
    ex("cognitive","attention","time-estimation","Time estimation",3,2,"אומדן זמן.",
       ["עצום עיניים","נסה לעצור ב-60 שניות","בדוק"],"Error seconds",[],["attention"]),
    ex("cognitive","memory","shopping-list-7","Shopping list 7 items",6,2,"זיכרון עבודה.",
       ["צור 7 פריטים","שנן 30 שניות","כתוב בלי להסתכל"],"Recalled",[],["memory"]),
    ex("cognitive","flexibility","mental-room-map","Mental room map",5,2,"מפה מנטלית.",
       ["דמיין חדר","מקם 8 פריטים","ספר מסלול ביניהם"],"Clarity 1–5",[],["visualization"]),
    ex("cognitive","attention","one-task-5min","One task 5 minutes",5,1,"מיקוד יחיד.",
       ["בחר משימה אחת קטנה","5 דקות בלי החלפות"],"Focus 1–5",[],["attention"]),
]
