#!/usr/bin/env python3
"""Kashaf: a full-text search engine for Arabic and Latin text, with no dependencies.

    python kashaf.py index docs            # reads .txt and .md files, writes kashaf.json
    python kashaf.py search "مدينة الجسور"
"""
import argparse
import json
import math
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

WORD = re.compile(r"[^\W_]+(?:[\u064B-\u0652\u0670\u0640]+[^\W_]*)*")
MARKS = re.compile(r"[\u064B-\u0652\u0670\u0640]")  # vowel marks and the stretching character
LETTERS = str.maketrans({"أ": "ا", "إ": "ا", "آ": "ا", "ٱ": "ا", "ى": "ي", "ة": "ه", "ؤ": "و", "ئ": "ي",
                         **{a: str(i) for i, a in enumerate("٠١٢٣٤٥٦٧٨٩")}})
PREFIXES = ("وبال", "وال", "فال", "بال", "كال", "ولل", "ال", "لل")
SUFFIXES = ("هما", "تين", "ات", "ون", "ين", "ان", "يه", "ها", "هم", "ه", "ي")
STOP = {"في", "من", "على", "الى", "عن", "ان", "هو", "هي", "ما", "لا", "و", "او", "ثم", "كان", "كانت", "هذا",
        "هذه", "التي", "الذي", "مع", "كل", "قد", "the", "a", "an", "of", "to", "in", "and", "is"}
K1, B = 1.5, 0.75  # the usual BM25 settings


def normalize(word: str) -> str:
    return MARKS.sub("", word).translate(LETTERS).lower()


def stem(word: str) -> str:
    """Light stemming: drop one common prefix and one suffix, if at least 3 letters remain."""
    if not re.search(r"[\u0600-\u06FF]", word):
        return word
    for prefix in PREFIXES:
        if word.startswith(prefix) and len(word) - len(prefix) >= 3:
            word = word[len(prefix):]
            break
    for suffix in SUFFIXES:
        if word.endswith(suffix) and len(word) - len(suffix) >= 3:
            return word[:-len(suffix)]
    return word


def terms(text: str):
    """Yield (term, start, end) for each meaningful word."""
    for match in WORD.finditer(text):
        word = normalize(match.group())
        if word not in STOP:
            yield stem(word), match.start(), match.end()


class Index:
    def __init__(self):
        self.docs: list[dict] = []
        self.postings: dict[str, dict[int, int]] = defaultdict(dict)  # term -> {document: count}

    def add(self, name: str, text: str) -> None:
        counts = Counter(term for term, _, _ in terms(text))
        for term, count in counts.items():
            self.postings[term][len(self.docs)] = count
        self.docs.append({"name": name, "text": text, "length": counts.total()})

    def search(self, query: str, limit: int = 5) -> list[tuple[float, dict]]:
        """Rank documents with BM25."""
        if not self.docs:
            return []
        average = sum(d["length"] for d in self.docs) / len(self.docs) or 1
        scores: dict[int, float] = defaultdict(float)
        for term in {t for t, _, _ in terms(query)}:
            found = self.postings.get(term, {})
            rarity = math.log(1 + (len(self.docs) - len(found) + 0.5) / (len(found) + 0.5))
            for doc, count in found.items():
                size = 1 - B + B * self.docs[doc]["length"] / average
                scores[doc] += rarity * count * (K1 + 1) / (count + K1 * size)
        best = sorted(scores.items(), key=lambda item: (-item[1], item[0]))[:limit]
        return [(score, self.docs[doc]) for doc, score in best]

    def save(self, path: Path) -> None:
        data = {"docs": self.docs, "postings": self.postings}
        path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")

    @classmethod
    def load(cls, path: Path) -> "Index":
        data = json.loads(path.read_text(encoding="utf-8"))
        index = cls()
        index.docs = data["docs"]
        index.postings.update({t: {int(d): n for d, n in p.items()} for t, p in data["postings"].items()})
        return index


def snippet(text: str, query: str, width: int = 14) -> str:
    """The stretch of words with the most matches, which are marked with [ ]."""
    wanted = {t for t, _, _ in terms(query)}
    words = [(m.start(), m.end(), stem(normalize(m.group())) in wanted) for m in WORD.finditer(text)]
    if not words:
        return ""
    first = max(range(len(words)), key=lambda i: (sum(w[2] for w in words[i:i + width]), -i))
    part = words[first:first + width]
    out, at = "", part[0][0]
    for start, end, hit in part:
        out += text[at:start] + (f"[{text[start:end]}]" if hit else text[start:end])
        at = end
    return ("… " if first else "") + " ".join(out.split()) + (" …" if first + width < len(words) else "")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--file", type=Path, default=Path("kashaf.json"), help="index file")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("index").add_argument("folder", type=Path)
    find = commands.add_parser("search")
    find.add_argument("query")
    find.add_argument("-n", type=int, default=5, help="number of results")
    args = parser.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")

    if args.command == "index":
        files = sorted(p for p in args.folder.rglob("*") if p.suffix in (".txt", ".md"))
        if not files:
            sys.exit(f"No .txt or .md files in {args.folder}")
        index = Index()
        for path in files:
            index.add(str(path.relative_to(args.folder)), path.read_text(encoding="utf-8"))
        index.save(args.file)
        print(f"{len(index.docs)} documents, {len(index.postings)} terms -> {args.file}")
        return
    if not args.file.exists():
        sys.exit("No index yet. Run: python kashaf.py index FOLDER")
    results = Index.load(args.file).search(args.query, args.n)
    for score, doc in results:
        print(f"{score:5.2f}  {doc['name']}\n       {snippet(doc['text'], args.query)}")
    if not results:
        print("No results.")


if __name__ == "__main__":
    main()
