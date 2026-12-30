# Netflix Business Insights (Tasks 1–6)

A Streamlit dashboard consolidating the analysis from the six Netflix data-analysis tasks.

## Included analysis
- Task 1: cleaned dataset structure, nulls, duplicate IDs, and metadata completeness.
- Task 2: Movies vs TV Shows, catalogue additions, audience mix, movie runtime, and TV seasons.
- Task 3: country rankings, market concentration, and country-level format mix.
- Task 4: release-year trends, year-over-year change, decade totals, and TV Show share.
- Task 5: rating distribution, audience segments, format comparisons, and genre analysis.
- Task 6: executive dashboard and actionable catalogue insights.

## Run locally
```bash
pip install -r requirements.txt
streamlit run app.py
```

## Dataset path
The app loads the bundled dataset from `data/cleaned/netflix_cleaned.csv`. Keep this folder structure unchanged when uploading the project to GitHub. No manual upload control is required.

## Notes
The dashboard uses catalogue metadata, not viewing, engagement, revenue, or subscriber data. Genre totals overlap because titles can have multiple genre labels. The dataset ends in September 2021, so 2021 is a partial year.
