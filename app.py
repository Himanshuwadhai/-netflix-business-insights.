import os
import calendar
from pathlib import Path
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(
    page_title="Netflix Business Insights",
    page_icon="📊",
    layout="wide",
)

# Clean, presentation-focused layout: only charts and business insights appear.
st.markdown("""
<style>
    .block-container {padding-top: 1.6rem; padding-bottom: 2rem;}
    h1, h2, h3 {color: #e50914;}
    [data-testid="stSidebar"] {background: #111827;}
</style>
""", unsafe_allow_html=True)

st.title("Netflix Business Insights Dashboard")
st.caption("Catalogue analysis based on the cleaned Netflix dataset")

CHART_HEIGHT = 540
CHART_CONFIG = {"staticPlot": True, "displayModeBar": False, "responsive": True}
def show_chart(figure, key):
    figure.update_layout(height=CHART_HEIGHT, transition={"duration": 0}, autosize=True,
                         margin=dict(t=75, b=55, l=45, r=30), font=dict(size=14),
                         title_font=dict(size=21))
    st.plotly_chart(figure, use_container_width=True, config=CHART_CONFIG, key=key, theme=None)


# The cleaned CSV is bundled with this project and loads automatically.
# An optional upload is retained only as a fallback for a replacement dataset.
PROJECT_DIR = Path(__file__).resolve().parent

# Streamlit Cloud can start the app with a different working directory or
# with the app file inside a subfolder. Check both locations and their parents.
def find_bundled_dataset():
    roots = [PROJECT_DIR, Path.cwd()]
    roots.extend(list(PROJECT_DIR.parents)[:3])
    roots.extend(list(Path.cwd().parents)[:3])
    checked = []
    seen = set()
    for root in roots:
        root = root.resolve()
        if root in seen:
            continue
        seen.add(root)
        for relative in (
            Path("data/cleaned/netflix_cleaned.csv"),
            Path("netflix_cleaned.csv"),
            Path("data/netflix_cleaned.csv"),
        ):
            candidate = root / relative
            checked.append(str(candidate))
            if candidate.is_file():
                return candidate, checked
    return None, checked

default_path, checked_paths = find_bundled_dataset()
@st.cache_data
def load_data(path):
    if path and os.path.exists(path):
        data = pd.read_csv(path)
    else:
        return None

    data.columns = data.columns.str.strip()
    if "date_added" in data.columns:
        data["date_added"] = pd.to_datetime(data["date_added"], errors="coerce")
        if "year_added" not in data.columns:
            data["year_added"] = data["date_added"].dt.year
        if "month_added" not in data.columns:
            data["month_added"] = data["date_added"].dt.month_name()

    if "country" in data.columns:
        data["country"] = data["country"].fillna("Unknown").astype(str).str.strip()
    if "rating" in data.columns:
        data["rating"] = data["rating"].fillna("Not Rated").astype(str).str.strip()

    if "audience" not in data.columns and "rating" in data.columns:
        audience_map = {
            "G": "Kids", "TV-Y": "Kids", "TV-G": "Kids",
            "TV-Y7": "Older Kids", "TV-Y7-FV": "Older Kids",
            "PG": "Older Kids", "TV-PG": "Older Kids",
            "PG-13": "Teens", "TV-14": "Teens",
            "R": "Adults", "TV-MA": "Adults", "NC-17": "Adults",
            "NR": "Not Rated", "UR": "Not Rated", "Not Rated": "Not Rated",
        }
        data["audience"] = data["rating"].map(audience_map).fillna("Not Rated")

    if "duration_value" not in data.columns and "duration" in data.columns:
        data["duration_value"] = pd.to_numeric(
            data["duration"].astype(str).str.extract(r"(\d+)")[0], errors="coerce"
        )
    if "duration_value" in data.columns:
        data["duration_value"] = pd.to_numeric(data["duration_value"], errors="coerce")

    required = ["type", "release_year", "country", "rating", "listed_in"]
    missing = [col for col in required if col not in data.columns]
    if missing:
        raise ValueError("The cleaned dataset is missing required columns: " + ", ".join(missing))
    return data

