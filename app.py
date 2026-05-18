from flask import Flask, render_template, request, jsonify
import pickle
import requests
import os

app = Flask(__name__)

# Load model data
movies = pickle.load(open("movies.pkl", "rb"))
similarity = pickle.load(open("similarity.pkl", "rb"))

TMDB_API_KEY = "8265bd1679663a7ea12ac168da84d2e8"

def fetch_movie_details(movie_id):
    try:
        response = requests.get(
            f"https://api.themoviedb.org/3/movie/{movie_id}",
            params={"api_key": TMDB_API_KEY, "language": "en-US"},
            timeout=5
        )
        data = response.json()
        poster = (
            "https://image.tmdb.org/t/p/w500" + data["poster_path"]
            if data.get("poster_path")
            else "/static/no-poster.png"
        )
        return {
            "poster": poster,
            "rating": round(data.get("vote_average", 0), 1),
            "year": data.get("release_date", "")[:4] if data.get("release_date") else "N/A",
            "overview": data.get("overview", "")[:120] + "..." if data.get("overview") else "",
        }
    except Exception:
        return {"poster": "/static/no-poster.png", "rating": "N/A", "year": "N/A", "overview": ""}


def recommend_movie(movie):
    movie_index = movies[movies["title"] == movie].index[0]
    distances = similarity[movie_index]
    movie_list = sorted(list(enumerate(distances)), reverse=True, key=lambda x: x[1])[1:6]

    results = []
    for mv in movie_list:
        movie_id = movies.iloc[mv[0]].id
        title = movies.iloc[mv[0]].title
        details = fetch_movie_details(movie_id)
        results.append({"title": title, **details})
    return results


@app.route("/")
def index():
    titles = movies["title"].tolist()
    return render_template("index.html", movies=titles)


@app.route("/recommend", methods=["POST"])
def recommend():
    data = request.get_json()
    movie_name = data.get("movie")
    if not movie_name:
        return jsonify({"error": "No movie provided"}), 400
    try:
        results = recommend_movie(movie_name)
        return jsonify({"recommendations": results})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


if __name__ == "__main__":
    app.run(debug=True)