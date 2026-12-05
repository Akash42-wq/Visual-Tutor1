# =====================================================
# images.py: the picture menu, the second model call and the check for its picks
# The model only NAMES a picture. This file approves the name.
# =====================================================
import json
import random

# the picture that opens EVERY lesson. Python adds it, the model never chooses it.
OPENING_IMAGES = ["thinking_person", "thinking_person_2"]
_last_opening = [None]                   # remembers the last one, so two lessons in a row never open the same

# the pictures the model may choose from: file name (without .png) -> what it shows.
# Adding a picture = one new line here + the PNG file in the images/ folder.
IMAGES = {
    "sun": "sun, sunlight, light, heat, sky, day",
    "coding_person": "programming, code, software, a programmer",
    "bulb": "an idea, a new concept, understanding",
    "gear": "how a machine or a process works",
    "computer": "computers, apps, the web, a program running",
    "drop": "water, liquid, rain, droplets, ocean",
    "cloud": "clouds, sky, weather, cloud storage",
    "tree": "plants, trees, nature, growth, tree structures",
    "clock": "time, speed, waiting, how long something takes",
    "book": "reading, books, knowledge, history",
    "lock": "security, privacy, passwords, safety",
    "globe": "the world, the internet, networks, many places",
    "brain": "learning, memory, thinking, AI",
    "magnifying_glasses": "searching, checking, finding, looking closely",
}

MAX_IMAGES = 3                         # the model may pick at most 3 (besides the opening one)
IMAGE_MODEL = "openai/gpt-oss-20b"     # the second, smaller and faster model


# ---------- CHECK: never trust the model's picks ----------
def check_images(raw, sentence_count):
    # returns a clean list like [{"sentence": 2, "image": "sun"}]
    # (sentence is a position starting at 0, like the lines list)
    if not isinstance(raw, list):
        return []
    clean = []
    used_sentences = set()
    used_images = set()
    for item in raw:
        if not isinstance(item, dict):
            continue
        number = item.get("sentence")           # the model counts sentences from 1
        name = item.get("image")
        if isinstance(number, bool) or not isinstance(number, int):
            continue
        if number < 2 or number > sentence_count:
            continue                            # sentence 1 belongs to the opening picture
        if not isinstance(name, str) or name not in IMAGES:
            continue                            # a name we do not own: dropped
        if number in used_sentences or name in used_images:
            continue                            # one picture per sentence, and no repeats
        used_sentences.add(number)
        used_images.add(name)
        clean.append({"sentence": number - 1, "image": name})
        if len(clean) == MAX_IMAGES:
            break
    return clean


# ---------- THE SECOND CALL: the small model picks pictures for the finished lesson ----------
def build_prompt():
    menu = "\n".join(name + ": " + meaning for name, meaning in IMAGES.items())
    return (
        "Pick pictures for a short lesson. You get numbered sentences and a menu of pictures. "
        "Go through the menu: for each picture, look at the sentences and check if one is at least slightly "
        "about what the picture shows (sky -> cloud or sun, ocean -> drop, internet -> globe). "
        "Use a picture only if a sentence truly fits it. A picture that does not fit any sentence is NOT used. "
        "Skip sentence 1. Max 3 pictures, one per sentence, each name once. "
        'Reply ONLY with JSON: {"images": [{"sentence": 3, "image": "NAME"}]}. '
        "Menu:\n" + menu + "\n"
        'If nothing fits, reply {"images": []}.'
    )


def choose_opening():
    # random, but never the same picture twice in a row
    options = [n for n in OPENING_IMAGES if n != _last_opening[0]]
    choice = random.choice(options)
    _last_opening[0] = choice
    return choice


def pick_images(client, lines, draws=None):
    # a thinking person always opens the lesson (a Python rule, no model needed)
    picks = [{"sentence": 0, "image": choose_opening()}]
    try:
        numbered = "\n".join(str(i + 1) + ". " + s for i, s in enumerate(lines))
        reply = client.chat.completions.create(
            model=IMAGE_MODEL,
            messages=[
                {"role": "system", "content": build_prompt()},
                {"role": "user", "content": numbered},
            ],
            response_format={"type": "json_object"},
            temperature=0.2,
            extra_body={"reasoning_effort": "low"},
        )
        data = json.loads(reply.choices[0].message.content)
        return picks + check_images(data.get("images"), len(lines))
    except Exception as error:
        print("Images failed:", error)                    # the lesson still plays, with the opening picture only
        return picks
