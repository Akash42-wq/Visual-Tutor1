# =====================================================
# director.py: plans HOW each sentence is shown
# It only decides. It draws nothing (script.js does that).
# =====================================================

from diagram import layout, check_draw, image_slot, pick_slots      # our own file: diagram.py (positions of drawings)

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
    row_len = 0                 # cells in the current page's row (a row of the SAME size is updated in place, no new board)
    has_cycle = False           # a cycle fills the whole board by itself
    has_grid = False            # a grid (table) fills the board too, only "change" may share it
    grid_dims = None            # (rows, columns) of that grid: the same size again is updated in place, no new board
    for i, d in enumerate(draws):
        clean = check_draw(d)   # same check the layout uses, so both agree
        action = clean["action"] if clean else None
        is_row = (action == "row")
        is_grid = (action == "grid")
        dims = (len(clean["labels"]), len(clean["labels"][0])) if is_grid else None
        is_cycle = action in ("cycle", "types")     # types fill the whole board too, like a cycle
        is_column = action in ("box", "stack")
        board_empty = (columns == 0 and not has_row and not has_cycle and not has_grid)
        # a new board is needed if this drawing would not fit on the current one
        needs_new = (
            (is_column and columns >= MAX_COLUMNS)      # (a row of another size no longer needs a new board: layout replaces only the row)
            or (is_cycle and not board_empty)       # a cycle needs a clean board
            or (action is not None and has_cycle)   # nothing shares a board with a cycle
            or (is_grid and not board_empty and not (has_grid and dims == grid_dims))   # a grid needs a clean board (or is the same grid again)
        )   # (a row, box or stack drawn while a grid is on the board does not wipe it: layout skips that drawing, the table stays)
        if needs_new:
            pages.append([])
            columns = 0
            has_row = False
            has_cycle = False
            has_grid = False
        pages[-1].append(i)
        if is_grid:
            has_grid = True
            grid_dims = dims
        if is_row:
            has_row = True      # rows live in the top band, so they never fight with columns
            row_len = len(clean["labels"])
        if is_column:
            columns = columns + 1
        if is_cycle:
            has_cycle = True
    return pages


# ---------- 5. PICTURE: where a chosen picture goes (diagram.py gives the spot) ----------
TALL_STACK = 4                  # a stack this high reaches into a normal picture's space

def make_image(name, mode, y=None):
    spot = image_slot(mode, y)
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
        # first look at the whole board: which kinds of things will be on it?
        cleans = [check_draw(draws[i]) for i in indices]
        has_row = any(c and c["action"] == "row" for c in cleans)
        tallest = max([len(c["labels"]) if c["action"] == "stack" else 1
                       for c in cleans if c and c["action"] in ("box", "stack")], default=0)
        shown = []                              # sentences whose picture will really be shown
        cycle_seen = False                      # a cycle fills the whole board: no pictures after it
        for k, i in enumerate(indices):
            if cleans[k] and cleans[k]["action"] in ("cycle", "types", "grid"):
                cycle_seen = True
            if i in image_at and (i == 0 or (not cycle_seen and tallest < TALL_STACK)):
                shown.append(i)                 # the opening picture (sentence 1) is always allowed
        has_image = any(i != 0 for i in shown)  # the opening picture is alone on an empty board: not counted
        slots = pick_slots(has_row, has_image, tallest)     # diagram.py picks the heights for this board
        page_shapes = layout([draws[i] for i in indices], slots)   # diagram.py lays out ONE page
        for k, i in enumerate(indices):
            all_shapes[i] = page_shapes[k]
            if i in shown:
                mode = "opening" if i == 0 else "normal"   # sentence 1 gets the big opening picture
                all_images[i] = make_image(image_at[i]["image"], mode, slots["image_y"])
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
