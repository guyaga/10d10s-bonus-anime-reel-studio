<div dir="rtl">

# Anime Reel Studio · החיים שלכם, כאנימה

לוקחים בעיה קטנה מהבית או מהמשרד, ומספרים אותה כמו הקרב האחרון של סדרת אנימה: רילס לאורך, 20 עד 45 שניות, עם מספר סיפורים ביפנית, כתוביות ביפנית ובעברית (או בכל שפה אחרת), מוזיקה וסאונד.

**[לצפייה בדוגמה: הפרוסה האחרונה](examples/the-last-slice.mp4)**

![הדוגמה](examples/cover.jpg)

## איך זה עובד
1. **עמוד הסטודיו נפתח בדפדפן.** בוחרים סיפור ודמויות: 12 דמויות מוכנות, או דמויות משלכם לפי תמונות.
2. **Claude כותב איתכם את התסריט** ומציע שלושה סופים. מאשרים קודם את השוט הראשון והאחרון.
3. **הסטוריבורד חוזר לעמוד.** מפעילים אותו עם הקולות האמיתיים, משנים כתוביות, מאשרים כל תמונה או מבקשים לצייר שוב.
4. **Kling 4.5 מנפיש** את התמונות שאישרתם, דרך fal, Higgsfield או חשבון Kling. לפני כל תשלום Claude אומר את המחיר ומחכה לאישור.

## התקנה
מדביקים ל-Claude Code:

</div>

```
Install the anime-reel-studio skill from https://github.com/guyaga/10d10s-bonus-anime-reel-studio by cloning it to ~/.claude/skills/anime-reel-studio. Then read its SKILL.md, run "python scripts/studio.py start" in that folder, and give me the onboarding in my language, starting with the demo.
```

<div dir="rtl">

ואז פשוט כותבים: **"בוא נעשה רילס אנימה על..."**

## מה צריך
| | בשביל מה | חובה? |
|---|---|---|
| Python 3.10+ ו-ffmpeg | הכלי עצמו | כן |
| מפתח OpenAI | ציור הדמויות והסטוריבורד | כן |
| מפתח ElevenLabs | קולות ביפנית, מוזיקה וסאונד (למוזיקה צריך תוכנית בתשלום) | כן |
| fal, או Higgsfield, או חשבון Kling | הווידאו | אחד מהשלושה |
| מפתח Gemini | שני "צופים עיוורים" שבודקים אם הבדיחה ברורה | לא |

**ההדגמה, עמוד הסטודיו, 12 הדמויות המוכנות והתסריט עובדים בלי שום מפתח.**

## כמה זה עולה (דצמבר 2026, בערך)
סטוריבורד של 8 תמונות: 2 דולר. וידאו ל-30 שניות ב-fal: 2.40 דולר לטיוטה, ועוד 8.90 דולר לגרסה הסופית ב-1080p. בחשבון Kling בערך 540 קרדיטים, וב-Higgsfield בערך 90.

## Voice check
Every voice line is heard back and compared with the script before anything is paid (the shared Sparta voice check): a table of written / heard / fix, and a failing line is recorded again on its own. Uses your ElevenLabs key, under $0.01 a reel.

## פרטיות
התמונות נשארות במחשב שלכם, ונשלחות רק ל-OpenAI כדי לצייר את הדמות. משתמשים רק בתמונות של אנשים שהסכימו לזה.

</div>

---

**English:** Turn a tiny everyday problem into a 20-45 second vertical anime reel with a Japanese storyteller and subtitles in two languages. A visual studio page lets you pick characters, play and approve the storyboard; Kling 4.5 animates it through fal, Higgsfield or a Kling account. Paste the install prompt above into Claude Code. The demo needs no keys.

All characters in this repo are invented. Fonts: Noto Sans JP and Rubik, SIL Open Font License (`assets/fonts`).
