<img src="assets/banner.svg" width="100%" alt="Cruiser. Which stocks is the news talking about?">

Cruiser reads the financial news, spots the companies in it and ranks the Indian stocks everyone is talking about. Live prices come along for the ride.

![Cruiser ranking companies by how many headlines mention them](assets/cruiser.png)

### The hard part

Headlines rarely use a company's full name. They say Reliance, SBI or TCS. Cruiser looks for a match in three passes.

1. **Full names** such as Tata Motors or Asian Paints.
2. **Tickers and nicknames** such as TCS, ITC and L&T.
3. **Short names** that spaCy tags as a company. Five companies start with Mahindra, so Cruiser picks the one in the Nifty 50. When it can't tell, it stays quiet. "Tata group rallies" matches nobody.

### Run it

```bash
git clone https://github.com/coderprodigy/cruiser-stock-radar
cd cruiser-stock-radar
pip install -r requirements.txt
streamlit run app.py
```

Pick Economic Times, Moneycontrol or your own RSS link. No internet? The sample headlines still work.

### How it works

`radar.py` reads the feed, finds the companies and gets the prices. `app.py` is the screen you see.

**Built with** Python, spaCy, pandas, yfinance and Streamlit.<br>
**Companies** from the NSE Nifty 500 list.

I first built this in 2021 and refreshed it in 2026. It's a fun project and not financial advice. More of my work is at [dilreetsingh.netlify.app](https://dilreetsingh.netlify.app).
