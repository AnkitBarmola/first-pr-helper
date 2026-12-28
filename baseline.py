import json, re, subprocess
from collections import Counter
from pathlib import Path
from rank_bm25 import BM25Okapi

rows = json.load(open("data.json", encoding="utf-8"))

# Go back to the code as it was before all 50 fixes
oldest = min(rows, key=lambda r: r["merged"])
subprocess.run(["git", "-C", "click", "checkout", "--quiet", oldest["base"]], check=True)

paths = sorted(Path("click/src/click").rglob("*.py"))
names = [p.relative_to("click").as_posix() for p in paths]

def words(text):
    return re.findall(r"[a-z]+", text.lower())

bm25 = BM25Okapi([words(p.read_text(encoding="utf-8")) for p in paths])

tests = [(r, set(r["files"]) & set(names)) for r in rows]
tests = [(r, answer) for r, answer in tests if answer]
counts = Counter(f for _, answer in tests for f in answer)

keyword = usual = 0
for r, answer in tests:
    issue = " ".join(i["title"] + " " + (i["body"] or "") for i in r["issues"])
    ranked = sorted(zip(bm25.get_scores(words(issue)), names), reverse=True)
    keyword += len(answer & {n for _, n in ranked[:3]}) / len(answer)
    common = (counts - Counter(answer)).most_common(3)
    usual += len(answer & {n for n, _ in common}) / len(answer)

print("Tests:", len(tests), "| Source files:", len(names))
print("Random guess recall@3:", round(100 * min(3, len(names)) / len(names)), "%")
print("Most-changed files recall@3:", round(100 * usual / len(tests)), "%")
print("Keyword search recall@3:", round(100 * keyword / len(tests)), "%")