- I finished the `get_ratios` function in `week1/tools.py`. It uses `yf.Ticker(ticker).info` and gives back the P/E ratio, the profit margin (in %) and the debt-to-equity ratio. If some data is missing, it gives `None` instead of crashing.
- I ran the agent with Groq (`openai/gpt-oss-120b`) and asked: "Is TCS more profitable than Infosys right now?"

```
Q: Is TCS more profitable than Infosys right now?
  [tool] get_ratios({'ticker': 'TCS.NS'})
  [tool] get_ratios({'ticker': 'INFY.NS'})
{
  "verdict": "Yes, TCS is more profitable than Infosys.",
  "numbers_used": {
    "Infosys_profit_margin_pct": 16.22,
    "TCS_profit_margin_pct": 18.22
  },
  "reasoning": "TCS has a profit margin of 18.22%, which is higher than Infosys's 16.22%, indicating greater profitability."
}
```

## What the LLM got right
- It used my tool for both TCS and Infosys before answering. It did not answer from memory.
- The numbers it gave (18.22% and 16.22%) are the same numbers my tool returned.
- The answer came in the right format: a verdict, the numbers used and a one-line reason.

## Where it can guess or go wrong
- It decided "more profitable" only by looking at profit margin. Other things like total profit or ROE could give a different answer, and it did not tell me why it picked margin.
- My tool also returned P/E and debt-to-equity, but the model did not use them. It chose on its own which numbers mattered.
- The units are different. Profit margin from yfinance is a fraction (like 0.18) but debt-to-equity is already a percentage. A model could mix these up.
- If the prompt does not say
