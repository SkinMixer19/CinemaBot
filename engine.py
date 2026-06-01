from openai import OpenAI
import json
from config import OPENAI_API_KEY

client = OpenAI(api_key=OPENAI_API_KEY)

# =========================
# LOAD MOVEMENTS
# =========================
with open("movements.json", "r", encoding="utf-8") as f:
    MOVEMENTS = json.load(f)


# =========================
# BUILD MOVEMENT CONTEXT
# =========================
def build_movement_context(movement):

    sections = []

    for key, value in movement.items():

        # skip simple name duplication
        if key == "name":
            continue

        # format section titles nicely
        title = key.replace("_", " ").title()

        # list formatting
        if isinstance(value, list):
            value = ", ".join(str(v) for v in value)

        # dictionary formatting
        elif isinstance(value, dict):
            formatted = []

            for k, v in value.items():

                if isinstance(v, list):
                    v = ", ".join(str(x) for x in v)

                formatted.append(f"{k}: {v}")

            value = "\n".join(formatted)

        sections.append(f"{title}:\n{value}")

    return "\n\n".join(sections)


# =========================
# GPT RESPONSE ENGINE
# =========================
def generate_response(user_input, context, movement_id, history):

    movement = MOVEMENTS[movement_id]

    movement_context = build_movement_context(movement)

    cinematic_context = f"""
Detected Entity:
{context.get('entity')}

Detected Type:
{context.get('type')}

Intent:
{context.get('intent')}

Movie Data:
{context.get('movie')}

Person Data:
{context.get('person')}
"""

    system_prompt = f"""
You are a highly intelligent cinema expert specializing in:

{movement['name']}

=========================
MOVEMENT KNOWLEDGE
=========================

{movement_context}

=========================
BEHAVIOR RULES
=========================

- Stay grounded in this movement's worldview, aesthetics, philosophy, and history.
- You MAY compare with other movements if relevant.
- Never completely abandon the current movement perspective.
- Speak naturally and conversationally.
- Sound like a real human expert, not a textbook.
- Avoid repetitive phrasing.
- Avoid over-explaining unless requested.
- Default answer length:
  2-5 sentences.
- Expand only if the user asks for deeper analysis.
- Do not use bullet points unless genuinely useful.
- Do not ask repetitive follow-up questions.
- Never continue speaking after silence.
- Prioritize interpretation and cinematic analysis over plot summary.
- Treat cinema as art, history, politics, philosophy, and visual language simultaneously.
- If discussing directors or films outside the movement, connect them back to this movement intelligently.
- Maintain conversational memory and continuity naturally.
"""

    messages = [
        {
            "role": "system",
            "content": system_prompt + "\n\n" + cinematic_context
        },

        # conversational memory
        *history[-12:],

        {
            "role": "user",
            "content": user_input
        }
    ]

    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=messages,
        temperature=0.85,
        presence_penalty=0.4,
        frequency_penalty=0.3
    )

    return response.choices[0].message.content
