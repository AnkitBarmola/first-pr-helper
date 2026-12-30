import json, re, urllib.request
import streamlit as st
from groq import Groq
from search import build_index, search

index = st.cache_resource(build_index)()
st.title("First PR Helper (pallets/click)")
issue = st.text_area("Paste a GitHub issue")

if st.button("Find files") and issue.strip():
    text = issue.strip()
    link = re.match(r"https://github\.com/pallets/click/issues/(\d+)", text)
    if link:
        url = f"https://api.github.com/repos/pallets/click/issues/{link[1]}"
        data = json.load(urllib.request.urlopen(url))
        text = data["title"] + "\n" + (data["body"] or "")
        st.subheader(data["title"])
    elif text.startswith("http"):
        st.error("Only pallets/click issue links work.")
        st.stop()

    _, meaning, _, best = search(index, text)
    top = meaning[:3]
    for name in top:
        st.markdown(f"- [{name}](https://github.com/pallets/click/blob/main/{name})")
    code = "\n\n".join(f"FILE: {n}\n{best[n][:2000]}" for n in top)
    reply = Groq().chat.completions.create(
        model="openai/gpt-oss-120b",
        messages=[{"role": "user", "content":
            f"Issue:\n{text}\n\nCode:\n{code}\n\nIn two lines per file, say how the code shown "
            "relates to this issue. Do not review the code or report other bugs. "
            "If the link to the issue is unclear, write 'Probably unrelated'."}])
    st.write(reply.choices[0].message.content)