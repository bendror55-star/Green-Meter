
# Green Meter

A super-simple Streamlit app to check the history of a stock:
- Count **green/red days** for last 5 trading days, last month, year, or up to 5 years
- Choose how to define green (Close vs **Previous Close** or Close vs **Open**)
- Sort and export a table of daily **% moves**
- See **top up/down** days in the selected range
- Clean UI, runs locally. Data from Yahoo Finance via `yfinance`

## Quick start

1. **Install Python 3.10+** (if you haven’t).
2. Open a terminal in this folder and run:
   ```bash
   pip install -r requirements.txt
   streamlit run app.py
   ```
3. Your browser will open at `http://localhost:8501`.

## Notes

- This is for information/education only — not investment advice.
- Pre/post market toggle includes extended data when available.
- If you need additional ranges or multiple tickers, see the TODOs in `app.py`.
