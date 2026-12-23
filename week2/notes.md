# Week 2 notes: Titan Company, Annual Report 2025-26

I used Titan's annual report for FY 2025-26. It has 472 pages, which ingest.py turned into 1287 chunks.

## What chunking broke

Normal paragraphs came through well, but tables did not. The column headings often end up far from their numbers, so it is hard to tell which year or item a number belongs to (PDF pages 359 and 419). On page 172, the number 17,440 came out as "17,4 40".

Headers and side labels like "Annual Report 2025-26 Titan Company Limited" repeat inside many chunks and waste space. The rupee sign often shows up as a backtick. Some chunks also start in the middle of a word, for example on pages 124 and 288.

## BM25 vs dense vs hybrid

I wrote 10 questions: exact numbers, questions in different words, and questions about risks and outlook.

| Method | hit@5 | MRR |
|---|---|---|
| BM25 | 50% | 0.162 |
| Dense | 50% | 0.370 |
| Hybrid | 50% | 0.245 |

All three found a right page for only half of the questions. Dense did best because it put the right page higher up. I think this is because it matches meaning and not just the same words.

BM25 was better on exact numbers (3 of 4, against 2 of 4 for dense), but it got none of the 3 reworded questions. Dense got only 1 of those 3, so it is far from perfect. Hybrid did not beat dense here. Since there are only 10 questions, I would not treat these results as final.

## Checking the analyst

I ran the analyst with dense retrieval. It made 6 searches and said "bullish" with 0.9 confidence. The script found no citation problems, but that only means the cited pages were retrieved.

I checked 5 claims against the report. 3 were fully correct and 2 were partly correct.

- Correct: AAA rating from ICRA (p. 422), outlook for FY 2026-27 (p. 173) and geopolitical risk (p. 169).
- Partly correct: revenue up 45% and profit before tax up 50% (p. 375). The consolidated figures are right, but the reasons it gave are not on that page.

The biggest mistake was in the summary. It said cash fell because of debt repayment and that the company was reducing debt. The consolidated statements show the opposite. Cash went up from Rs 407 crore to Rs 873 crore, and borrowings went up from Rs 10,286 crore to Rs 11,378 crore (pages 374 and 378). The script did not catch this because it does not check the summary.

I also noticed that one search asked for FY2023 and FY2024, which was the wrong period, and none of the searches was about cash flow.

## One idea to make it better

I would pull out tables separately, for example with pdfplumber, and make the analyst search the balance sheet and cash flow statement before it says anything about cash or debt. A check on the numbers in the summary would also help.
