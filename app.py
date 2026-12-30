import streamlit as st
from groq import Groq
from search import build_index, search

index = st.cache_resource(build_index)()
st.title("First PR Helper (pallets/click)")
issue = st.text_area("Paste a GitHub issue")

if st.button("Find files") and issue.strip():
    _, _, hybrid, best = search(index, issue)  # use whichever method scored best
    top = hybrid[:3]
    for name in top:
        st.markdown(f"- [{name}](https://github.com/pallets/click/blob/main/{name})")
    code = "\n\n".join(f"FILE: {n}\n{best[n][:2000]}" for n in top)
    reply = Groq().chat.completions.create(
        model="openai/gpt-oss-120b",
        messages=[{"role": "user", "content":
            f"Issue:\n{issue}\n\nCode:\n{code}\n\nFor each file, say in two lines why it may "
            "need changing. Mention only these files. If one looks unrelated, say so."}])
    st.write(reply.choices[0].message.content)