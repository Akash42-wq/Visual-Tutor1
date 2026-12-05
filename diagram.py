
# =====================================================
# diagram.py: decides WHERE every drawing goes on the canvas
# It only calculates positions. It draws nothing (script.js does that).
# =====================================================

import json             # to read a drawing that the model sent as JSON text
import math             # for the circle maths of the cycle
import random           # for the random up/down choice of the board slots

CANVAS_W = 900          # canvas size (the browser scales it to fit the screen)
CANVAS_H = 420
ACTIONS = ["box", "stack", "row", "cycle", "types", "change", "grid", "highlight"]   # every drawing action the browser knows
MAX_GRID_ROWS = 4       # a grid (table) has at most 4 rows...
MAX_GRID_COLS = 6       # ...and 6 columns
MAX_GRID_CELL = 6       # longest text allowed inside a grid cell (the cells are small)
GRID_CELL_W = 90        # width of one grid cell
GRID_CELL_H = 60        # height of one grid cell
MAX_TYPES = 5           # a types drawing has at most 5 children (more would be too narrow: use a second board)
MIN_TYPES = 2           # one parent with fewer than 2 children is not "types"
TYPES_PARENT_W = 200    # width of the parent box on top
TYPES_PARENT_Y = 30     # the parent sits near the top of the board
TYPES_GAP = 30          # space between two child boxes
MAX_CYCLE = 5           # a cycle has at most 5 steps
MIN_CYCLE = 3           # fewer than 3 steps is not a cycle
CYCLE_RX = 260          # the steps sit on an oval: half-width...
CYCLE_RY = 135          # ...and half-height
CYCLE_BOX_W = 160       # width of one step box
CYCLE_BEND = 55         # how far the curved arrows bulge outward
HEAD_LEN = 14           # length of an arrow head
MAX_STACK = 4           # a stack has at most 4 boxes
MAX_ROW = 6             # a row has at most 6 cells
BOX_H = 56              # height of one box (and one row cell)
GAP = 10                # space between two stacked boxes
FLOOR = 20              # empty space under the lowest box
MAX_LABEL = 16          # longest text allowed inside a box
MAX_CELL = 8            # longest text allowed inside a row cell
CELL_W = 110            # width of one row cell
ROW_Y = 20              # the row sits in a band at the top
ARROW_GAP = 6           # small space between an arrow and the box it touches


# ---------- 1. CHECK: never trust the AI's drawing request ----------
def clip(label, limit):
    return str(label).strip()[:limit]           # cut too-long labels


def clean_labels(labels, limit, max_count):
    # a list of clean labels: text only, cut short, no empty ones, not too many
    if not isinstance(labels, list):
        return []
    labels = [clip(item, limit) for item in labels]
    return [item for item in labels if item != ""][:max_count]


def clean_grid(rows):
    # a table of clean text: rows of equal length, empty cells allowed (they are real in a table), or None if it is not a grid
    if not isinstance(rows, list):
        return None
    rows = [r for r in rows if isinstance(r, list)][:MAX_GRID_ROWS]
    if len(rows) < 2:
        return None
    width = min(max(len(r) for r in rows), MAX_GRID_COLS)
    if width < 2:
        return None
    table = [[clip(item, MAX_GRID_CELL) for item in r[:width]] + [""] * (width - len(r[:width])) for r in rows]
    return table                                # an all-empty table is allowed: a table is often drawn empty first and filled with change


def clean_target(draw):
    # which item an action aims at: a grid cell (row + col) or item number "at" of the latest row or stack. None = not valid
    r, c = draw.get("row"), draw.get("col")
    if r is not None or c is not None:          # aimed at a grid cell: both must be real whole numbers in range
        if (isinstance(r, bool) or not isinstance(r, int) or not 0 <= r < MAX_GRID_ROWS
                or isinstance(c, bool) or not isinstance(c, int) or not 0 <= c < MAX_GRID_COLS):
            return None
        return {"at": None, "row": r, "col": c}
    at = draw.get("at")
    if isinstance(at, bool) or not isinstance(at, int) or not 0 <= at < MAX_ROW:
        return None
    return {"at": at, "row": None, "col": None}


