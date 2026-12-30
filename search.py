import ast, json, re, subprocess
from pathlib import Path
from rank_bm25 import BM25Okapi
from sentence_transformers import SentenceTransformer

if not Path("click").exists():
    subprocess.run(["git", "clone", "https://github.com/pallets/click.git"], check=True)

model = SentenceTransformer("BAAI/bge-small-en-v1.5")

def words(text):
    return re.findall(r"[a-z]+", text.lower())

def build_index():
    names, texts, chunks, owners = [], [], [], []
    for p in sorted(Path("click/src/click").rglob("*.py")):
        name = p.relative_to("click").as_posix()
        src = p.read_text(encoding="utf-8")
        names.append(name)
        texts.append(src)
        parts = [src[:1500]] + [ast.get_source_segment(src, n) for n in ast.walk(ast.parse(src))
                 if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))]
        chunks += [name + "\n" + part for part in parts]
        owners += [name] * len(parts)
    bm25 = BM25Okapi([words(t) for t in texts])
    vectors = model.encode(chunks, normalize_embeddings=True)
    return names, bm25, chunks, owners, vectors

def search(index, issue):
    names, bm25, chunks, owners, vectors = index
    keyword = [n for _, n in sorted(zip(bm25.get_scores(words(issue)), names), reverse=True)]
    scores = vectors @ model.encode(issue, normalize_embeddings=True)
    best = {}
    for i in scores.argsort()[::-1]:
        best.setdefault(owners[i], chunks[i])
    meaning = list(best)
    hybrid = sorted(names, reverse=True,
                    key=lambda n: 1 / (60 + keyword.index(n)) + 1 / (60 + meaning.index(n)))
    return keyword, meaning, hybrid, best

if __name__ == "__main__":
    rows = json.load(open("data.json", encoding="utf-8"))
    oldest = min(rows, key=lambda r: r["merged"])
    subprocess.run(["git", "-C", "click", "checkout", "--quiet", oldest["base"]], check=True)
    index = build_index()
    totals, count = [0, 0, 0], 0
    for r in rows:
        answer = set(r["files"]) & set(index[0])
        if not answer:
            continue
        count += 1
        issue = " ".join(i["title"] + " " + (i["body"] or "") for i in r["issues"])
        for k, ranked in enumerate(search(index, issue)[:3]):
            totals[k] += len(answer & set(ranked[:3])) / len(answer)
    for label, total in zip(["Keyword", "Meaning", "Hybrid"], totals):
        print(label, "recall@3:", round(100 * total / count), "%")