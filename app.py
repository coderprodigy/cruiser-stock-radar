import pathlib

import pandas as pd
import streamlit as st

import radar

SAMPLE = "Sample headlines"
FEEDS = {
    "Economic Times": "https://economictimes.indiatimes.com/markets/stocks/rssfeeds/2146842.cms",
    "Moneycontrol": "https://www.moneycontrol.com/rss/buzzingstocks.xml",
    "My own link": "",
    SAMPLE: "",
}

st.set_page_config(page_title="Cruiser", page_icon="⚡", layout="wide")


@st.cache_resource
def finder():
    return radar.CompanyFinder()


@st.cache_data(ttl=300)
def headlines_from(url):
    return radar.read_feed(url)


@st.cache_data(ttl=300)
def price(symbol):
    return radar.price(symbol)


st.title("⚡ Cruiser")
st.caption("Point it at the news and see which Indian stocks everyone is talking about.")

source = st.segmented_control("News from", list(FEEDS), default="Economic Times") or SAMPLE
if source == SAMPLE:
    headlines = radar.parse_feed(pathlib.Path("data/sample_feed.xml").read_bytes())
    st.info("These headlines are made up so you can try the app offline. There are no live prices here.")
else:
    url = FEEDS[source] or st.text_input("RSS link")
    if not url:
        st.stop()
    try:
        headlines = headlines_from(url)
    except Exception:
        st.error("Could not read that feed. Check the link, or try the sample headlines.")
        st.stop()

table = radar.mentions(headlines, finder())

a, b, c = st.columns(3)
a.metric("Headlines read", len(headlines))
b.metric("Companies found", len(table))
c.metric("Most talked about", table["Company"][0].replace(" Ltd.", "") if len(table) else "Nobody yet")

if len(table):
    if source != SAMPLE:
        with st.spinner("Getting prices"):
            table = table.join(pd.DataFrame([price(s) for s in table["Symbol"]]))
    st.dataframe(
        table,
        width="stretch",
        hide_index=True,
        column_config={
            "Headlines": st.column_config.ProgressColumn(
                format="%d", min_value=0, max_value=int(table["Headlines"].max())
            ),
            **{k: st.column_config.NumberColumn(format="₹%.2f") for k in ["Price", "High", "Low"]},
        },
    )
else:
    st.write("None of these headlines mention a Nifty 500 company.")

with st.expander("Every headline"):
    for headline in headlines:
        st.write("•", headline)
