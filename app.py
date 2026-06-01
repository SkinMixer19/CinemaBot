from flask import Flask, render_template, request, jsonify

from engine import generate_response

app = Flask(__name__)

# =========================
# MEMORY
# =========================

chat_memory = {
    "french_new_wave": [],
    "italian_neorealism": [],
    "postwar_japan": [],
    "japanese_new_wave": []
}

# =========================
# ROUTES
# =========================

@app.route("/")
def home():
    return render_template("index.html")


@app.route("/french_new_wave")
def french():
    return render_template("french_new_wave.html")


@app.route("/italian_neorealism")
def italian():
    return render_template("italian_neorealism.html")


@app.route("/postwar_japan")
def postwar():
    return render_template("postwar_japan.html")


@app.route("/japanese_new_wave")
def japanese():
    return render_template("japanese_new_wave.html")


# =========================
# CHAT API
# =========================

@app.route("/chat", methods=["POST"])
def chat():

    data = request.get_json()

    user_input = data["message"]
    movement = data["movement"]

    history = chat_memory[movement]

    context = {
        "entity": None,
        "movie": None,
        "person": None
    }

    reply = generate_response(
        user_input=user_input,
        context=context,
        movement_id=movement,
        history=history
    )

    history.append({
        "role": "user",
        "content": user_input
    })

    history.append({
        "role": "assistant",
        "content": reply
    })

    return jsonify({
        "reply": reply
    })


# =========================
# RUN
# =========================

if __name__ == "__main__":
    app.run(debug=True)
