# AI Exposure of Saudi Jobs

## Question
Which occupations are most exposed to generative AI, and how are Saudi men and women spread across the most exposed group?

Exposure measures what AI **could** do. It is **not** a prediction of job losses.

## Dashboard
![Power BI dashboard](images/dashboard.png)

The dashboard lists 13 occupations because four tie at 0.60 for 10th place.

## Sources
| Data | Source |
|---|---|
| AI exposure scores (0 to 1) for 427 occupations | Gmyrek et al. (2025), *Generative AI and Jobs: A Refined Global Index of Occupational Exposure*, ILO Working Paper 140, [data](https://github.com/pgmyrek/2025_GenAI_scores_ISCO08), CC BY 4.0 |
| Employed people by occupation group, nationality and gender (%) | General Authority for Statistics (GASTAT), Labour Market Statistics Q2 2026, table 3-4 |

Changes made to the ILO data: reduced from one row per task to one row per occupation, then averaged by major group.

## Method
1. Keep one row per ISCO-08 occupation from the ILO file and use `mean_score_2025`.
2. Reshape GASTAT table 3-4 from merged Arabic headers into a simple table, with English group names.
3. Average the occupation scores in each ISCO major group and join them to the GASTAT shares.
4. Calculate scenarios: clerical share of workers × 10, 20, 30 or 50%. These are **assumptions, not forecasts**.
5. Run checks. The script stops with a clear error if one fails.

## Findings
1. **Clerical work is the most exposed group.** Its average score is 0.54, and the next highest is professionals at 0.39. Data entry clerks have the highest single score, 0.70.
2. **Saudi women are twice as likely as Saudi men to work in clerical jobs.** The shares are 20.8% of employed Saudi women and 10.4% of employed Saudi men.
3. **The same assumption covers a larger share of Saudi women.** If 10% of clerical jobs were affected, that would equal 2.1% of employed Saudi women, 1.0% of employed Saudi men and 0.5% of all workers.

## Limitations
- The scores are global. They are not specific to Saudi Arabia.
- Group averages are unweighted, so every occupation in a group counts the same, however many people work in it.
- Occupation is not stated for 20% of employed Saudi women (8% of Saudi men), so their real shares may differ.
- The GASTAT figures are survey estimates, for one quarter only.
- Four occupations tie at 0.60 for 10th place in the top 10 chart. The tie is broken by ISCO code, and the other three are listed under the chart.

## How to run
The two original source files are not in this repo. Download them and save them in this folder with these names:

- `Final_Scores_ISCO08_Gmyrek_et_al_2025.xlsx`, from the [ILO data repository](https://github.com/pgmyrek/2025_GenAI_scores_ISCO08)
- `gastat_q2_2026.xlsx`, the Labour Market Statistics Q2 2026 tables from [GASTAT](https://www.stats.gov.sa)

To see the charts only, open `analysis.ipynb`. It needs just `ai_exposure_clean.xlsx`, which is included. To run everything:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python prepare_data.py
jupyter notebook analysis.ipynb
```

`AI Exposure of Saudi Jobs Data.xlsx` (the Power BI data) is optional. If it is present, the script compares its results with it.

## Files
| File | Purpose |
|---|---|
| `prepare_data.py` | Cleans, joins, checks and exports the data |
| `ai_exposure_clean.xlsx` | Clean output |
| `analysis.ipynb` | Three charts with insights |
| `AI Exposure of Saudi Jobs Data.xlsx` | Data behind the Power BI dashboard, used only to compare results |
