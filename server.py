# =====================================================
# server.py: the doorway between the browser and Groq
# =====================================================
import json
import os

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from groq import Groq

from director import plan                      # our own file: director.py
from images import pick_images, IMAGES        # our own file: images.py (second model + the picture menu)
# ---------- 1. SETUP ----------
load_dotenv()                                  # reads the key from the .env file
client = Groq(api_key=os.environ.get("GROQ_API_KEY"))
MODEL = "openai/gpt-oss-120b"

app = FastAPI()

# CORS: lets the browser page talk to this server (local testing only)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---------- 2. THE PROMPT: tells Groq exactly what to write ----------
SYSTEM_PROMPT = (
    "You are a friendly tutor for a beginner. Reply ONLY with JSON: "
    '{"mode": "chat or lesson", "lines": [sentences], "draws": [one item per sentence]}. '
    'Mode "chat" ONLY for greetings, thanks or small talk: 1 or 2 short sentences, "draws" is []. '
    'Mode "lesson" for ANY question or topic the learner wants to understand: 8 to 10 plain sentences, each under 16 words. '
    "Sentence 1: a familiar everyday example (draw null). Sentence 2: what the topic is, drawn. "
    "Then one tiny example with real values, one step per sentence, saying why. "
    "Talk to the learner and point at the screen (see the top box). Explain every technical word. "
    "The last sentence is the one key rule. No filler openers, lists or markdown; never say analogy, drawing or board. "
    "Teaching quality comes first. Draw only real items with real values from the lesson, in real order. "
    "Most sentences that only explain get null, including the last one. "
    "Never draw a box for an idea word like index, length, rule, structure, memory or process. "
    "To show a list, use ONE row or stack, never separate boxes. "
    "After push, pop, add or remove, redraw the whole structure. "
    "To replace one value, use change on the structure you just drew, never redraw it. "
    "Draw is null or one of: "
    '{"action": "box", "label": "WORD"}; '
    '{"action": "stack", "labels": [...]} (2 to 4, top to bottom); '
    '{"action": "row", "labels": [...]} (2 to 6 short values); '
    '{"action": "grid", "labels": [[...], [...]]} (a table: 2 to 4 rows of 2 to 6 short values, "" for an empty cell; one grid at a time); '
    '{"action": "cycle", "labels": [...]} (3 to 5 steps, the last leads back to the first); '
    '{"action": "types", "label": "PARENT", "labels": [...]} (a parent with 2 to 5 types or kinds below it); '
    '{"action": "change", "at": N, "label": "NEW"} (replaces only item N, counting from 0, of the latest row or stack); '
    '{"action": "change", "row": R, "col": C, "label": "NEW"} (replaces only that cell of the grid, counting from 0). '
    "Box for one idea, stack for piles or layers, row for lists, grid for tables and matrices (headers go inside the grid, never in a separate row), "
    "types only for real kinds (more than 5: split over two types drawings), "
    "cycle only for a real loop, once, where it is first explained. "
    'Add "arrow": true to point from the previous drawing (not for rows). '
    "Labels: 1 or 2 words from the topic."
)

# used when Groq fails or gives junk, so the demo never breaks
FALLBACK = ["Sorry, I could not make a lesson.", "Please try again."]


# ---------- 3. VALIDATION: never trust the AI's output ----------
def clean_lines(raw_text):
    data = json.loads(raw_text)                # turn the JSON text into Python data
    lines = data["lines"]                      # take the list of sentences
    if not isinstance(lines, list):
        raise ValueError("lines is not a list")
    raw_draws = data.get("draws", [])          # the drawings (may be missing)
    if not isinstance(raw_draws, list):
        raw_draws = []
    clean_sentences = []
    clean_draws = []
    for i, s in enumerate(lines):              # keep each sentence together with its drawing
        s = str(s).strip()
        if s:                                  # drop empty sentences
            clean_sentences.append(s)
            clean_draws.append(raw_draws[i] if i < len(raw_draws) else None)
    lines = clean_sentences[:10]               # keep at most 10 sentences
    draws = clean_draws[:10]
    if len(lines) == 0:
        raise ValueError("no lines")
    mode = data.get("mode")                    # which kind of reply is this?
    if mode not in ("chat", "lesson"):         # anything unexpected becomes plain chat
        mode = "chat"
    return {"mode": mode, "lines": lines, "draws": draws}


# ---------- 4. THE ROUTE: browser asks, Groq writes, we check ----------
@app.get("/lesson")
def lesson(question: str):
    try:
        reply = client.chat.completions.create(
            model=MODEL,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": question},
            ],
            response_format={"type": "json_object"},   # asks Groq for valid JSON
            temperature=0.5, 
        )
        raw_text = reply.choices[0].message.content
        result = clean_lines(raw_text)
        if result["mode"] == "lesson":
            picks = pick_images(client, result["lines"], result["draws"])               # second model picks pictures
            print("Image picks:", picks)                               # test only: see them in the terminal
            result["beats"] = plan(result["lines"], result["draws"], picks)   # director makes the plan
        return result
    except Exception as error:
        print("Lesson failed:", error)         # shows the reason in your terminal
        return {"mode": "chat", "lines": FALLBACK}

