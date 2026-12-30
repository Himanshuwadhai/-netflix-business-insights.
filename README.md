# Netflix Business Insights Dashboard

The dashboard automatically loads the cleaned Netflix dataset included in this repository. No manual CSV upload is needed when the app opens.

## Required GitHub structure

```text
repository/
├── Netflix_Task6_with_Streamlit.py
├── app.py
├── requirements.txt
└── data/
    └── cleaned/
        └── netflix_cleaned.csv
```

## Streamlit Community Cloud

1. Upload/commit all files and the `data/cleaned/netflix_cleaned.csv` file to GitHub.
2. In Streamlit Community Cloud, choose `Netflix_Task6_with_Streamlit.py` as the main file.
3. Deploy or reboot the app after the commit completes.
4. Keep `requirements.txt` in the repository root so Streamlit Cloud installs Streamlit, Pandas, Plotly and Matplotlib.

The dashboard's existing charts and business-insight sections are preserved. Plotly charts remain interactive as in the existing version. The sidebar upload is optional and can be used only if you want to temporarily load a different cleaned CSV.

## Run locally

```bash
pip install -r requirements.txt
streamlit run Netflix_Task6_with_Streamlit.py
```
