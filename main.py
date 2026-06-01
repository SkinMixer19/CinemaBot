import spacy
from engine import generate_response, MOVEMENTS
from tmdb_client import search_movie, search_person

nlp = spacy.load("en_core_web_sm")

# =========================
# GLOBAL MEMORY STATE
# =========================
state = {
    "messages": [],
    "last_entity": None,
    "last_type": None,
    "last_topic": None,
    "last_intent": None
}


# =========================
# ENTITY EXTRACTION
# =========================
def extract_entity(text: str):
    doc = nlp(text)

    for ent in doc.ents:
        if ent.label_ in ["PERSON", "WORK_OF_ART"]:
            return ent.text

    short_text = text.strip()

    # fallback for short prompts
    if 0 < len(short_text.split()) <= 8:
        return short_text

    return None


# =========================
# INTENT CLASSIFIER
# =========================
def classify_intent(user_input: str) -> str:
    text = user_input.lower()

    if any(x in text for x in [
        "who directed",
        "who made",
        "director of"
    ]):
        return "director_question"

    if any(x in text for x in [
        "compare",
        "difference between",
        "different from"
    ]):
        return "comparison"

    if any(x in text for x in [
        "style",
        "technique",
        "approach",
        "aesthetic"
    ]):
        return "style_question"

    if any(x in text for x in [
        "why",
        "how",
        "explain",
        "analyze",
        "analysis"
    ]):
        return "deep_analysis"

    if any(x in text for x in [
        "who is",
        "tell me about",
        "what do you know about"
    ]):
        return "general_question"

    return "general_question"


# =========================
# FOLLOW-UP RESOLUTION
# =========================
def resolve_followup_entity(user_input: str):
    text = user_input.lower()

    # person references
    if any(x in text for x in [
        "his",
        "her",
        "their",
        "he",
        "she"
    ]):
        if state["last_type"] == "person":
            return state["last_entity"], "person"

    # movie references
    if any(x in text for x in [
        "it",
        "that film",
        "that movie",
        "this film",
        "this movie"
    ]):
        if state["last_type"] == "movie":
            return state["last_entity"], "movie"

    return None, None


# =========================
# CONTEXT RETRIEVAL
# =========================
def retrieve_context(user_input: str):
    intent = classify_intent(user_input)

    entity = extract_entity(user_input)
    followup_entity, followup_type = resolve_followup_entity(user_input)

    # follow-up only
    if not entity and followup_entity:
        return {
            "entity": followup_entity,
            "movie": None,
            "person": None,
            "type": followup_type,
            "intent": intent
        }

    # no entity at all
    if not entity:
        return {
            "entity": None,
            "movie": None,
            "person": None,
            "type": None,
            "intent": intent
        }

    # TMDB SEARCH
    movie_results = search_movie(entity).get("results", [])
    person_results = search_person(entity).get("results", [])

    movie = movie_results[0] if movie_results else None
    person = person_results[0] if person_results else None

    detected_type = None

    # entity disambiguation
    if person and movie:
        person_popularity = person.get("popularity", 0)
        movie_popularity = movie.get("popularity", 0)

        if person_popularity >= movie_popularity:
            detected_type = "person"
        else:
            detected_type = "movie"

    elif person:
        detected_type = "person"

    elif movie:
        detected_type = "movie"

    # conversational continuity
    if (
        followup_entity and
        followup_type and
        intent in [
            "style_question",
            "deep_analysis",
            "comparison"
        ]
    ):
        entity = followup_entity
        detected_type = followup_type

    # update memory
    if entity and detected_type:
        state["last_entity"] = entity
        state["last_type"] = detected_type

    state["last_intent"] = intent

    return {
        "entity": entity,
        "movie": movie,
        "person": person,
        "type": detected_type,
        "intent": intent
    }


# =========================
# MOVEMENT SELECTION
# =========================
print("Choose a cinematic movement:\n")

for i, key in enumerate(MOVEMENTS.keys(), 1):
    print(f"{i}. {MOVEMENTS[key]['name']}")

choice = int(input("\nEnter number: ")) - 1

movement_keys = list(MOVEMENTS.keys())
CURRENT_MOVEMENT = movement_keys[choice]

print(f"\n🎬 Entering: {MOVEMENTS[CURRENT_MOVEMENT]['name']}\n")
print("Type 'exit' to stop.\n")


# =========================
# MAIN CHAT LOOP
# =========================
while True:
    user_input = input("You: ").strip()

    if user_input.lower() == "exit":
        print("Bot: Goodbye. Cinema is always unfinished.")
        break

    # prevent empty-loop insanity
    if not user_input:
        continue

    context = retrieve_context(user_input)

    # preserve conversational continuity
    if not context["entity"]:
        context["entity"] = state["last_entity"]
        context["type"] = state["last_type"]

    # GPT RESPONSE
    reply = generate_response(
        user_input=user_input,
        context=context,
        movement_id=CURRENT_MOVEMENT,
        history=state["messages"]
    )

    # MEMORY UPDATE
    state["messages"].append({
        "role": "user",
        "content": user_input
    })

    state["messages"].append({
        "role": "assistant",
        "content": reply
    })

    if context.get("entity"):
        state["last_topic"] = context["entity"]

    print("\nBot:", reply, "\n")
