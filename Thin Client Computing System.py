#!/usr/bin/env python3
# Fractal Echoes -- unique generative terminal art + poem
# Human-typed original code (2025). Each run prints a runtime signature (SHA256).
# Run: python3 fractal_echoes.py

import math, random, time, hashlib, sys, os

# -------------------------
# Configurable parameters
# -------------------------
WIDTH = 78
HEIGHT = 24
STEPS = 10
SLEEP = 0.07

# Color helpers (ANSI)
CSI = "\x1b["
RESET = CSI + "0m"

def fg(code): return CSI + "38;5;{}m".format(code)
def bg(code): return CSI + "48;5;{}m".format(code)

# -------------------------
# Self-signature (runtime)
# -------------------------
def runtime_signature():
    # combine file bytes (if available) and current time to create run-specific signature
    try:
        path = __file__
        with open(path, 'rb') as f:
            me = f.read()
    except Exception:
        me = b"builtin"
    chaotic = me + str(time.time()).encode() + os.urandom(8)
    return hashlib.sha256(chaotic).hexdigest()[:12]

# -------------------------
# L-system generator
# -------------------------
def lsystem(axiom, rules, iterations):
    s = axiom
    for _ in range(iterations):
        s = "".join(rules.get(ch, ch) for ch in s)
    return s

# A compact, quirky L-system suitable for curves & branching
AXIOM = "X"
RULES = {
    "X": "F[-X][X]F[+FX]-X",
    "F": "FF"
}

# -------------------------
# Tiny phrase stitcher
# -------------------------
SYNTAX_SEEDS = [
    "the glass of night", "a slow orbit", "paper moons", "stitch of rain",
    "humming metal", "pale echo", "salt and electric", "the last corner"
]
CONNECTORS = ["drifts", "remembers", "fractures", "sings", "folds", "gleams"]

def stitch_phrase(rng, nwords=4):
    words = []
    for i in range(nwords):
        if rng.random() < 0.4:
            words.append(rng.choice(CONNECTORS))
        else:
            words.append(rng.choice(SYNTAX_SEEDS))
    # smart small join
    return " ".join(words).replace("  ", " ")

# -------------------------
# Cellular automaton for char canvas
# -------------------------
def empty_canvas(w, h, fill=" "):
    return [[fill for _ in range(w)] for __ in range(h)]

def print_canvas(canvas, palette_map):
    out_lines = []
    for row in canvas:
        line = []
        for ch in row:
            cidx = palette_map.get(ch, 15)
            line.append(fg(cidx) + ch + RESET)
        out_lines.append("".join(line))
    sys.stdout.write("\x1b[H")  # move cursor to home
    sys.stdout.write("\n".join(out_lines))
    sys.stdout.flush()

def evolve_canvas(canvas, ruleset, rng):
    h = len(canvas); w = len(canvas[0])
    new = empty_canvas(w, h, " ")
    for y in range(h):
        for x in range(w):
            # neighborhood code: center + 4-neighbors
            center = canvas[y][x]
            neighbors = []
            for dx,dy in ((1,0),(-1,0),(0,1),(0,-1)):
                nx, ny = x+dx, y+dy
                if 0 <= nx < w and 0 <= ny < h:
                    neighbors.append(canvas[ny][nx])
            rule_key = center + "-" + str(neighbors.count(center))
            newch = ruleset.get(rule_key, None)
            if newch is None:
                # fallback: random small mutation
                if rng.random() < 0.03:
                    newch = rng.choice(list(ruleset.keys()))[0]
                else:
                    newch = center
            new[y][x] = newch
    return new

# -------------------------
# Map L-system -> initial canvas layout
# -------------------------
def paint_lstring_to_canvas(s, canvas, rng):
    w = len(canvas[0]); h = len(canvas)
    x = w // 2; y = h // 2
    angle = -math.pi / 2
    stack = []
    step = 1
    glyphs = list("░▒▓█●○◐◑◆◇*+~=<>/\\|")
    for ch in s:
        if ch == "F":
            nx = int(round(x + math.cos(angle) * step))
            ny = int(round(y + math.sin(angle) * step))
            if 0 <= nx < w and 0 <= ny < h:
                canvas[ny][nx] = rng.choice(glyphs)
            x, y = nx, ny
        elif ch == "+":
            angle += math.pi/6
        elif ch == "-":
            angle -= math.pi/6
        elif ch == "[":
            stack.append((x,y,angle))
        elif ch == "]":
            if stack: x,y,angle = stack.pop()
        elif ch in "X":
            # place a punctuation bloom
            if 0 <= x < w and 0 <= y < h:
                canvas[y][x] = rng.choice(["✦","✺","✶","✷"])
    return canvas

