# =====================================================
# director.py: plans HOW each sentence is shown
# It only decides. It draws nothing (script.js does that).
# =====================================================

from diagram import layout, check_draw, image_slot      # our own file: diagram.py (positions of drawings)

# every style the browser knows. A style not in this list is never used.
STYLES = ["title", "typewriter", "fade", "pop"]
DEFAULT_STYLE = "fade"          # safe choice if a style name is wrong


# ---------- 1. STYLE CHECK: only allow known style names ----------
def check_style(style):
    if style in STYLES:
        return style
    return DEFAULT_STYLE


# ---------- 2. RULES: pick a style for one sentence (for now, simple rules) ----------
def pick_style(sentence, index):
    if index == 0:                  # first sentence = the opening analogy: fancy title
        return "title"
    if index == 1:                  # second sentence: typewriter
        return "typewriter"
    if len(sentence) < 30:          # short sentence: pop
        return "pop"
    return "fade"                   # long sentence: fade


# ---------- 3. DURATION: longer sentence stays longer (in milliseconds) ----------
def pick_duration(sentence):
    ms = 1500 + len(sentence) * 50  # 1.5 seconds + a bit per letter
    return max(2000, min(ms, 6000)) # keep it between 2 and 6 seconds


# ---------- 4. PAGES: a fresh board only when something would really overlap ----------
MAX_COLUMNS = 5                 # boxes/stacks share the bottom area: more than 5 get too narrow

def make_pages(draws):
    pages = [[]]                # each page is a list of sentence numbers
    columns = 0                 # boxes/stacks on the current page
    has_row = False             # is the top band already used on the current page?
    has_cycle = False           # a cycle fills the whole board by itself
    for i, d in enumerate(draws):
        clean = check_draw(d)   # same check the layout uses, so both agree
        action = clean["action"] if clean else None
        is_row = (action == "row")
        is_cycle = action in ("cycle", "types")     # types fill the whole board too, like a cycle
        is_column = action in ("box", "stack")
        board_empty = (columns == 0 and not has_row and not has_cycle)
        # a new board is needed if this drawing would not fit on the current one
        needs_new = (
            (is_row and has_row)
            or (is_column and columns >= MAX_COLUMNS)
            or (is_cycle and not board_empty)       # a cycle needs a clean board
            or (action is not None and has_cycle)   # nothing shares a board with a cycle
        )
        if needs_new:
            pages.append([])
            columns = 0
            has_row = False
            has_cycle = False
        pages[-1].append(i)
        if is_row:
            has_row = True      # rows live in the top band, so they never fight with columns
        if is_column:
            columns = columns + 1
        if is_cycle:
            has_cycle = True
    return pages


# ---------- 5. PICTURE: where a chosen picture goes (diagram.py gives the spot) ----------
TALL_STACK = 4                  # a stack this high reaches into a normal picture's space

def make_image(name, mode):
    spot = image_slot(mode)
    return {"file": "images/" + name + ".png", "x": spot["x"], "y": spot["y"],
            "size": spot["size"]}


# ---------- 6. THE PLAN: one beat for every sentence ----------
def plan(lines, draws, picks=None):
    draws = list(draws)                         # a copy, so we can change it safely
    if len(draws) > 0:
        draws[0] = None                         # the opening analogy never draws anything
    all_images = [None for _ in lines]            # picture for every sentence (None = no picture)
    image_at = {p["sentence"]: p for p in (picks or [])}   # sentence position -> the pick
    all_shapes = [[] for _ in lines]            # shapes for every sentence (filled below)
    clear_at = set()                            # sentences where the board is wiped first
    for page_number, indices in enumerate(make_pages(draws)):
        page_shapes = layout([draws[i] for i in indices])   # diagram.py lays out ONE page
        cycle_seen = False                      # a cycle fills the whole board: no pictures after it
        stack_max = 0                           # the tallest stack on this board so far
        for k, i in enumerate(indices):
            all_shapes[i] = page_shapes[k]
            clean = check_draw(draws[i])
            if clean and clean["action"] in ("cycle", "types"):
                cycle_seen = True
            if clean and clean["action"] == "stack":
                stack_max = max(stack_max, len(clean["labels"]))
            if i in image_at and not cycle_seen and stack_max < TALL_STACK:   # the picture is gone before later drawings appear
                pick = image_at[i]
                mode = "opening" if i == 0 else "normal"   # sentence 1 gets the big opening picture
                all_images[i] = make_image(pick["image"], mode)
        if page_number > 0:
            clear_at.add(indices[0])            # a new page starts here: wipe the board
    beats = []
    for index, sentence in enumerate(lines):    # enumerate gives the position too
        beats.append({
            "text": sentence,
            "style": check_style(pick_style(sentence, index)),
            "duration": pick_duration(sentence) + (1000 if index == 0 else 0),   # the opening stays 1 s longer
            "image": all_images[index],         # picture to show (or None)
            "shapes": all_shapes[index],        # boxes to draw during this sentence
            "clear": index in clear_at,         # True = wipe the board before drawing
        })
    return beats