def check_draw(draw):
    # returns a clean drawing, or None if anything is wrong
    if isinstance(draw, str):                   # the small model sometimes sends the drawing as JSON text: read it, then check it as usual
        try:
            draw = json.loads(draw)
        except ValueError:
            return None
    if not isinstance(draw, dict):
        return None
    action = draw.get("action")
    if action not in ACTIONS:                   # unknown action: ignore it
        return None
    arrow = draw.get("arrow") is True           # arrow only if it is exactly true
    show_index = draw.get("index") is True and action == "row"   # index numbers: rows only, exactly true
    title = clip(draw.get("title", ""), MAX_LABEL) if action in ("stack", "row", "grid") else ""   # optional name above a structure
    if action == "highlight":                   # mark ONE item (a grid cell, or item "at" of the latest row or stack)
        target = clean_target(draw)
        if target is None:
            return None
        return {"action": "highlight", "labels": [], "at": target["at"], "row": target["row"], "col": target["col"],
                "arrow": False, "index": False}
    if action == "box":
        label = clip(draw.get("label", ""), MAX_LABEL)
        if label == "":
            return None
        return {"action": "box", "labels": [label], "arrow": arrow}
    if action == "grid":                        # a table: rows of cells, it fills the board by itself
        table = clean_grid(draw.get("labels"))
        if table is None:
            return None
        return {"action": "grid", "labels": table, "arrow": False, "index": False, "title": title}   # labels = list of rows
    if action == "change":                      # change ONE item of the latest row or stack, or ONE cell of the grid
        label = clip(draw.get("label", ""), MAX_LABEL)
        if label == "":
            return None
        r, c = draw.get("row"), draw.get("col")
        if r is not None or c is not None:      # aimed at a grid cell: both numbers must be real whole numbers in range
            if (isinstance(r, bool) or not isinstance(r, int) or not 0 <= r < MAX_GRID_ROWS
                    or isinstance(c, bool) or not isinstance(c, int) or not 0 <= c < MAX_GRID_COLS):
                return None
            return {"action": "change", "labels": [clip(label, MAX_GRID_CELL)], "at": None, "row": r, "col": c,
                    "arrow": False, "index": False}
        at = draw.get("at")
        if isinstance(at, bool) or not isinstance(at, int) or not 0 <= at < MAX_ROW:
            return None
        return {"action": "change", "labels": [label], "at": at, "row": None, "col": None, "arrow": False, "index": False}
    if action == "types":                       # one parent box with its types below it
        parent = clip(draw.get("label", ""), MAX_LABEL)
        kids = clean_labels(draw.get("labels"), MAX_LABEL, MAX_TYPES)
        if parent == "" or len(kids) < MIN_TYPES:
            return None
        return {"action": "types", "labels": [parent] + kids, "arrow": False, "index": False}   # labels[0] = parent
    if action == "cycle":
        labels = clean_labels(draw.get("labels"), MAX_LABEL, MAX_CYCLE)
        if len(labels) < MIN_CYCLE:             # a cycle needs at least 3 steps
            return None
        return {"action": "cycle", "labels": labels, "arrow": False, "index": False}
    if action == "stack":
        labels = clean_labels(draw.get("labels"), MAX_LABEL, MAX_STACK)
    else:                                       # action is "row"
        labels = clean_labels(draw.get("labels"), MAX_CELL, MAX_ROW)
        arrow = False                           # a row never gets an arrow
    if len(labels) == 0:
        return None
    return {"action": action, "labels": labels, "arrow": arrow, "index": show_index, "title": title}


# ---------- 2. BOX: one box. level 0 = on the floor, level 1 = on top of that ----------
def make_box(label, center_x, level, box_w, dy=0):
    y = CANVAS_H - FLOOR - BOX_H - level * (BOX_H + GAP) + dy      # dy moves the whole stack up (slots)
    return {"kind": "box", "x": round(center_x - box_w / 2), "y": round(y),
            "w": round(box_w), "h": BOX_H, "label": label}


# ---------- 3. STACK: boxes on top of each other, like books ----------
def make_stack(labels, center_x, box_w, dy=0):
    shapes = []
    count = len(labels)
    for i, label in enumerate(labels):          # first label = TOP box, the next ones go below it
        level = count - 1 - i                   # level 0 is the floor, so the first label gets the highest level
        shapes.append(make_box(label, center_x, level, box_w, dy))
    return shapes