try:
    df = load_data(str(default_path) if default_path else None)
except Exception as exc:
    st.error(f"Could not read the dataset: {exc}")
    st.stop()

if df is None:
    st.error("The bundled Netflix CSV could not be located in the app or repository folders.")
    st.info(
        "Keep the file at `data/cleaned/netflix_cleaned.csv` in the GitHub repository. "
        "The app also checks the repository root for `netflix_cleaned.csv`."
    )
    with st.expander("Show locations checked"):
        for checked in checked_paths:
            st.code(checked, language=None)
    st.warning("Add `data/cleaned/netflix_cleaned.csv` to the GitHub repository, then redeploy.")
    st.stop()

df = df.copy()
df["type"] = df["type"].astype(str).str.strip().replace({"TV show": "TV Show"})
df["release_year"] = pd.to_numeric(df["release_year"], errors="coerce")
df["year_added"] = pd.to_numeric(
    df["year_added"] if "year_added" in df.columns else pd.Series(index=df.index, dtype="float"),
    errors="coerce",
)
df["country"] = df["country"].fillna("Unknown").astype(str)
df["rating"] = df["rating"].fillna("Not Rated").astype(str)
df["listed_in"] = df["listed_in"].fillna("").astype(str)
df["audience"] = df.get("audience", pd.Series("Not Rated", index=df.index)).fillna("Not Rated")
df["duration_value"] = pd.to_numeric(
    df.get("duration_value", pd.Series(index=df.index, dtype="float")), errors="coerce"
)

total_titles = len(df)
if total_titles == 0:
    st.warning("The uploaded dataset contains no rows.")
    st.stop()

movies = df[df["type"].str.lower() == "movie"]
tv_shows = df[df["type"].str.lower() == "tv show"]
movie_pct = len(movies) / total_titles * 100
tv_pct = len(tv_shows) / total_titles * 100

# -------------------- CHARTS --------------------
st.caption("Data source: data/cleaned/netflix_cleaned.csv")
st.header("Catalogue overview")
c1, c2 = st.columns(2)

with c1:
    type_counts = df["type"].value_counts().rename_axis("Content type").reset_index(name="Titles")
    fig = px.pie(type_counts, names="Content type", values="Titles",
                 hole=0.48, title="Movies vs TV Shows",
                 color_discrete_sequence=["#E50914", "#64748B", "#F59E0B"])
    fig.update_layout(legend_title_text="", margin=dict(t=60, b=15, l=15, r=15))
    show_chart(fig, "chart_1")

with c2:
    yearly = (df.dropna(subset=["year_added"])
              .groupby(["year_added", "type"]).size().reset_index(name="Titles"))
    if not yearly.empty:
        fig = px.line(yearly, x="year_added", y="Titles", color="type", markers=True,
                      title="Titles Added to Netflix by Year",
                      labels={"year_added": "Year added", "Titles": "Number of titles"},
                      color_discrete_sequence=["#E50914", "#64748B"])
        show_chart(fig, "chart_2")

c1, c2 = st.columns(2)
with c1:
    audience_counts = df["audience"].value_counts().rename_axis("Audience").reset_index(name="Titles")
    fig = px.bar(audience_counts, x="Audience", y="Titles", title="Catalogue by Audience Group",
                 color="Audience", color_discrete_sequence=px.colors.sequential.Reds_r)
    fig.update_layout(showlegend=False)
    show_chart(fig, "chart_3")
with c2:
    rating_counts = df["rating"].value_counts().head(8).rename_axis("Rating").reset_index(name="Titles")
    fig = px.bar(rating_counts, x="Rating", y="Titles", title="Most Common Content Ratings",
                 color_discrete_sequence=["#E50914"])
    show_chart(fig, "chart_4")

st.header("Countries and genres")
known_countries = df[df["country"].str.strip().ne("") & df["country"].str.lower().ne("unknown")]
country_counts = known_countries["country"].value_counts().head(10).rename_axis("Country").reset_index(name="Titles")
genre_values = []
for value in df["listed_in"]:
    genre_values.extend([x.strip() for x in value.split(",") if x.strip()])
