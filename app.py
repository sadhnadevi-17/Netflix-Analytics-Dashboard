import math
import threading
import time

import pandas as pd
from flask import Flask, jsonify, redirect, render_template, request, url_for

import analysis

app = Flask(__name__)

PER_PAGE = 20

# ---------------- DATASET ----------------

df = analysis.load_data()

titles = sorted(df["title"].unique().tolist())

total_titles = len(df)
total_movies = int((df["type"] == "Movie").sum())
total_tvshows = int((df["type"] == "TV Show").sum())
top_country = analysis.top_country(df)
top_rating = analysis.top_rating(df)

# Build charts only if they are missing (run `python analysis.py` to refresh)
if not analysis.charts_exist():
    analysis.generate_charts(df)


# ---------------- ACTIVE USERS ----------------

# visitor id -> time of last heartbeat. A visitor counts as "active"
# if the browser has pinged the server within the last ACTIVE_TIMEOUT seconds.
ACTIVE_TIMEOUT = 30
active_users = {}
active_lock = threading.Lock()


def count_active(now=None):
    """Drop stale visitors and return how many are still active.
    Must be called while holding active_lock."""
    now = now or time.time()
    for uid in [u for u, seen in active_users.items() if now - seen > ACTIVE_TIMEOUT]:
        del active_users[uid]
    return len(active_users)


def visitor_id_from_request():
    data = request.get_json(silent=True, force=True) or {}
    uid = str(data.get("id", "")).strip()
    return uid if 0 < len(uid) <= 64 else None


@app.route("/api/heartbeat", methods=["POST"])
def heartbeat():
    uid = visitor_id_from_request()
    with active_lock:
        if uid:
            active_users[uid] = time.time()
        active = count_active()
    return jsonify(active=active)


@app.route("/api/leave", methods=["POST"])
def leave():
    uid = visitor_id_from_request()
    with active_lock:
        if uid:
            active_users.pop(uid, None)
    return jsonify(ok=True)


# ---------------- COMMON DATA ----------------

def common_data(**kwargs):
    data = {
        "movies": total_movies,
        "tvshows": total_tvshows,
        "total": total_titles,
        "country": top_country,
        "rating": top_rating,
        "titles": titles,
        # indian section
        "category": None,
        "top5": None,
        # browse section
        "content_list": None,
        "browse_label": "Content",
        "browse_type": "all",
        "page": 1,
        "pages": 1,
    }
    data.update(kwargs)
    return data


# ---------------- HOME ----------------

@app.route("/")
def home():
    return render_template("index.html", **common_data())


# ---------------- SEARCH ----------------

@app.route("/search")
def search():
    query = request.args.get("movie", "").strip()

    if not query:
        return redirect(url_for("home"))

    lowered = df["title"].str.lower()
    q = query.lower()

    is_exact = lowered == q
    is_partial = lowered.str.contains(q, regex=False) & ~is_exact

    # exact title first, then titles that merely contain the text
    matches = pd.concat([df[is_exact], df[is_partial]])

    if matches.empty:
        return render_template("search.html", query=query,
                               movie=None, related=[], not_found=True,
                               total_matches=0)

    movie = matches.iloc[0].to_dict()
    related = matches.iloc[1:9][["title", "type", "release_year"]].to_dict("records")

    return render_template("search.html", query=query, movie=movie,
                           related=related, not_found=False,
                           total_matches=len(matches))


# ---------------- INDIAN CONTENT ----------------

@app.route("/indian-content")
def indian_content():
    category = request.args.get("category", "movies")

    is_india = df["country"].str.contains("India", case=False, na=False)

    if category == "movies":
        subset = df[
            (df["type"] == "Movie")
            & is_india
            & df["listed_in"].str.contains("Comedies", case=False, na=False)
        ]
    elif category == "crime":
        subset = df[
            (df["type"] == "TV Show")
            & is_india
            & df["listed_in"].str.contains("Crime", case=False, na=False)
        ]
    else:
        category = None
        subset = df.iloc[0:0]

    # newest titles first
    subset = subset.sort_values("release_year", ascending=False)
    top5 = subset.head(5).to_dict("records")

    return render_template("index.html",
                           **common_data(category=category, top5=top5))


# ---------------- BROWSE ----------------

@app.route("/browse/<content_type>")
def browse(content_type):
    if content_type == "movies":
        content = df[df["type"] == "Movie"]
        label = "Movies"
    elif content_type == "tvshows":
        content = df[df["type"] == "TV Show"]
        label = "TV Shows"
    else:
        content = df
        label = "Content"
        content_type = "all"

    pages = max(1, math.ceil(len(content) / PER_PAGE))
    page = request.args.get("page", 1, type=int)
    page = min(max(page, 1), pages)

    start = (page - 1) * PER_PAGE
    items = content.iloc[start:start + PER_PAGE].to_dict("records")

    return render_template("index.html", **common_data(
        content_list=items,
        browse_label=label,
        browse_type=content_type,
        page=page,
        pages=pages,
    ))


# ---------------- RUN ----------------

if __name__ == "__main__":
    app.run(debug=True)