"""OPT Career Intelligence Agent 2.0: web interface (Streamlit).

Run from the repository root:  streamlit run rebuild/app.py
No accounts, no logging of questions, nothing written to disk (NFR-5).
"""
import sys
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent))
from h1b import Filters, build  # noqa: E402
from h1b.spec import NAICS_SECTORS, US_STATES  # noqa: E402

st.set_page_config(page_title="OPT Career Intelligence Agent 2.0", layout="wide")


@st.cache_resource
def router():
    return build()


r = router()
eng = r.engine

st.title("OPT Career Intelligence Agent 2.0")
st.caption("H-1B sponsorship history from USCIS records. Every number comes from the data and carries its source. "
           "This tool reports published data; it does not give legal or immigration advice.")


def show(answer):
    st.markdown(answer.text.replace("\n", "  \n"))
    st.caption(answer.citation)


tab_ask, tab_lookup, tab_rank, tab_top = st.tabs(["Ask", "Look up an employer", "Rank my list", "Top employers"])

with tab_ask:
    q = st.text_input("Ask a question", "Does Microsoft Corporation sponsor H-1B?")
    if q:
        show(r.ask(q))

with tab_lookup:
    name = st.text_input("Employer name", "Meta Platforms")
    if name:
        matches = eng.repo.search(name)
        if not matches:
            show(eng.lookup(name))
        else:
            labels = [f"{m.display_name} | tax ID {m.tax_id_last4 or 'not published'} | {m.locations} location(s)"
                      for m in matches]
            pick = st.selectbox(f"{len(matches)} matching employer(s). USCIS lists each separately.", labels)
            show(eng.lookup(name, employer_id=matches[labels.index(pick)].employer_id))

with tab_rank:
    names = st.text_area("One employer per line", "Google LLC\nMicrosoft Corporation\nOracle America Inc\nApple Inc")
    if names.strip():
        show(eng.rank([n.strip() for n in names.splitlines() if n.strip()]))

with tab_top:
    c1, c2, c3 = st.columns(3)
    state = c1.selectbox("State", ["Any", *sorted(US_STATES)])
    sector = c2.selectbox("NAICS sector", ["Any", *sorted(NAICS_SECTORS)])
    limit = c3.slider("How many", 5, 50, 10)
    f = Filters(None, None if state == "Any" else state, None if sector == "Any" else sector)
    show(eng.top(f, limit))
