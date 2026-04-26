# SPEC: POST /state_interview (v0.1)

## מטרת ה-endpoint
ליצור **State Snapshot** יומי קצר (30–60 שניות) שמייצג את *האמת של היום* לצורך:
- חישוב readiness/context באופן אמין גם כשאין מספיק דאטה אובייקטיבי
- הפחתת “ניחושים” של המערכת בתחילת הדרך ובימים חריגים

זה לא אבחון רפואי. זה **כיול תפעולי**.

---

## בעיה ידועה: "אני לא יודע לענות מדויק על מצבי"
זה צפוי. לכן המפרט בנוי כך:

1) **טווחים ולא דיוק**: דירוג 1–5, לא מספרים מוחלטים  
2) **ברירת מחדל: יחסית לעצמך** ("יחסית ליום רגיל שלי")  
3) **שאלה על ודאות** (confidence): אם לא בטוח, המערכת לא “מתנהגת כאילו זה אמת”  
4) **סלחנות לחוסרים**: מותר להשאיר שאלה ריקה (עם מינימום תשובות)  
5) **החלקה בזמן (EMA)**: יום אחד לא יזיז את העולם

---

## Request

### URL
POST /state_interview

### Headers
- Content-Type: application/json
- (אופציונלי) Idempotency-Key: <uuid>  

  מומלץ כדי למנוע כפילויות אם יש retry.

### Body (מינימום)
```json
{
  "date": "YYYY-MM-DD",
  "energy": 1,
  "stress": 1,
  "mental_fatigue": 1,
  "motivation": 1,
  "focus_expectation": 1
}
```

### Body (מורחב, מומלץ)
```json
{
  "date": "YYYY-MM-DD",
  "energy": 2,
  "stress": 4,
  "mental_fatigue": 3,
  "motivation": 2,
  "focus_expectation": 2,
  "confidence": 0.7,
  "notes": "אופציונלי: מילה-שתיים",
  "time_of_day": "morning|midday|evening",
  "override": false
}
```

---

## Validation Rules

### שדות חובה
- `date` חובה
- מתוך 5 השאלות: **מינימום 3** חייבות להיות מסופקות (כדי שהמדידה תיחשב שימושית)

### תחומי ערכים
- `energy, stress, mental_fatigue, motivation, focus_expectation`: מספר שלם 1–5
- `confidence`: מספר 0.0–1.0 (ברירת מחדל: 0.75 אם לא נשלח)

### כלל עקביות (soft)
- מומלץ להשתמש ב-`time_of_day` (בוקר/צהריים/ערב)
- אם המדידה נעשית אחרי 00:00 (שעון מקומי) → מוסיפים flag איכות

---

## Storage Model (Event Store)
המערכת שומרת את הראיון גם כ-event גולמי:

**event_type:** `state_interview`
```json
{
  "event_type": "state_interview",
  "ts": "2026-02-02T08:05:00+02:00",
  "payload": {
    "date": "2026-02-02",
    "energy": 2,
    "stress": 4,
    "mental_fatigue": 3,
    "motivation": 2,
    "focus_expectation": 2,
    "confidence": 0.7,
    "notes": ""
  },
  "quality": {
    "confidence": 0.7,
    "flags": ["self_report"]
  }
}
```

בנוסף מומלץ לשמור **State Snapshot** “נוח לקריאה” בטבלת read-model:
- one row per user per date
- last-write-wins אם override=true

---

## Idempotency & Overwrite

### כלל ברירת מחדל
- עבור אותו user+date: אם כבר קיים ראיון → מחזירים 409 Conflict

### Override
אם נשלח `override=true`:
- מחליפים את הראיון לאותו תאריך
- שומרים את הקודם כ-`superseded_by` (audit)
- מומלץ להגביל override ל-3 פעמים ביום

---

## Response

### 201 Created
```json
{
  "status": "CREATED",
  "date": "2026-02-02",
  "effective": {
    "energy": 2,
    "stress": 4,
    "mental_fatigue": 3,
    "motivation": 2,
    "focus_expectation": 2,
    "confidence": 0.7
  },
  "data_state": {
    "answered_count": 5,
    "missing": [],
    "quality_flags": []
  }
}
```

### 409 Conflict (כבר קיים)
```json
{
  "status": "ALREADY_EXISTS",
  "date": "2026-02-02",
  "message": "כבר קיים state_interview לתאריך זה. שלח override=true כדי להחליף."
}
```

### 422 Unprocessable Entity (ולידציה)
- פחות מ-3 תשובות
- ערכים מחוץ לטווח

---

## How it's used in readiness/context

### כלל עדיפות
אם קיים `state_interview` להיום:
1) readiness components עבור mental+energy+focus מגיעים מה-interview (עם confidence שלו)
2) מדדים אובייקטיביים (קוגניטיבי/אימון) עדיין יכולים להשפיע, אבל לא “לדרוס” את מצב היום
3) אם interview confidence נמוך (<0.5) → מקטינים משקלו ומעלים “need_more_data” ב-explain

### Mapping למדדים (v0.1)
- energy → physical_energy_score (score_1_5)
- stress → stress_score (score_1_5)
- motivation → motivation_score (score_1_5)
- focus_expectation → focus_score (score_1_5)
- mental_fatigue → perceived_cognitive_load (score_1_5, הפוך כיוון אם תרצה)

> הערה: במודל הקודם "perceived_cognitive_load" היה "עומס". כאן "mental_fatigue" הוא עייפות. אפשר לבחור:
> - לשמור אותו כעומס (גבוה = רע) → mapping ישיר
> - או להפוך (גבוה = רע) בכל מקרה direction הוא lower_is_better.

---

## UI/UX Minimal Prompt (לשימוש בעתיד)
טקסט שאלה קצר, בלי עומס:
- אנרגיה עכשיו (1–5)
- סטרס עכשיו (1–5)
- עייפות מנטלית (1–5)
- מוטיבציה להתחיל (1–5)
- ריכוז צפוי (1–5)
- כמה אתה בטוח בתשובות? (0–1 או 1–5)

זמן יעד: 25–40 שניות.

---

## Anti-gaming / data hygiene
- אם confidence תמיד 1.0 אבל התנהגות סותרת באופן קיצוני → מצמידים flag "suspected_bias" (לא חוסמים, רק מורידים trust)
- אם המדידה נעשית תמיד בשעות שונות → מצמידים flag "time_variability" ומקטינים confidence

---

## Acceptance Criteria
1) אפשר ליצור ראיון ליום נתון
2) אותו תאריך לא נוצר פעמיים בלי override
3) readiness/context משתמשים בראיון להיום ומציגים explain שקוף
4) אם פחות מ-3 תשובות → 422
