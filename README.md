# First PR Helper

Paste a GitHub issue and get the files you will likely need to change.
Work in progress.

## Results so far
50 fixed issues from pallets/click (17 source files), recall@3:

| Method | Recall@3 |
|---|---|
| Random guess | 18% |
| Most-changed files | 43% |
| Keyword search (BM25) | 72% |
| Embedding search (function chunks) | 86% |
| Hybrid (BM25 + embeddings) | 83% |