genre_counts = pd.Series(genre_values).value_counts().head(10).rename_axis("Genre").reset_index(name="Titles")
c1, c2 = st.columns(2)
with c1:
    if not country_counts.empty:
        fig = px.bar(country_counts.sort_values("Titles"), x="Titles", y="Country", orientation="h",
                     title="Top 10 Countries by Catalogue Titles",
                     color_discrete_sequence=["#E50914"])
        show_chart(fig, "chart_5")
with c2:
    if not genre_counts.empty:
        fig = px.bar(genre_counts.sort_values("Titles"), x="Titles", y="Genre", orientation="h",
                     title="Top 10 Genres",
                     color_discrete_sequence=["#E50914"])
        show_chart(fig, "chart_6")

st.header("Release timing and content length")
c1, c2 = st.columns(2)
with c1:
    if "month_added" in df.columns:
        month_order = list(calendar.month_name)[1:]
        month_counts = df["month_added"].value_counts().reindex(month_order, fill_value=0)
        month_frame = month_counts.rename_axis("Month").reset_index(name="Titles")
        fig = px.bar(month_frame, x="Month", y="Titles", title="Titles Added by Month",
                     category_orders={"Month": month_order},
                     color_discrete_sequence=["#E50914"])
        fig.update_xaxes(tickangle=35)
        show_chart(fig, "chart_7")
with c2:
    movie_lengths = movies["duration_value"].dropna()
    if not movie_lengths.empty:
        fig = px.histogram(movie_lengths, x="duration_value", nbins=30,
                           title="Movie Runtime Distribution",
                           labels={"duration_value": "Runtime (minutes)"},
                           color_discrete_sequence=["#E50914"])
        show_chart(fig, "chart_8")

# -------------------- BUSINESS INSIGHTS --------------------
st.header("Business insights")
st.markdown("""
<style>
.insight-card {background: rgba(229, 9, 20, 0.07); border-left: 6px solid #E50914;
 border-radius: 10px; padding: 22px 26px; margin: 14px 0; font-size: 22px; line-height: 1.7;}
.insight-card strong {font-size: 23px;}
</style>
""", unsafe_allow_html=True)

insights = []
if len(movies) + len(tv_shows):
    insights.append(
        f"**Content mix:** Movies account for **{movie_pct:.1f}%** of the catalogue and "
        f"TV Shows account for **{tv_pct:.1f}%**."
    )

if not country_counts.empty and len(known_countries):
    top_country = country_counts.iloc[0]["Country"]
    top_country_share = (known_countries["country"].eq(top_country).sum() / len(known_countries)) * 100
    insights.append(
        f"**Geographic concentration:** **{top_country}** is the most represented country "
        f"({top_country_share:.1f}% of records with a known country)."
    )
if not genre_counts.empty:
    top_genres = ", ".join(genre_counts["Genre"].head(3).tolist())
    insights.append(f"**Genre mix:** The three most frequent genres are **{top_genres}**.")

if not rating_counts.empty:
    top_rating = rating_counts.iloc[0]["Rating"]
    insights.append(f"**Audience targeting:** **{top_rating}** is the most common content rating.")

if not yearly.empty:
    annual_total = yearly.groupby("year_added")["Titles"].sum().sort_index()
    peak_year = int(annual_total.idxmax())
    peak_count = int(annual_total.max())
    insights.append(
        f"**Catalogue additions:** The largest number of titles was added in **{peak_year}** "
        f"(**{peak_count:,} titles**)."
    )
if not movie_lengths.empty:
    insights.append(
        f"**Movie duration:** Average movie runtime is **{movie_lengths.mean():.0f} minutes** "
        f"(median **{movie_lengths.median():.0f} minutes**)."
    )

if not insights:
    st.info("Not enough data to generate business insights.")
else:
    for item in insights:
        st.markdown(f'<div class="insight-card">{item}</div>', unsafe_allow_html=True)

st.caption("Note: Catalogue availability does not represent viewership, popularity, or engagement.")
