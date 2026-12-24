<div align="center">

# كشّاف · Kashaf

**محرك بحث يفهم اختلافات الإملاء العربي**<br>
A search engine for Arabic and Latin text, written from scratch

[![Tests](https://github.com/benchachourb/kashaf/actions/workflows/tests.yml/badge.svg)](https://github.com/benchachourb/kashaf/actions/workflows/tests.yml)

<img src="screenshots/screenshot.webp" width="640" alt="كشّاف · Kashaf">

</div>

## ماذا يفعل

| | |
|---|---|
| **الإملاء** | يتجاهل الحركات، ويعدّ أ إ آ ا و ة ه و ى ي حرفًا واحدًا |
| **التجذير** | «الجسور» تجد «جسور» |
| **الترتيب** | BM25 مع مقاطع مظللة |

## In English

- Normalises Arabic spelling and vowel marks.
- Light stemming for common prefixes and suffixes.
- BM25 ranking with highlighted extracts.

Limit: broken plurals are not handled: «مدن» does not find «مدينة».

## التشغيل · Run

Python, standard library only.

```bash
python kashaf.py index docs
python kashaf.py search "مدينة الجسور"
pip install pytest && python -m pytest
```
