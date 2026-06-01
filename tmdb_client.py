import requests
from rapidfuzz import fuzz
from config import TMDB_API_KEY

BASE_URL = "https://api.themoviedb.org/3"


def _request(endpoint: str, params: dict):
    params = dict(params)
    params["api_key"] = TMDB_API_KEY
    return requests.get(f"{BASE_URL}/{endpoint}", params=params, timeout=20).json()


def normalize_query(query: str) -> str:
    if not query:
        return ""
    return " ".join(query.lower().strip().split())


def clean_search_variants(query: str):
    q = normalize_query(query)
    variants = [q]

    fillers = [
        "tell me about", "what do you know about", "who is", "who directed",
        "can you tell me about", "talk to me about", "explain", "analyze"
    ]

    cleaned = q
    for phrase in fillers:
        cleaned = cleaned.replace(phrase, "").strip()

    if cleaned and cleaned not in variants:
        variants.append(cleaned)

    return [v for v in variants if v]


def movie_score(movie: dict, query: str) -> int:
    title = movie.get("title", "")
    original_title = movie.get("original_title", "")
    overview = movie.get("overview", "") or ""
    vote_count = movie.get("vote_count", 0) or 0

    score = max(
        fuzz.ratio(query.lower(), title.lower()),
        fuzz.partial_ratio(query.lower(), title.lower()),
        fuzz.ratio(query.lower(), original_title.lower()),
        fuzz.partial_ratio(query.lower(), original_title.lower()),
    )

    # Slightly punish documentary clutter when the query looks like a person name
    if "documentary" in overview.lower():
        score -= 10

    # Slightly reward better-established results
    if vote_count > 50:
        score += 5
    if vote_count > 500:
        score += 5

    return score


def person_score(person: dict, query: str) -> int:
    name = person.get("name", "")
    popularity = person.get("popularity", 0) or 0

    score = max(
        fuzz.ratio(query.lower(), name.lower()),
        fuzz.partial_ratio(query.lower(), name.lower())
    )

    if popularity > 5:
        score += 5
    if popularity > 15:
        score += 5

    return score


def search_movie(query):
    if not query:
        return {"results": []}

    all_results = []

    for variant in clean_search_variants(query):
        data = _request("search/movie", {"query": variant})
        for item in data.get("results", []):
            item["_score"] = movie_score(item, variant)
            all_results.append(item)

    # Deduplicate by id
    dedup = {}
    for item in all_results:
        item_id = item.get("id")
        if item_id is None:
            continue
        if item_id not in dedup or item["_score"] > dedup[item_id]["_score"]:
            dedup[item_id] = item

    ranked = sorted(dedup.values(), key=lambda x: x.get("_score", 0), reverse=True)

    # Keep only reasonably relevant results
    filtered = [r for r in ranked if r.get("_score", 0) >= 55]

    return {"results": filtered[:10]}


def search_person(query):
    if not query:
        return {"results": []}

    all_results = []

    for variant in clean_search_variants(query):
        data = _request("search/person", {"query": variant})
        for item in data.get("results", []):
            item["_score"] = person_score(item, variant)
            all_results.append(item)

    dedup = {}
    for item in all_results:
        item_id = item.get("id")
        if item_id is None:
            continue
        if item_id not in dedup or item["_score"] > dedup[item_id]["_score"]:
            dedup[item_id] = item

    ranked = sorted(dedup.values(), key=lambda x: x.get("_score", 0), reverse=True)
    filtered = [r for r in ranked if r.get("_score", 0) >= 60]

    return {"results": filtered[:10]}


def get_movie(movie_id):
    return _request(f"movie/{movie_id}", {})