# ---------- 4. ROW: cells touching each other, like an array, with index numbers ----------
def make_row(labels, show_index, row_y=ROW_Y):
    start_x = (CANVAS_W - CELL_W * len(labels)) / 2     # centers the whole row
    shapes = []
    for i, label in enumerate(labels):
        shapes.append({"kind": "cell", "x": round(start_x + i * CELL_W), "y": row_y,
                       "w": CELL_W, "h": BOX_H, "label": label,
                       "index": i if show_index else None})   # None = no number under the cell
    return shapes


# ---------- 4b. GRID: a table of cells, centered on the board ----------
def make_grid(table):
    rows, cols = len(table), len(table[0])
    cell_w = min(GRID_CELL_W, (CANVAS_W - 80) / cols)       # many columns = narrower cells
    cell_h = min(GRID_CELL_H, (CANVAS_H - 60) / rows)       # many rows = lower cells
    start_x = (CANVAS_W - cell_w * cols) / 2
    start_y = (CANVAS_H - cell_h * rows) / 2
    grid = []                                               # list of rows, each row a list of cell shapes
    for r in range(rows):
        grid.append([{"kind": "cell", "x": round(start_x + c * cell_w), "y": round(start_y + r * cell_h),
                      "w": round(cell_w), "h": round(cell_h), "label": table[r][c], "index": None}
                     for c in range(cols)])
    return grid


# ---------- 4c. TITLE: the name of a structure, written just above it ----------
def make_title(text, center_x, y):
    return {"kind": "title", "x": round(center_x), "y": round(max(y, 10)), "label": text}   # never above the top edge


# ---------- 5. ARROW: from the previous column to this one, at floor-box height ----------
def make_arrow(prev_center_x, center_x, box_w, dy=0):
    return {"kind": "arrow",
            "x1": round(prev_center_x + box_w / 2 + ARROW_GAP),    # right edge of previous box
            "x2": round(center_x - box_w / 2 - ARROW_GAP),         # left edge of this box
            "y": round(CANVAS_H - FLOOR - BOX_H / 2 + dy)}         # middle of a floor box (moved by dy)


# ---------- 6. CYCLE: steps on an oval in the middle, curved arrows between them ----------
def edge_point(cx, cy, ux, uy, half_w, half_h):
    # where a line leaving the box center in direction (ux, uy) crosses the box edge
    far = 1000000
    t_x = half_w / abs(ux) if ux != 0 else far
    t_y = half_h / abs(uy) if uy != 0 else far
    t = min(t_x, t_y)
    return cx + ux * t, cy + uy * t


def rotate(vx, vy, degrees):
    a = math.radians(degrees)
    return vx * math.cos(a) - vy * math.sin(a), vx * math.sin(a) + vy * math.cos(a)


def make_cycle(labels):
    n = len(labels)
    mid_x, mid_y = CANVAS_W / 2, CANVAS_H / 2           # the middle of the board
    half_w, half_h = CYCLE_BOX_W / 2, BOX_H / 2
    centers = []
    for i in range(n):                                  # first step at the top, then clockwise
        angle = math.radians(-90 + i * 360 / n)
        centers.append((mid_x + CYCLE_RX * math.cos(angle), mid_y + CYCLE_RY * math.sin(angle)))
    shapes = []
    for i in range(n):
        x, y = centers[i]
        shapes.append({"kind": "box", "x": round(x - half_w), "y": round(y - half_h),
                       "w": CYCLE_BOX_W, "h": BOX_H, "label": labels[i]})
        nx, ny = centers[(i + 1) % n]                   # the last step points back to the first
        length = math.hypot(nx - x, ny - y)
        ux, uy = (nx - x) / length, (ny - y) / length   # direction from this box to the next
        sx, sy = edge_point(x, y, ux, uy, half_w, half_h)       # start: edge of this box
        ex, ey = edge_point(nx, ny, -ux, -uy, half_w, half_h)   # end: edge of the next box
        sx, sy = sx + ux * ARROW_GAP, sy + uy * ARROW_GAP       # small gap before the boxes
        ex, ey = ex - ux * ARROW_GAP, ey - uy * ARROW_GAP
        mx, my = (sx + ex) / 2, (sy + ey) / 2           # middle of the straight line
        ox, oy = mx - mid_x, my - mid_y                 # direction away from the center
        o_len = math.hypot(ox, oy) or 1
        qx, qy = mx + ox / o_len * CYCLE_BEND, my + oy / o_len * CYCLE_BEND   # the curve bulges outward
        tx, ty = ex - qx, ey - qy                       # direction the curve arrives with
        t_len = math.hypot(tx, ty) or 1
        bx, by = -tx / t_len, -ty / t_len               # pointing backwards from the tip
        h1x, h1y = rotate(bx, by, 28)                   # the two sides of the arrow head
        h2x, h2y = rotate(bx, by, -28)
        shapes.append({"kind": "curve",
                       "x1": round(sx), "y1": round(sy), "qx": round(qx), "qy": round(qy),
                       "x2": round(ex), "y2": round(ey),
                       "h1x": round(ex + h1x * HEAD_LEN), "h1y": round(ey + h1y * HEAD_LEN),
                       "h2x": round(ex + h2x * HEAD_LEN), "h2y": round(ey + h2y * HEAD_LEN)})
    return shapes


