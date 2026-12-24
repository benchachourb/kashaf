from pathlib import Path

import pytest
from kashaf import Index, normalize, snippet, stem


@pytest.fixture
def index():
    index = Index()
    for path in sorted((Path(__file__).parent / "docs").glob("*.txt")):
        index.add(path.stem, path.read_text(encoding="utf-8"))
    return index


def names(index, query):
    return [doc["name"] for _, doc in index.search(query)]


def test_spelling_variants_match():
    assert normalize("أَحْمَـــد") == normalize("احمد")
    assert normalize("مدرسة") == normalize("مدرسه")
    assert normalize("٢٠٢٦") == "2026"


@pytest.mark.parametrize("a,b", [("المدينة", "مدينة"), ("والجسور", "جسور"), ("الرمال", "رمال"), ("صخرية", "الصخرية")])
def test_word_forms_share_a_stem(a, b):
    assert stem(normalize(a)) == stem(normalize(b))


def test_short_words_are_kept():
    assert stem("الي") == "الي"


def test_ranking(index):
    assert names(index, "ثعلب الصحراء")[0] == "الفنك"
    assert names(index, "مدينة الجسور")[0] == "قسنطينة"
    assert set(names(index, "اليونسكو")) == {"القصبة", "الكسكس"}
    assert names(index, "xyz") == names(index, "") == names(Index(), "مدينة") == []


def test_snippet_marks_the_matches(index):
    text = index.search("جسور")[0][1]["text"]
    assert "[الجسور]" in snippet(text, "جسور")


def test_save_and_load(index, tmp_path):
    index.save(tmp_path / "i.json")
    assert Index.load(tmp_path / "i.json").search("الرومانية") == index.search("الرومانية")
