"""Reads financial headlines and works out which listed companies they mention."""
import re

import pandas as pd
import requests
import spacy
import yfinance as yf
from bs4 import BeautifulSoup
from spacy.matcher import PhraseMatcher

LEGAL_WORDS = re.compile(r"\b(ltd|limited|corporation|company|co)\b\.?|[.&,()]", re.I)

# What headlines call companies whose NSE symbol is something else.
NICKNAMES = {"SBI": "SBIN", "RIL": "RELIANCE", "L&T": "LT", "HUL": "HINDUNILVR", "M&M": "M&M"}

# First words that are too vague to point at one company.
VAGUE = {"adani", "bank", "bharat", "hindustan", "housing", "indian", "national", "oil", "power", "the"}


def clean(name):
    return " ".join(LEGAL_WORDS.sub(" ", name).lower().split())


def parse_feed(xml):
    """Headlines from an RSS feed. The feed's own title is left out."""
    soup = BeautifulSoup(xml, "xml")
    titles = (item.find("title") for item in soup.find_all(["item", "entry"]))
    return [t.get_text(strip=True) for t in titles if t]


def read_feed(url):
    if not url.startswith(("http://", "https://")):
        raise ValueError("The link should start with http:// or https://")
    reply = requests.get(url, timeout=10, headers={"User-Agent": "cruiser-stock-radar"})
    reply.raise_for_status()
    return parse_feed(reply.content)


class CompanyFinder:
    """Full names first, then tickers such as TCS, then short names such as Reliance."""

    def __init__(self, nifty500="data/ind_nifty500list.csv", nifty50="data/ind_nifty50list.csv"):
        self.nlp = spacy.load("en_core_web_sm")
        self.companies = pd.read_csv(nifty500).drop_duplicates("Symbol").set_index("Symbol")
        self.names = self.companies["Company Name"].map(clean)
        self.big = set(pd.read_csv(nifty50)["Symbol"])
        self.matcher = PhraseMatcher(self.nlp.vocab, attr="LOWER")
        for symbol, name in self.names.items():
            self.matcher.add(symbol, [self.nlp.make_doc(name)])

    def from_short_name(self, text):
        text = clean(text)
        if len(text) < 3 or text in VAGUE:
            return None
        hits = [s for s, name in self.names.items() if (name + " ").startswith(text + " ")]
        if len(hits) > 1:
            # Several companies share the name, so trust the one in the Nifty 50.
            hits = [s for s in hits if s in self.big]
        return hits[0] if len(hits) == 1 else None

    def find(self, headline):
        doc = self.nlp(headline)
        spans = spacy.util.filter_spans(
            [doc[a:b] for _, a, b in self.matcher(doc)]
        )
        found = {self.names[self.names == s.text.lower()].index[0] for s in spans}
        taken = {t.i for s in spans for t in s}
        used = " ".join(t.text for t in doc if t.i in taken)
        for word in re.findall(r"[A-Z][A-Z&]{2,}", headline):
            symbol = NICKNAMES.get(word, word)
            if word not in used and symbol in self.companies.index:
                found.add(symbol)
        for ent in doc.ents:
            if ent.text in NICKNAMES:
                continue
            if ent.label_ in {"ORG", "PERSON", "PRODUCT"} and not taken & {t.i for t in ent}:
                symbol = self.from_short_name(ent.text)
                if symbol:
                    found.add(symbol)
        return found


def mentions(headlines, finder):
    """One row for each company, busiest first."""
    rows = {}
    for headline in headlines:
        for symbol in finder.find(headline):
            rows.setdefault(symbol, []).append(headline)
    table = pd.DataFrame(
        [
            {
                "Company": finder.companies.loc[s, "Company Name"],
                "Symbol": s,
                "Industry": finder.companies.loc[s, "Industry"],
                "Headlines": len(h),
                "Latest": h[0],
            }
            for s, h in rows.items()
        ],
        columns=["Company", "Symbol", "Industry", "Headlines", "Latest"],
    )
    return table.sort_values(["Headlines", "Company"], ascending=[False, True]).reset_index(drop=True)


def price(symbol):
    """Today's numbers from Yahoo Finance, or blanks if it has none."""
    try:
        info = yf.Ticker(symbol + ".NS").fast_info
        return {"Price": info["lastPrice"], "High": info["dayHigh"], "Low": info["dayLow"]}
    except Exception:
        return {"Price": None, "High": None, "Low": None}