# ---------- 6b. TYPES: one parent on top, its types below, a straight arrow to each ----------
def make_line_arrow(x1, y1, x2, y2):
    # a straight arrow with a head. It reuses the "curve" shape: the control point is the middle of the line
    length = math.hypot(x2 - x1, y2 - y1) or 1
    bx, by = (x1 - x2) / length, (y1 - y2) / length     # pointing backwards from the tip
    h1x, h1y = rotate(bx, by, 28)
    h2x, h2y = rotate(bx, by, -28)
    return {"kind": "curve",
            "x1": round(x1), "y1": round(y1), "qx": round((x1 + x2) / 2), "qy": round((y1 + y2) / 2),
            "x2": round(x2), "y2": round(y2),
            "h1x": round(x2 + h1x * HEAD_LEN), "h1y": round(y2 + h1y * HEAD_LEN),
            "h2x": round(x2 + h2x * HEAD_LEN), "h2y": round(y2 + h2y * HEAD_LEN)}


def make_types(labels):
    parent, kids = labels[0], labels[1:]
    n = len(kids)                                       # breadth: how many types sit side by side
    kid_w = min(170, (CANVAS_W - 80 - (n - 1) * TYPES_GAP) / n)   # more types = narrower boxes
    start_x = (CANVAS_W - (n * kid_w + (n - 1) * TYPES_GAP)) / 2  # centers the whole row of types
    kid_y = CANVAS_H - FLOOR - BOX_H                    # the types sit on the floor
    mid_x = CANVAS_W / 2
    shapes = [{"kind": "box", "x": round(mid_x - TYPES_PARENT_W / 2), "y": TYPES_PARENT_Y,
               "w": TYPES_PARENT_W, "h": BOX_H, "label": parent}]
    for i, kid in enumerate(kids):
        kid_x = start_x + i * (kid_w + TYPES_GAP)
        shapes.append({"kind": "box", "x": round(kid_x), "y": kid_y,
                       "w": round(kid_w), "h": BOX_H, "label": kid})
        shapes.append(make_line_arrow(mid_x, TYPES_PARENT_Y + BOX_H + ARROW_GAP,        # from the parent's bottom
                                      kid_x + kid_w / 2, kid_y - ARROW_GAP))             # to the top of this type
    return shapes


