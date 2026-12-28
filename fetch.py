import json, os, urllib.request

QUERY = """
query($cursor: String) {
  repository(owner: "pallets", name: "click") {
    pullRequests(states: MERGED, first: 50, after: $cursor,
                 orderBy: {field: CREATED_AT, direction: DESC}) {
      pageInfo { hasNextPage endCursor }
      nodes {
        number mergedAt baseRefOid
        closingIssuesReferences(first: 5) { nodes { number title body } }
        files(first: 100) { nodes { path changeType } }
      }
    }
  }
}
"""

rows, cursor = [], None
while len(rows) < 50:
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"cursor": cursor}}).encode(),
        headers={"Authorization": "Bearer " + os.environ["GITHUB_TOKEN"]},
    )
    result = json.load(urllib.request.urlopen(req))
    if "errors" in result:
        raise SystemExit(result["errors"])
    page = result["data"]["repository"]["pullRequests"]

    for pr in page["nodes"]:
        issues = pr["closingIssuesReferences"]["nodes"]
        files = [f["path"] for f in pr["files"]["nodes"]
                 if f["path"].startswith("src/click/") and f["changeType"] != "ADDED"]
        if issues and files and len(rows) < 50:
            rows.append({"pr": pr["number"], "merged": pr["mergedAt"],
                         "base": pr["baseRefOid"], "issues": issues, "files": files})

    print("Collected:", len(rows))
    if not page["pageInfo"]["hasNextPage"]:
        break
    cursor = page["pageInfo"]["endCursor"]

with open("data.json", "w", encoding="utf-8") as out:
    json.dump(rows, out, indent=2)
print("Saved", len(rows), "rows to data.json")