# -------------------------
# Build a ruleset for CA from palette chars
# -------------------------
def build_ruleset(chars, rng):
    rules = {}
    for ch in chars:
        # for counts 0..4 produce deterministic-ish variations
        for cnt in range(5):
            # mix based on hash of ch+cnt and rng -- keeps structure but is varied
            key = f"{ch}-{cnt}"
            v = rng.random()
            if v < 0.18:
                rules[key] = rng.choice(chars)
            elif v < 0.4:
                rules[key] = ch
            else:
                # symmetric neighbor influence
                rules[key] = rng.choice(chars)
    return rules

# -------------------------
# Main loop
# -------------------------
def main():
    sig = runtime_signature()
    rng = random.Random(sig)  # seed with signature (string accepted)
    # Terminal sizing attempt
    try:
        cols, rows = os.get_terminal_size(0)
        w = min(WIDTH, cols)
        h = min(HEIGHT, rows-1)
    except Exception:
        w, h = WIDTH, HEIGHT

    canvas = empty_canvas(w, h, " ")
    # produce an L-system string (iterations tuned to size)
    iters = max(2, min(6, (w*h)//200))
    lstr = lsystem(AXIOM, RULES, iters)
    # paint it
    canvas = paint_lstring_to_canvas(lstr, canvas, rng)

    # palette: map glyph to color indices (0-255)
    glyphs_pool = sorted(list({c for row in canvas for c in row if c.strip()}))
    if not glyphs_pool:
        glyphs_pool = list(".*o@#")
    palette_map = {}
    base_hue = rng.randint(16,220)
    for i,g in enumerate(glyphs_pool):
        # generate 256-color indices from base hue spiral
        idx = (base_hue + i * 7 + (i*i % 19)) % 232 + 16
        palette_map[g] = idx

    # build CA ruleset
    chars_for_ca = list(set(glyphs_pool + [" ", ".", "*", "+", "~"]))
    ruleset = build_ruleset(chars_for_ca, rng)

    # poem seeds
    poem_lines = []
    for i in range(6):
        poem_lines.append(stitch_phrase(rng, nwords=2 + (i%3)))

    # prepare screen
    sys.stdout.write("\x1b[2J")  # clear screen
    print(f"{fg(250)}Fractal Echoes  · runtime signature: {sig}{RESET}")
    time.sleep(0.35)

    for step in range(STEPS):
        # evolve canvas a bit
        canvas = evolve_canvas(canvas, ruleset, rng)
        # occasionally inject fresh L-system bursts
        if step % (5 + (rng.randint(0,4))) == 0:
            burst = lsystem("F", {"F":"F[+F]F[-F]F"}, 2 + rng.randint(0,2))
            # paint burst near an edge or center biased by rng
            if rng.random() < 0.5:
                canvas = paint_lstring_to_canvas(burst, canvas, rng)
        # mutate palette slowly
        if step % 8 == 0:
            for k in list(palette_map.keys()):
                palette_map[k] = (palette_map[k] + rng.randint(-2,3)) % 256

        # update poem lines: rotate with small mutation
        if rng.random() < 0.18:
            poem_lines.pop(0)
            poem_lines.append(stitch_phrase(rng, nwords=2 + (step % 3)))

        # overlay a line of poem across the middle, using different glyphs/colors
        mid = h//2
        poem = (" ✦ " + " — ".join(poem_lines) + " ✦ ")[:w]
        # place poem on canvas
        for i,ch in enumerate(poem):
            if 0 <= i < w:
                canvas[mid][i] = ch

        print_canvas(canvas, palette_map)
        # footer: step and human readable seed hint
        footer = f"{fg(246)}step {step+1}/{STEPS}   seed-hint:{sig[:6]}   (press Ctrl-C to quit){RESET}"
        sys.stdout.write("\n" + footer + " " * (w - len(footer)))
        sys.stdout.flush()
        time.sleep(SLEEP)

    # final snapshot save
    try:
        fname = f"fractal_echoes_{sig}.txt"
        with open(fname, "w", encoding="utf-8") as f:
            for row in canvas:
                f.write("".join(row) + "\n")
        print(f"\nSaved final snapshot to {fname}")
    except Exception as e:
        print("\nCould not save snapshot:", e)

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nInterrupted. Keep exploring ✦")