# ---------- 7. LAYOUT: rows go in the top band, boxes and stacks get a column each ----------
def layout(draws, slots=None):
    slots = slots or {}                                 # slots = where the row and the stacks sit (see pick_slots)
    row_y = slots.get("row_y", ROW_Y)
    dy = slots.get("stack_dy", 0)
    clean = [check_draw(d) for d in draws]
    columns = sum(1 for d in clean if d is not None and d["action"] not in ("row", "cycle", "types", "change", "grid", "highlight"))
    col_w = min(200, CANVAS_W / max(columns, 1))        # width of one column
    box_w = min(col_w - 50, 160)                        # leaves room between columns for arrows
    start_x = (CANVAS_W - col_w * columns) / 2          # centers all columns
    result = []
    column = 0
    prev_center = None                                  # center of the last drawn column
    row_cells = None                                    # the row on this board (None = no row yet)
    current = {}                                        # what each row cell says right now: (x, y) -> text
    groups = []                                         # every row, stack and box on this board, in order
    grid_cells = None                                   # the grid on this board: a list of rows of cells (None = no grid yet)
    for d in clean:
        if d is None:
            result.append([])                           # this sentence draws nothing
            continue
        if d["action"] == "grid":                       # a table fills its own board
            if grid_cells is None:
                grid_cells = make_grid(d["labels"])
                result.append([cell for r in grid_cells for cell in r])
                for r in grid_cells:
                    for cell in r:
                        current[(cell["x"], cell["y"])] = cell["label"]
            else:                                       # same table again: only the cells that differ change (no redraw)
                ops = []
                if len(d["labels"]) == len(grid_cells) and len(d["labels"][0]) == len(grid_cells[0]):
                    for r, row in enumerate(grid_cells):
                        for c, cell in enumerate(row):
                            new = d["labels"][r][c]
                            if current[(cell["x"], cell["y"])] != new:
                                ops.append({"kind": "update", "x": cell["x"], "y": cell["y"], "label": new})
                                current[(cell["x"], cell["y"])] = new
                result.append(ops)
            prev_center = None
            continue
        if d["action"] == "highlight":                  # mark ONE item: nothing is drawn or redrawn, the item just lights up
            spot = None                                 # the (x, y) of the item to mark
            if d["row"] is not None:                    # aimed at a grid cell
                if grid_cells is not None and d["row"] < len(grid_cells) and d["col"] < len(grid_cells[0]):
                    spot = grid_cells[d["row"]][d["col"]]
            else:                                       # aimed at item "at" of the latest row or stack (same pick as change)
                fits = [g for g in groups if d["at"] < len(g)]
                real = [g for g in fits if len(g) > 1]
                pick = (real or fits)[-1:]
                if pick:
                    spot = pick[0][d["at"]]
            result.append([{"kind": "highlight", "x": spot["x"], "y": spot["y"]}] if spot else [])   # nothing to mark = draws nothing
            continue
        if d["action"] == "change" and d.get("row") is not None:     # change ONE cell of the grid
            if grid_cells is not None and d["row"] < len(grid_cells) and d["col"] < len(grid_cells[0]):
                target = grid_cells[d["row"]][d["col"]]
                current[(target["x"], target["y"])] = d["labels"][0]
                result.append([{"kind": "update", "x": target["x"], "y": target["y"], "label": d["labels"][0]}])
            else:
                result.append([])                       # no grid on this board, or the cell is outside it
            continue
        if grid_cells is not None and d["action"] in ("row", "box", "stack"):
            result.append([])                           # the table is on the board: a row, box or stack would overlap it, so skip it
            continue
        if d["action"] == "change":                     # only ONE item changes, nothing is redrawn
            fits = [g for g in groups if d["at"] < len(g)]          # groups that have an item number "at"
            real = [g for g in fits if len(g) > 1]                  # prefer a real row or stack over a lone box
            pick = (real or fits)[-1:]                              # the latest one (or nothing)
            if pick:
                target = pick[0][d["at"]]               # the item's place on the board (x and y)
                current[(target["x"], target["y"])] = d["labels"][0]   # remember the new text (a later row compares with it)
                result.append([{"kind": "update", "x": target["x"], "y": target["y"], "label": d["labels"][0]}])
            else:
                result.append([])                       # nothing to change on this board
            continue
        if d["action"] == "types":
            result.append(make_types(d["labels"]))      # types fill their own board, like a cycle
            prev_center = None
            continue
        if d["action"] == "cycle":
            result.append(make_cycle(d["labels"]))      # a cycle fills the middle of its own board
            prev_center = None                          # no straight arrow from or to a cycle
            continue
        if d["action"] == "row":
            if row_cells is not None:                   # a row is already on the board
                ops = []
                if len(d["labels"]) == len(row_cells):  # same size: only the cells that differ change, nothing is redrawn
                    for cell, new in zip(row_cells, d["labels"]):
                        if current[(cell["x"], cell["y"])] != new:
                            ops.append({"kind": "update", "x": cell["x"], "y": cell["y"], "label": new})
                            current[(cell["x"], cell["y"])] = new
                else:                                   # different size: only the row is replaced, the rest of the board stays
                    for cell in row_cells:
                        ops.append({"kind": "remove", "x": cell["x"], "y": cell["y"]})   # the old cells fade out
                        current.pop((cell["x"], cell["y"]), None)
                    groups = [g for g in groups if g is not row_cells]
                    new_cells = make_row(d["labels"], d["index"], row_y)
                    ops.extend(new_cells)               # then the new row is drawn
                    groups.append(new_cells)
                    row_cells = new_cells
                    for cell in new_cells:
                        current[(cell["x"], cell["y"])] = cell["label"]
                result.append(ops)
            else:
                cells = make_row(d["labels"], d["index"], row_y)
                result.append(cells)
                groups.append(cells)                    # a later change can aim at one of these cells
                row_cells = cells
                for cell in cells:
                    current[(cell["x"], cell["y"])] = cell["label"]
            prev_center = None                          # a row is not a column: no arrow from it
            continue
        center_x = start_x + col_w * (column + 0.5)
        column = column + 1
        shapes = []
        if d["arrow"] and prev_center is not None:      # the first drawing has nothing to point from
            shapes.append(make_arrow(prev_center, center_x, box_w, dy))
        if d["action"] == "box":
            shapes.append(make_box(d["labels"][0], center_x, 0, box_w, dy))
        else:
            shapes.extend(make_stack(d["labels"], center_x, box_w, dy))
        result.append(shapes)
        groups.append([s for s in shapes if s["kind"] == "box"])   # the boxes of this column (first = top)
        prev_center = center_x
    return result



