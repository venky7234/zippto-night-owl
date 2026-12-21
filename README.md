# Zippto Night Owl — late-night delivery unit economics

## What this project includes
- Raw source CSV/JSON files and cleaned order output.
- Data quality audit with before/after treatment.
- Hour-band and city unit economics.
- Customer-level free-delivery experiment readout with Welch tests and 95% confidence intervals.
- Weekly experiment trend, 4-week baseline night-demand forecast and daytime cross-behaviour.
- Streamlit dashboard, SQL, CFO memo and PDF analysis report.

## Reproduce
```bash
pip install -r requirements.txt
python src/run_pipeline.py --input data/raw --output data/processed
streamlit run dashboard/app.py
```
The committed `data/processed` files are the analysis outputs used in the report. The pipeline can regenerate the core cleaned orders file.

## Important data limitations
1. The upload did not contain an items-level table.
2. The brief refers to 12 business questions, but their exact wording and answer key were not supplied. `12_business_questions_provisional.csv` therefore contains analyst-framed provisional questions, not verified answers to the evaluator's hidden list.
3. No sessions/eligible visitor exposures were supplied. Conversion is a proxy: assigned customers with at least one delivered order.
4. Naive timestamps are treated as IST; timestamps ending in `Z` are UTC and shifted +05:30. Mirrored duplicate order pairs validate this interpretation.
5. Duplicate order IDs are deduplicated to one logical order. Refund rows with negative GMV are retained as negative revenue adjustments. Test orders are excluded. Cancelled orders do not incur fulfilment costs.
6. Night is defined as 00:00–03:59 IST. Night store overhead is allocated as ₹2,300 per night-enabled store-night across delivered night orders for that store-night.

## Decision snapshot
Night unit economics are negative under the supplied cost sheet. Free delivery increases observed order frequency, but decreases contribution per assigned customer. See `reports/cfo_memo.pdf` for the CFO recommendation and limitations.

## Project Links

- GitHub Repository: https://github.com/venky7234/zippto-night-owl
- Analysis Report: reports/analysis_report.pdf
- CFO Memo: reports/cfo_memo.pdf
- Dashboard: Add your deployed Streamlit URL here
