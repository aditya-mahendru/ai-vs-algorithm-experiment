"""
Generates the dot images and the conditions files for the AI vs Algorithm
advice experiment. Deterministic (fixed seed), so another group can rebuild
exactly the same materials.

Run from this folder:  python generate_stimuli.py
Outputs:
  stimuli/practice.png, stimuli/img1.png ... img8.png
  conditions/practice.csv, conditions/version_A.csv, conditions/version_B.csv
  stimuli/stimulus_key.csv  (true counts + advice, for the report)
"""
import csv
import math
import os
import random

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
COND = os.path.join(ROOT, "conditions")
os.makedirs(COND, exist_ok=True)

SIZE = 900            # px, square image
MARGIN = 30           # keep dots off the edge
RADIUS = 7            # dot radius in px
MIN_GAP = 4           # min px between dot edges (no overlaps)
BG = (247, 246, 242)
DOT = (27, 36, 51)

# Two matched blocks: block 1 = images 1-4, block 2 = images 5-8.
# Each block covers the same range of counts, and within each block
# two advice values sit above the true count and two below.
# (true_count, advice offset as a fraction of the true count)
STIMULI = {
    "img1": (172, +0.08),
    "img2": (248, -0.07),
    "img3": (331, +0.09),
    "img4": (412, -0.08),
    "img5": (189, -0.08),
    "img6": (266, +0.09),
    "img7": (352, -0.07),
    "img8": (438, +0.08),
}
PRACTICE = ("practice", 120)

# Display order interleaves the blocks so the labels alternate trial by trial.
TRIAL_ORDER = ["img1", "img5", "img2", "img6", "img3", "img7", "img4", "img8"]
BLOCK1 = {"img1", "img2", "img3", "img4"}

SOURCES = {"AI": "An AI system", "algorithm": "An algorithm"}


def make_image(name, n, seed):
    rng = random.Random(seed)
    pts = []
    min_d = 2 * RADIUS + MIN_GAP
    tries = 0
    while len(pts) < n:
        tries += 1
        if tries > 500_000:
            raise RuntimeError(f"could not place {n} dots for {name}")
        x = rng.uniform(MARGIN + RADIUS, SIZE - MARGIN - RADIUS)
        y = rng.uniform(MARGIN + RADIUS, SIZE - MARGIN - RADIUS)
        if all(math.hypot(x - px, y - py) >= min_d for px, py in pts):
            pts.append((x, y))
    img = Image.new("RGB", (SIZE, SIZE), BG)
    d = ImageDraw.Draw(img)
    for x, y in pts:
        d.ellipse([x - RADIUS, y - RADIUS, x + RADIUS, y + RADIUS], fill=DOT)
    img.save(os.path.join(HERE, f"{name}.png"))
    return len(pts)


def main():
    key_rows = []
    pname, pn = PRACTICE
    make_image(pname, pn, seed=1000)

    advice = {}
    for i, (name, (n, off)) in enumerate(STIMULI.items()):
        count = make_image(name, n, seed=2000 + i)
        assert count == n
        advice[name] = round(n * (1 + off))
        key_rows.append({"image": name, "true_count": n,
                         "advice": advice[name],
                         "advice_offset_pct": round(off * 100),
                         "block": 1 if name in BLOCK1 else 2})

    with open(os.path.join(HERE, "stimulus_key.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(key_rows[0].keys()))
        w.writeheader()
        w.writerows(key_rows)

    fields = ["trial_n", "image_file", "image_id", "true_count", "advice",
              "label", "source", "source_title", "advice_text"]

    # Practice: no advice is shown, but the row keeps the same columns.
    with open(os.path.join(COND, "practice.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerow({"trial_n": 0, "image_file": "stimuli/practice.png",
                    "image_id": "practice", "true_count": pn, "advice": "",
                    "label": "", "source": "", "source_title": "", "advice_text": ""})

    for version in ("A", "B"):
        rows = []
        for t, name in enumerate(TRIAL_ORDER, start=1):
            in_b1 = name in BLOCK1
            if version == "A":
                label = "AI" if in_b1 else "algorithm"
            else:
                label = "algorithm" if in_b1 else "AI"
            adv = advice[name]
            rows.append({
                "trial_n": t,
                "image_file": f"stimuli/{name}.png",
                "image_id": name,
                "true_count": STIMULI[name][0],
                "advice": adv,
                "label": label,
                "source": SOURCES[label].replace("An ", "an ", 1),   # "an AI system"
                "source_title": SOURCES[label],                     # "An AI system"
                # Identical sentence in every condition except the source noun.
                "advice_text": f"{SOURCES[label]} estimated this image contains {adv} dots.",
            })
        with open(os.path.join(COND, f"version_{version}.csv"), "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=fields)
            w.writeheader()
            w.writerows(rows)

    print("Done: 9 images, stimulus_key.csv, practice/version_A/version_B conditions.")


if __name__ == "__main__":
    main()