# ---------- 8. IMAGE SLOT: a picture sits in the middle of the board ----------
IMAGE_SIZE = 100        # a normal picture is 100 x 100 on the canvas
OPENING_SIZE = 180      # the opening picture is bigger (the board is empty then)
IMAGE_Y = 104           # a normal picture sits between the row band and the stacks

def image_slot(mode, y=None):
    # mode "opening": big, exactly in the center. "normal": small, at height y (from pick_slots)
    if mode == "opening":
        size = OPENING_SIZE
        y = (CANVAS_H - size) / 2
    else:
        size = IMAGE_SIZE
        if y is None:
            y = IMAGE_Y
    return {"x": round((CANVAS_W - size) / 2), "y": round(y), "size": size}


# ---------- 9. SLOTS: where the row, the picture and the stacks sit on ONE board ----------
# 1 kind alone: centered. 2 kinds: one up, one down (random). 3 kinds: the stack stays down,
# the row and the picture shuffle between the top and the middle.
def pick_slots(has_row, has_image, tallest_stack):
    # tallest_stack = boxes in the tallest column on this board (0 = no stack or box)
    slots = {"row_y": ROW_Y, "image_y": IMAGE_Y, "stack_dy": 0}      # defaults = the old fixed layout
    stack_h = tallest_stack * BOX_H + max(tallest_stack - 1, 0) * GAP
    floor_top = CANVAS_H - FLOOR - stack_h                           # top edge of the stack at dy = 0
    has_stack = tallest_stack > 0
    kinds = int(has_row) + int(has_image) + int(has_stack)
    up_first = random.random() < 0.5                                 # the random choice
    if kinds == 1:                                                   # alone: middle of the board
        slots["row_y"] = round((CANVAS_H - BOX_H) / 2 - 10)          # -10 leaves room for index numbers
        slots["image_y"] = round((CANVAS_H - IMAGE_SIZE) / 2)
        slots["stack_dy"] = round((CANVAS_H - stack_h) / 2 - floor_top)
    elif kinds == 2:                                                 # one on top, one at the bottom
        top, bottom = (20, CANVAS_H - FLOOR - IMAGE_SIZE)            # picture heights: top / bottom
        if has_row and has_image:
            if up_first:
                slots["row_y"], slots["image_y"] = ROW_Y, bottom
            else:
                slots["image_y"], slots["row_y"] = top, CANVAS_H - FLOOR - BOX_H - 20
        else:
            other_y_top = top
            if up_first:                                             # stack down (old position), other up
                slots["row_y"], slots["image_y"] = ROW_Y, other_y_top
            else:                                                    # stack up, other down
                slots["stack_dy"] = top - floor_top
                slots["row_y"], slots["image_y"] = CANVAS_H - FLOOR - BOX_H - 20, bottom
    elif kinds == 3:                                                 # stack down, row and picture shuffle
        if up_first:
            slots["row_y"], slots["image_y"] = 20, 108
        else:
            slots["image_y"], slots["row_y"] = 6, 116
    return slots

