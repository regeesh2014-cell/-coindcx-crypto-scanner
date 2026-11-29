# CoinDCX Free Mobile Momentum Scanner (Starter)

This is a free, read-only Streamlit web app for iPhone/mobile browsers. It reads CoinDCX's public spot ticker endpoint:
`https://api.coindcx.com/exchange/ticker`

## Included
- Mobile-friendly dashboard
- Top 10 observed bullish and bearish pairs
- Early-momentum watchlist (heuristic, not a prediction)
- Rolling 5/15/30/60-minute price changes from the time the app starts
- CSV export and a prompt to paste into your existing ChatGPT app
- No OpenAI API key, CoinDCX credentials, or trading permissions

## Important
The rolling windows start collecting when the app session starts. Leave the dashboard open for at least 60 minutes to populate all periods. Free hosting can sleep or restart, clearing the in-memory history. This starter does not claim guaranteed 24/7 uptime.

The app does not yet calculate short-term volume acceleration, RSI, MACD, VWAP, order-book imbalance, or real breakout probabilities. It deliberately avoids presenting these as if they were measured.

## Run locally (free)
1. Install Python 3.10 or newer.
2. Extract this ZIP.
3. Open a terminal in the extracted folder.
4. Run:
   `pip install -r requirements.txt`
5. Run:
   `streamlit run app.py`
6. Open the local address shown by Streamlit.

## Put it online for iPhone access (free-tier availability/limits may change)
1. Create a GitHub account and a new public repository.
2. Upload `app.py` and `requirements.txt`.
3. In Streamlit Community Cloud, connect GitHub and deploy the repository, selecting `app.py`.
4. Open the deployed app URL in Safari on your iPhone.
5. In Safari, tap Share -> Add to Home Screen.

No API key is needed for the public ticker endpoint. Do not add CoinDCX trading credentials.

## Data source
CoinDCX API documentation: https://docs.coindcx.com/
Public ticker endpoint documented as `GET /exchange/ticker`.
