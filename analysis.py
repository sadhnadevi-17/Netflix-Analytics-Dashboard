"""
analysis.py
-----------
Data loading, cleaning and chart generation for the Netflix dashboard.

Run directly to (re)generate the chart images:
    python analysis.py
"""

import os

import matplotlib
matplotlib.use("Agg")          # no GUI needed - safe for Flask
import matplotlib.pyplot as plt
import pandas as pd

# ---------------- PATHS ----------------

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATASET_PATH = os.path.join(BASE_DIR, "dataset", "netflix_titles.csv")
IMAGE_DIR = os.path.join(BASE_DIR, "static", "images")

CHART_FILES = [
    "movies_vs_tvshows.png",
    "top_countries.png",
    "ratings.png",
    "release_year.png",
]

# ---------------- THEME ----------------

RED = "#E50914"
RED_DARK = "#B20710"
BG = "#141414"

plt.rcParams.update({
    "figure.facecolor": BG,
    "axes.facecolor": BG,
    "savefig.facecolor": BG,
    "axes.edgecolor": "#444444",
    "axes.labelcolor": "#DDDDDD",
    "xtick.color": "#BBBBBB",
    "ytick.color": "#BBBBBB",
    "text.color": "white",
    "axes.titlecolor": "white",
    "axes.grid": False,
})


# ---------------- LOAD & CLEAN ----------------

def load_data():
    """Read the CSV and clean it. Returns a DataFrame with no missing values."""
    df = pd.read_csv(DATASET_PATH)

    # Three rows in the original dataset have their duration
    # (e.g. "74 min") stored in the 'rating' column. Move it back.
    misplaced = df["rating"].astype(str).str.contains("min", na=False)
    df.loc[misplaced, "duration"] = df.loc[misplaced, "rating"]
    df.loc[misplaced, "rating"] = pd.NA

    df = df.fillna({
        "title": "Untitled",
        "type": "Unknown",
        "country": "Unknown",
        "rating": "Not Rated",
        "listed_in": "Unknown",
        "description": "No description available",
        "director": "Not Available",
        "cast": "Not Available",
        "duration": "Not Available",
        "date_added": "Not Available",
    })

    # Remove stray whitespace in text columns used for filtering
    for col in ["title", "type", "country", "listed_in", "rating"]:
        df[col] = df[col].astype(str).str.strip()

    return df


# ---------------- HELPERS ----------------

def country_counts(df):
    """Number of titles per country (a title with 3 countries counts for each)."""
    countries = df["country"].str.split(",").explode().str.strip()
    countries = countries[(countries != "Unknown") & (countries != "")]
    return countries.value_counts()


def top_country(df):
    counts = country_counts(df)
    return counts.index[0] if not counts.empty else "Unknown"


def rating_counts(df):
    ratings = df.loc[df["rating"] != "Not Rated", "rating"]
    return ratings.value_counts()


def top_rating(df):
    counts = rating_counts(df)
    return counts.index[0] if not counts.empty else "Unknown"


def charts_exist():
    return all(os.path.exists(os.path.join(IMAGE_DIR, f)) for f in CHART_FILES)


# ---------------- CHARTS ----------------

def generate_charts(df):
    os.makedirs(IMAGE_DIR, exist_ok=True)

    def save(name):
       plt.tight_layout()
       plt.savefig(
           os.path.join(IMAGE_DIR, name),
           dpi=150,
           facecolor=BG,
           edgecolor=BG
       )
       plt.close()

    # 1. Movies vs TV Shows

    fig, ax = plt.subplots(figsize=(7, 4))

    fig.patch.set_facecolor(BG)
    ax.set_facecolor(BG)

    ax.bar(
        ["Movies", "TV Shows"],
        [(df["type"] == "Movie").sum(),
         (df["type"] == "TV Show").sum()],
        color=[RED, RED_DARK],
        width=0.5,
    )

    ax.set_title("Movies vs TV Shows", fontsize=15, color="white")
    ax.set_ylabel("Number of Titles", color="white")

    ax.tick_params(colors="#BBBBBB")

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["bottom"].set_color("#444444")
    ax.spines["left"].set_color("#444444")
    

    save("movies_vs_tvshows.png")

    # 2. Top 10 Countries
    plt.figure(figsize=(8, 5))
    country_counts(df).head(10).sort_values().plot(kind="barh", color=RED)
    plt.title("Top 10 Countries", fontsize=15)
    plt.xlabel("Number of Titles")
    plt.ylabel("")
    save("top_countries.png")

    # 3. Content Ratings
    plt.figure(figsize=(7, 4))
    rating_counts(df).head(8).plot(kind="bar", color=RED, width=0.6)
    plt.title("Content Ratings", fontsize=15)
    plt.ylabel("Number of Titles")
    plt.xlabel("")
    plt.xticks(rotation=30)
    save("ratings.png")

    # 4. Release Year Trends
    years = pd.to_numeric(df["release_year"], errors="coerce").dropna()
    year_data = years.astype(int).value_counts().sort_index()

    plt.figure(figsize=(9, 4))
    plt.plot(year_data.index, year_data.values, color=RED, linewidth=2)
    plt.fill_between(year_data.index, year_data.values, alpha=0.15, color=RED)
    plt.title("Content Release Trends", fontsize=15)
    plt.xlabel("Release Year")
    plt.ylabel("Number of Titles")
    save("release_year.png")


if __name__ == "__main__":
    data = load_data()
    generate_charts(data)
    print("Charts saved to:", IMAGE_DIR)