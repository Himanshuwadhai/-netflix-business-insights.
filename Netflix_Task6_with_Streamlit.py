from pathlib import Path
import pandas as pd
import streamlit as st
import plotly.express as px
import plotly.graph_objects as go

# ------------------------------------------------------------
# Netflix Business Insights | Tasks 1–6
# ------------------------------------------------------------
st.set_page_config(page_title="Netflix Business Insights", page_icon="🎬", layout="wide", initial_sidebar_state="expanded")

RED = "#E50914"
RED_DARK = "#B20710"
BG = "#090909"
PANEL = "#171717"
PANEL_2 = "#222222"
WHITE = "#F5F5F1"
MUTED = "#B3B3B3"
PALETTE = [RED, "#F5F5F1", "#777777", "#B20710", "#D94B55", "#A7A7A7", "#5B5B5B"]

st.markdown(f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800;900&display=swap');
html, body, [class*="css"] {{ font-family: Inter, sans-serif; }}
.stApp {{ background: {BG}; color: {WHITE}; }}
[data-testid="stSidebar"] {{ background: #111111; border-right: 1px solid #292929; }}
[data-testid="stHeader"] {{ background: rgba(9,9,9,0.96); }}
.block-container {{ padding-top: 1.35rem; padding-bottom: 3rem; max-width: 1500px; }}
.hero {{ padding: 1.4rem 1.6rem 1.25rem; border-radius: 15px; background: linear-gradient(110deg,#1b1b1b 0%,#101010 65%,#25080b 100%); border: 1px solid #333; margin-bottom: 1.2rem; }}
.hero-kicker {{ color: {RED}; font-weight: 800; letter-spacing: .18em; font-size: .75rem; text-transform: uppercase; }}
.hero-title {{ font-size: clamp(2rem,4vw,3.25rem); line-height: 1.08; font-weight: 900; color: {WHITE}; margin: .25rem 0 .45rem; }}
.hero-sub {{ color: #c9c9c9; font-size: .95rem; margin: 0; }}
.section-title {{ font-size: 1.25rem; font-weight: 800; margin: 1.25rem 0 .2rem; color: {WHITE}; }}
.section-note {{ color: {MUTED}; font-size: .84rem; margin: 0 0 .65rem; }}
.kpi {{ background: linear-gradient(145deg,#1d1d1d,#121212); border: 1px solid #333; border-top: 3px solid {RED}; padding: 1rem 1.1rem; border-radius: 12px; min-height: 108px; }}
.kpi-label {{ color: #bdbdbd; font-size: .76rem; font-weight: 600; text-transform: uppercase; letter-spacing: .07em; }}
.kpi-value {{ color: {WHITE}; font-size: 1.8rem; font-weight: 900; margin-top: .22rem; }}
.kpi-help {{ color: #a6a6a6; font-size: .73rem; margin-top: .1rem; }}
.insight {{ background: #171717; border: 1px solid #303030; border-left: 4px solid {RED}; padding: .8rem 1rem; border-radius: 8px; margin: .45rem 0; color: #e7e7e7; font-size: .9rem; }}
.small-muted {{ color: #a8a8a8; font-size: .78rem; }}
div[data-testid="stTabs"] button {{ color: #ddd; font-weight: 700; }}
div[data-testid="stTabs"] button[aria-selected="true"] {{ color: white; border-bottom-color: {RED}; }}
.stSelectbox label, .stMultiSelect label, .stSlider label {{ color: #eee !important; }}
hr {{ border-color: #333; }}
</style>
""", unsafe_allow_html=True)

DATA_PATHS = [Path("data/cleaned/netflix_cleaned.csv"), Path(__file__).parent / "data/cleaned/netflix_cleaned.csv", Path("netflix_cleaned.csv")]
DATA_PATH = next((p for p in DATA_PATHS if p.exists()), None)
if DATA_PATH is None:
    st.error("The bundled dataset was not found. Keep data/cleaned/netflix_cleaned.csv beside app.py in the repository.")
    st.stop()

@st.cache_data(show_spinner="Loading the bundled Netflix dataset…")
def load_data(path: str):
    data = pd.read_csv(path)
    for col in ["release_year", "year_added", "duration_value"]:
        if col in data.columns:
            data[col] = pd.to_numeric(data[col], errors="coerce")
    if "date_added" in data.columns:
        data["date_added"] = pd.to_datetime(data["date_added"], errors="coerce")
    return data

df = load_data(str(DATA_PATH))
required = {"show_id", "type", "title", "country", "release_year", "rating", "listed_in", "year_added", "month_added", "duration_value", "duration_unit", "audience"}
missing = required - set(df.columns)
if missing:
    st.error("Dataset is missing required columns: " + ", ".join(sorted(missing)))
    st.stop()

# Shared prepared tables
TOTAL = len(df)
movies = df[df["type"].eq("Movie")].copy()
tv = df[df["type"].eq("TV Show")].copy()
type_counts = df["type"].value_counts()
known = df[df["country"].fillna("Unknown").ne("Unknown")].copy()
country_counts = known["country"].value_counts()
country_type = known.groupby(["country", "type"]).size().unstack(fill_value=0)
for c in ["Movie", "TV Show"]:
    if c not in country_type.columns: country_type[c] = 0
country_type["Total"] = country_type["Movie"] + country_type["TV Show"]
country_type["TV Share %"] = country_type["TV Show"] / country_type["Total"].replace(0, pd.NA) * 100
rating_counts = df["rating"].fillna("Unknown").value_counts()
genre_entries = df["listed_in"].fillna("").str.split(",").explode().str.strip()
genre_entries = genre_entries[genre_entries.ne("")]
genre_counts = genre_entries.value_counts()
audience_counts = df["audience"].fillna("Unknown").value_counts()

# Theme functions
def style_fig(fig, height=470, title=None):
    """Apply the fixed, high-contrast Netflix chart style to every Plotly figure."""
    fig.update_layout(
        template="plotly_dark", height=height, paper_bgcolor=PANEL, plot_bgcolor=PANEL,
        font=dict(family="Inter, sans-serif", color=WHITE, size=13),
        title=dict(text=title or "", x=0.025, xanchor="left", y=0.97, yanchor="top",
                   font=dict(size=19, color="#FFFFFF")),
        margin=dict(l=30, r=30, t=76, b=48),
        legend=dict(bgcolor="rgba(0,0,0,0)", orientation="h", y=1.02, x=1,
                    xanchor="right", font=dict(color="#FFFFFF", size=12)),
        hoverlabel=dict(bgcolor="#242424", bordercolor=RED, font_color="#FFFFFF"),
        uniformtext_minsize=11, uniformtext_mode="hide"
    )
    # Make chart labels, numbers, axes and annotations readable on the dark panel.
    fig.update_xaxes(showgrid=True, gridcolor="#383838", zerolinecolor="#666666",
                     title_font=dict(size=12, color="#FFFFFF"),
                     tickfont=dict(size=11, color="#F5F5F1"), automargin=True)
    fig.update_yaxes(showgrid=True, gridcolor="#383838", zerolinecolor="#666666",
                     title_font=dict(size=12, color="#FFFFFF"),
                     tickfont=dict(size=11, color="#F5F5F1"), automargin=True)
    fig.update_traces(textfont=dict(color="#FFFFFF", size=12))
    fig.update_annotations(font=dict(color="#FFFFFF", size=12))
    return fig

def section(title, note=""):
    st.markdown(f'<div class="section-title">{title}</div><div class="section-note">{note}</div>', unsafe_allow_html=True)

def kpi(label, value, help_text=""):
    st.markdown(f'<div class="kpi"><div class="kpi-label">{label}</div><div class="kpi-value">{value}</div><div class="kpi-help">{help_text}</div></div>', unsafe_allow_html=True)

def insight(text):
    st.markdown(f'<div class="insight">{text}</div>', unsafe_allow_html=True)

def pct(n, d):
    return (n / d * 100) if d else 0

# Sidebar filters
st.sidebar.markdown(f"<div style='color:{RED};font-size:1.65rem;font-weight:900'>NETFLIX</div><div style='color:#bbb;font-size:.8rem;margin-bottom:1rem'>BUSINESS INSIGHTS · TASKS 1–6</div>", unsafe_allow_html=True)
st.sidebar.markdown("### Explore the catalogue")
types_selected = st.sidebar.multiselect("Content type", options=sorted(df["type"].dropna().unique()), default=sorted(df["type"].dropna().unique()))
year_min = int(df["release_year"].min())
year_max = int(df["release_year"].max())
year_range = st.sidebar.slider("Release year", year_min, year_max, (max(year_min, 2000), year_max))
filtered = df[df["type"].isin(types_selected) & df["release_year"].between(year_range[0], year_range[1])].copy()
st.sidebar.caption(f"Showing {len(filtered):,} of {TOTAL:,} titles. Global task results remain based on the full dataset unless stated otherwise.")

st.markdown(f"""<div class="hero"><div class="hero-kicker">Streaming catalogue intelligence · Tasks 1–6</div><div class="hero-title">NETFLIX BUSINESS<br>INSIGHTS</div><p class="hero-sub">A complete view of catalogue composition, country contribution, release patterns, audience ratings and genre strategy.</p></div>""", unsafe_allow_html=True)

# Global headline KPIs
c1,c2,c3,c4,c5 = st.columns(5)
with c1: kpi("Total titles", f"{TOTAL:,}", "Cleaned catalogue records")
with c2: kpi("Movies", f"{len(movies):,}", f"{pct(len(movies),TOTAL):.1f}% of catalogue")
with c3: kpi("TV shows", f"{len(tv):,}", f"{pct(len(tv),TOTAL):.1f}% of catalogue")
with c4: kpi("Known countries", f"{known['country'].nunique():,}", f"{len(df)-len(known):,} unknown-country titles")
with c5: kpi("Genre tags", f"{len(genre_entries):,}", f"{genre_counts.nunique() if False else genre_counts.size:,} distinct genres")

TABS = st.tabs(["Executive overview", "Content mix · Task 2", "Countries · Task 3", "Release trends · Task 4", "Ratings & genres · Task 5", "Data quality · Task 1"])

# TAB 1
with TABS[0]:
    section("Catalogue at a glance", "The main distribution and operating signals across the complete cleaned dataset.")
    left,right = st.columns([1.05,1.4])
    with left:
        fig = px.pie(names=type_counts.index, values=type_counts.values, hole=.62, color=type_counts.index, color_discrete_map={"Movie":RED,"TV Show":"#777777"})
        fig.update_traces(textposition="inside", textinfo="percent+label", marker=dict(line=dict(color=PANEL,width=3)))
        st.plotly_chart(style_fig(fig,430,"Catalogue composition"), use_container_width=True, config={"displayModeBar":False,"staticPlot":True})
    with right:
        yearly_added = df.groupby(["year_added","type"]).size().reset_index(name="Titles")
        yearly_added = yearly_added[yearly_added["year_added"].between(2014,2021)]
        fig = px.line(yearly_added, x="year_added", y="Titles", color="type", markers=True, color_discrete_map={"Movie":RED,"TV Show":"#BDBDBD"})
        fig.update_layout(xaxis_title="Year added to Netflix", yaxis_title="Titles added", legend_title="")
        st.plotly_chart(style_fig(fig,430,"Catalogue additions by year · 2014–2021"), use_container_width=True, config={"displayModeBar":False,"staticPlot":True})
    section("Executive business insights", "Calculated from the same cleaned dataset used in the submitted notebooks.")
    top_country = country_counts.index[0] if len(country_counts) else "N/A"
    top5_share = pct(country_counts.head(5).sum(),len(known))
    peak_added = df["year_added"].value_counts().idxmax()
    peak_added_n = int(df["year_added"].value_counts().max())
    adult_share = pct(audience_counts.get("Adults",0),TOTAL)
    one_season = pct((tv["duration_value"]==1).sum(),len(tv))
    insight(f"**Content balance:** Movies account for {pct(len(movies),TOTAL):.1f}% of titles, around {len(movies)/max(len(tv),1):.2f} times the TV-show catalogue. This means the catalogue is movie-led by title count.")
    insight(f"**Country concentration:** {top_country} is the largest country contributor with {country_counts.iloc[0]:,} titles. The five largest country entries represent {top5_share:.1f}% of known-country records, showing a concentration in major markets.")
    insight(f"**Addition activity:** {peak_added} is the busiest year of Netflix additions in this dataset ({peak_added_n:,} titles). This measures when titles were added, not when they were originally released.")
    insight(f"**Audience profile:** Adults represent {adult_share:.1f}% of titles under the notebook's rating-to-audience mapping. This is a catalogue classification signal, not measured viewer demand.")
    insight(f"**TV format:** {one_season:.1f}% of TV Shows have one season, highlighting the importance of short-run and limited-season formats in the catalogue snapshot.")
    st.caption("Interpretation note: catalogue availability is not the same as streaming views, engagement, revenue or customer preference.")

# TAB 2
with TABS[1]:
    section("Content type analysis", "Task 2: compare Movies and TV Shows, their shares, durations and addition patterns.")
    a,b = st.columns(2)
    with a:
        tc = type_counts.rename_axis("Content type").reset_index(name="Titles")
        fig=px.bar(tc,x="Content type",y="Titles",color="Content type",text="Titles",color_discrete_map={"Movie":RED,"TV Show":"#777777"})
        fig.update_traces(texttemplate="%{text:,}",textposition="outside",cliponaxis=False)
        fig.update_layout(showlegend=False,yaxis_title="Number of titles",xaxis_title="")
        st.plotly_chart(style_fig(fig,450,"Movies vs TV Shows"),use_container_width=True,config={"displayModeBar":False,"staticPlot":True})
    with b:
        aud = df.groupby(["audience","type"]).size().reset_index(name="Titles")
        aud["Share within format %"] = aud.apply(lambda r: pct(r["Titles"],len(movies) if r["type"]=="Movie" else len(tv)),axis=1)
        fig=px.bar(aud,x="audience",y="Share within format %",color="type",barmode="group",text_auto=".1f",color_discrete_map={"Movie":RED,"TV Show":"#999999"})
        fig.update_layout(xaxis_title="Audience category",yaxis_title="Share within each format (%)",legend_title="")
        st.plotly_chart(style_fig(fig,450,"Audience mix by content format"),use_container_width=True,config={"displayModeBar":False,"staticPlot":True})
    a,b = st.columns(2)
    with a:
        movie_duration=movies[movies["duration_unit"].str.lower().eq("min")]["duration_value"].dropna()
        fig=px.histogram(movie_duration,x=movie_duration,nbins=30,color_discrete_sequence=[RED])
        fig.update_layout(xaxis_title="Movie runtime (minutes)",yaxis_title="Number of movies")
        st.plotly_chart(style_fig(fig,430,"Movie runtime distribution"),use_container_width=True,config={"displayModeBar":False,"staticPlot":True})
    with b:
        season_counts=tv["duration_value"].value_counts().sort_index().reset_index()
        season_counts.columns=["Seasons","TV Shows"]
        fig=px.bar(season_counts,x="Seasons",y="TV Shows",text="TV Shows",color_discrete_sequence=[RED])
        fig.update_traces(textposition="outside",cliponaxis=False)
        fig.update_layout(xaxis_title="Number of seasons",yaxis_title="TV show titles")
        st.plotly_chart(style_fig(fig,430,"TV shows by number of seasons"),use_container_width=True,config={"displayModeBar":False,"staticPlot":True})
    avg_runtime=movie_duration.mean() if len(movie_duration) else 0
    median_runtime=movie_duration.median() if len(movie_duration) else 0
    single_season=int((tv["duration_value"]==1).sum())
    insight(f"**Movie runtime:** Average runtime is {avg_runtime:.1f} minutes and median runtime is {median_runtime:.0f} minutes. The median is less affected by unusually long titles than the average.")
    insight(f"**Single-season TV:** {single_season:,} TV Shows ({pct(single_season,len(tv)):.1f}%) have one season. The catalogue therefore contains a substantial share of compact series.")
    insight(f"**Format comparison:** Adults make up {pct((movies['audience']=='Adults').sum(),len(movies)):.1f}% of Movies and {pct((tv['audience']=='Adults').sum(),len(tv)):.1f}% of TV Shows in the audience mapping.")

# TAB 3
with TABS[2]:
    section("Country-wise catalogue analysis", "Task 3: title contribution, market concentration and the Movies/TV Shows mix across countries.")
    topn=st.selectbox("Countries to display",[5,10,15],index=1,key="country_topn")
    top=country_counts.head(topn).rename_axis("Country").reset_index(name="Titles")
    a,b=st.columns([1.2,1])
    with a:
        fig=px.bar(top.sort_values("Titles"),x="Titles",y="Country",orientation="h",text="Titles",color="Titles",color_continuous_scale=[[0,"#5a1015"],[1,RED]])
        fig.update_traces(texttemplate="%{text:,}",textposition="outside",cliponaxis=False)
        fig.update_layout(coloraxis_showscale=False,xaxis_title="Titles",yaxis_title="")
        st.plotly_chart(style_fig(fig,520,f"Top {topn} countries by title count"),use_container_width=True,config={"displayModeBar":False,"staticPlot":True})
    with b:
        top_mix=country_type.loc[country_type.index.intersection(country_counts.head(topn).index)].reset_index()
        mix_long=top_mix.melt(id_vars="country",value_vars=["Movie","TV Show"],var_name="Content type",value_name="Titles")
        fig=px.bar(mix_long,x="country",y="Titles",color="Content type",barmode="group",color_discrete_map={"Movie":RED,"TV Show":"#999999"})
        fig.update_layout(xaxis_title="Country",yaxis_title="Titles",legend_title="")
        st.plotly_chart(style_fig(fig,520,f"Movie and TV Show counts · top {topn}"),use_container_width=True,config={"displayModeBar":False,"staticPlot":True})
    top5_share=pct(country_counts.head(5).sum(),len(known))
    top10_share=pct(country_counts.head(10).sum(),len(known))
    small_countries=int((country_counts<10).sum())
    max_tv=country_type["TV Share %"].idxmax()
    min_tv=country_type["TV Share %"].idxmin()
    insight(f"**Market concentration:** Top five country entries contribute {top5_share:.1f}% and top ten contribute {top10_share:.1f}% of known-country titles. This concentration should be considered when discussing geographic catalogue diversity.")
    insight(f"**Largest market:** {country_counts.index[0]} leads with {country_counts.iloc[0]:,} titles ({pct(country_counts.iloc[0],len(known)):.1f}% of known-country records).")
    insight(f"**Different format strategies:** {max_tv} has the highest TV Show share among known countries ({country_type.loc[max_tv,'TV Share %']:.1f}%), while {min_tv} has the lowest ({country_type.loc[min_tv,'TV Share %']:.1f}%).")
    insight(f"**Long-tail markets:** {small_countries} of {len(country_counts)} known countries have fewer than 10 titles. Country-level counts are based on the dataset's single country field, as in the supplied Task 3 notebook.")
    st.dataframe(country_counts.rename("Titles").rename_axis("Country").reset_index().assign(**{"Share of known titles (%)":lambda x:(x["Titles"]/len(known)*100).round(2)}),use_container_width=True,height=300,hide_index=True)

# TAB 4
with TABS[3]:
    section("Release-year trends", "Task 4: analyse original release years, year-over-year changes, decade patterns and content mix.")
    yr=df.groupby(["release_year","type"]).size().unstack(fill_value=0).sort_index()
    for col in ["Movie","TV Show"]:
        if col not in yr: yr[col]=0
    yr["Total"]=yr["Movie"]+yr["TV Show"]
    yr=yr.loc[2000:2021].copy()
    yr["TV Share %"]=yr["TV Show"]/yr["Total"].replace(0,pd.NA)*100
    yr=yr.reset_index(names="Release year")
    a,b=st.columns(2)
    with a:
        fig=px.line(yr,x="Release year",y="Total",markers=True,color_discrete_sequence=[RED])
        fig.update_layout(xaxis_title="Original release year",yaxis_title="Titles")
        st.plotly_chart(style_fig(fig,470,"Titles by original release year · 2000–2021"),use_container_width=True,config={"displayModeBar":False,"staticPlot":True})
    with b:
        fig=px.line(yr,x="Release year",y="TV Share %",markers=True,color_discrete_sequence=[RED])
        fig.update_layout(xaxis_title="Original release year",yaxis_title="TV Shows as share of releases (%)",yaxis_ticksuffix="%")
        st.plotly_chart(style_fig(fig,470,"TV Show share by release year"),use_container_width=True,config={"displayModeBar":False,"staticPlot":True})
    a,b=st.columns(2)
    with a:
        yr["YoY change %"]=yr["Total"].pct_change()*100
        fig=px.bar(yr.dropna(subset=["YoY change %"]),x="Release year",y="YoY change %",color="YoY change %",color_continuous_scale=[[0,RED_DARK],[.5,"#555555"],[1,"#D9D9D9"]])
        fig.add_hline(y=0,line_color="white",line_width=1)
        fig.update_layout(coloraxis_showscale=False,xaxis_title="Release year",yaxis_title="Change from previous year (%)")
        st.plotly_chart(style_fig(fig,430,"Year-over-year release change"),use_container_width=True,config={"displayModeBar":False,"staticPlot":True})
    with b:
        dec=df.assign(Decade=(df["release_year"]//10*10)).groupby("Decade").size().reset_index(name="Titles")
        fig=px.bar(dec,x="Decade",y="Titles",text="Titles",color_discrete_sequence=[RED])
        fig.update_traces(textposition="outside",cliponaxis=False)
        fig.update_layout(xaxis_title="Release decade",yaxis_title="Titles")
        st.plotly_chart(style_fig(fig,430,"Catalogue titles by decade"),use_container_width=True,config={"displayModeBar":False,"staticPlot":True})
    peak=yr.loc[yr["Total"].idxmax()]
    y2010=yr.loc[yr["Release year"]==2010]
    y2021=yr.loc[yr["Release year"]==2021]
    if not y2010.empty and not y2021.empty:
        tv2010=float(y2010.iloc[0]["TV Share %"]); tv2021=float(y2021.iloc[0]["TV Share %"])
        insight(f"**Peak release year:** {int(peak['Release year'])} has the highest total from 2000 onward ({int(peak['Total']):,} titles). This is based on original release year, not Netflix's addition date.")
        insight(f"**Format evolution:** TV Show share moves from {tv2010:.1f}% in 2010 to {tv2021:.1f}% in 2021. The 2021 data is partial (dataset ends September 2021), so it should not be treated as a full-year comparison.")
    recent_share=pct((df["release_year"]>=2015).sum(),TOTAL)
    insight(f"**Recent catalogue:** {recent_share:.1f}% of all titles have a release year of 2015 or later. This describes the age profile of catalogue titles, not the timing of their addition to Netflix.")

# TAB 5
with TABS[4]:
    section("Ratings, audience and genre analysis", "Task 5: rating frequency, audience segmentation, format comparisons and multi-label genre analysis.")
    a,b=st.columns(2)
    with a:
        rc=rating_counts.rename_axis("Rating").reset_index(name="Titles")
        fig=px.bar(rc.sort_values("Titles"),x="Titles",y="Rating",orientation="h",text="Titles",color="Titles",color_continuous_scale=[[0,"#5a1015"],[1,RED]])
        fig.update_traces(textposition="outside",cliponaxis=False)
        fig.update_layout(coloraxis_showscale=False,xaxis_title="Titles",yaxis_title="")
        st.plotly_chart(style_fig(fig,520,"Titles by content rating"),use_container_width=True,config={"displayModeBar":False,"staticPlot":True})
    with b:
        gc=genre_counts.head(10).sort_values().rename_axis("Genre").reset_index(name="Genre tags")
        fig=px.bar(gc,x="Genre tags",y="Genre",orientation="h",text="Genre tags",color_discrete_sequence=[RED])
        fig.update_traces(textposition="outside",cliponaxis=False)
        fig.update_layout(xaxis_title="Genre tags",yaxis_title="")
        st.plotly_chart(style_fig(fig,520,"Top 10 genres"),use_container_width=True,config={"displayModeBar":False,"staticPlot":True})
    a,b=st.columns(2)
    with a:
        aud_fmt=df.groupby(["audience","type"]).size().reset_index(name="Titles")
        aud_fmt["Share %"]=aud_fmt.apply(lambda r:pct(r["Titles"],len(movies) if r["type"]=="Movie" else len(tv)),axis=1)
        fig=px.bar(aud_fmt,x="audience",y="Share %",color="type",barmode="group",text_auto=".1f",color_discrete_map={"Movie":RED,"TV Show":"#999999"})
        fig.update_layout(xaxis_title="Audience category",yaxis_title="Share within format (%)",legend_title="")
        st.plotly_chart(style_fig(fig,440,"Audience segment by format"),use_container_width=True,config={"displayModeBar":False,"staticPlot":True})
    with b:
        fmt_rating=df.groupby(["rating","type"]).size().reset_index(name="Titles")
        fmt_rating=fmt_rating[fmt_rating["rating"].isin(rating_counts.head(8).index)]
        fig=px.bar(fmt_rating,x="rating",y="Titles",color="type",barmode="group",color_discrete_map={"Movie":RED,"TV Show":"#999999"})
        fig.update_layout(xaxis_title="Rating",yaxis_title="Titles",legend_title="")
        st.plotly_chart(style_fig(fig,440,"Rating comparison · Movies vs TV Shows"),use_container_width=True,config={"displayModeBar":False,"staticPlot":True})
    tvma_pct=pct(rating_counts.get("TV-MA",0),TOTAL)
    adults_pct=pct(audience_counts.get("Adults",0),TOTAL)
    kids_pct=pct(audience_counts.get("Kids",0)+audience_counts.get("Older Kids",0),TOTAL)
    insight(f"**Rating profile:** TV-MA is the most common rating with {rating_counts.get('TV-MA',0):,} titles ({tvma_pct:.1f}%). TV-14 follows with {rating_counts.get('TV-14',0):,} titles ({pct(rating_counts.get('TV-14',0),TOTAL):.1f}%).")
    insight(f"**Audience segments:** Adults account for {adults_pct:.1f}% of titles, while Kids and Older Kids together account for {kids_pct:.1f}%. These segments are derived from rating labels, not actual viewer demographics.")
    top_genre=genre_counts.index[0]
    insight(f"**Genre leaders:** {top_genre} is the most frequent genre tag ({genre_counts.iloc[0]:,}), followed by {genre_counts.index[1]} ({genre_counts.iloc[1]:,}) and {genre_counts.index[2]} ({genre_counts.iloc[2]:,}).")
    insight(f"**Genre counting rule:** {len(genre_entries):,} genre assignments appear across {TOTAL:,} titles and {genre_counts.size} distinct genre labels. Counts overlap because one title can belong to multiple genres; they must not be summed as unique titles.")
    with st.expander("View complete rating and genre tables"):
        st.markdown("**Rating summary**")
        st.dataframe(rating_counts.rename("Titles").rename_axis("Rating").reset_index().assign(**{"Share (%)":lambda x:(x["Titles"]/TOTAL*100).round(1)}),use_container_width=True,hide_index=True)
        st.markdown("**Genre summary**")
        st.dataframe(genre_counts.rename("Genre tags").rename_axis("Genre").reset_index(),use_container_width=True,hide_index=True)

# TAB 6
with TABS[5]:
    section("Data quality and preparation", "Task 1: document the cleaned data, missingness and standardisation decisions.")
    missing_values=int(df.isna().sum().sum())
    duplicate_ids=int(df["show_id"].duplicated().sum())
    unknown_director=int(df["director"].eq("Unknown").sum()) if "director" in df else 0
    unknown_country=int(df["country"].eq("Unknown").sum())
    not_rated=int(df["rating"].eq("Not Rated").sum())
    a,b,c,d=st.columns(4)
    with a: kpi("Rows",f"{TOTAL:,}","Cleaned records")
    with b: kpi("Columns",f"{df.shape[1]}","Prepared fields")
    with c: kpi("Null cells",f"{missing_values:,}","Remaining actual null values")
    with d: kpi("Duplicate IDs",f"{duplicate_ids:,}","Duplicate show_id values")
    quality=pd.DataFrame({"Check":["Actual null cells","Duplicate show IDs","Unknown directors","Unknown countries","Not Rated labels"],"Count":[missing_values,duplicate_ids,unknown_director,unknown_country,not_rated],"Share of titles (%)":[pct(missing_values,TOTAL),pct(duplicate_ids,TOTAL),pct(unknown_director,TOTAL),pct(unknown_country,TOTAL),pct(not_rated,TOTAL)]})
    st.dataframe(quality.assign(**{"Share of titles (%)":quality["Share of titles (%)"].round(2)}),use_container_width=True,hide_index=True)
    insight(f"**Dataset structure:** {TOTAL:,} rows and {df.shape[1]} columns are loaded from the bundled cleaned CSV. The dashboard uses the same relative path expected by the GitHub/Streamlit deployment.")
    insight(f"**Missing-value handling:** The current cleaned file contains {missing_values:,} true null cells. Labels such as 'Unknown' and 'Not Rated' are retained as explicit categories rather than silently treated as blank values.")
    insight(f"**Data completeness:** Director is marked Unknown for {unknown_director:,} titles ({pct(unknown_director,TOTAL):.1f}%), while country is Unknown for {unknown_country:,} titles ({pct(unknown_country,TOTAL):.1f}%). These are information gaps in source metadata, not necessarily cleaning errors.")
    st.markdown("**Fields used across the analysis**")
    st.dataframe(pd.DataFrame({"Field":df.columns,"Data type":[str(x) for x in df.dtypes],"Non-null values":df.notna().sum().values}),use_container_width=True,hide_index=True)

st.markdown("---")
st.markdown(f"<div class='small-muted'>NETFLIX BUSINESS INSIGHTS · TASKS 1–6 · Built from the bundled cleaned dataset · Theme inspired by Netflix branding</div>",unsafe_allow_html=True)
