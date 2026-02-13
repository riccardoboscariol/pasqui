#!/usr/bin/env python3
"""
Generate an MP4 video presentation for
"Artificial Intuition for Forecasting the Future"
Uses moviepy + Pillow to render frames, no external assets needed.
"""

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from moviepy import (
    VideoClip,
    TextClip,
    CompositeVideoClip,
    ColorClip,
    concatenate_videoclips,
)
import math
import random
import os

# ── Config ──────────────────────────────────────────────────────────────────
W, H = 1920, 1080
FPS = 30
BG_COLOR = (8, 8, 24)  # deep navy

# Durations per scene (seconds)
SCENE_DURATIONS = [7, 7, 7, 7, 7, 7, 8, 6]
FADE_DUR = 0.8  # cross-fade duration

# ── Helpers ─────────────────────────────────────────────────────────────────

def hex_to_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i : i + 2], 16) for i in (0, 2, 4))


GOLD = hex_to_rgb("#FFD700")
CYAN = hex_to_rgb("#00E5FF")
WHITE = (255, 255, 255)
LIGHT_GRAY = (180, 190, 210)
SOFT_BLUE = hex_to_rgb("#4FC3F7")
GREEN = hex_to_rgb("#66FF99")
MAGENTA = hex_to_rgb("#FF66FF")


def lerp(a, b, t):
    """Linear interpolation clamped to [0,1]."""
    t = max(0.0, min(1.0, t))
    return a + (b - a) * t


def ease_out(t):
    return 1 - (1 - t) ** 3


def ease_in_out(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


# ── Particle system (pre-computed for determinism) ──────────────────────────

class ParticleField:
    def __init__(self, n=80, seed=42):
        rng = random.Random(seed)
        self.particles = []
        for _ in range(n):
            self.particles.append({
                "x": rng.uniform(0, W),
                "y": rng.uniform(0, H),
                "vx": rng.uniform(-15, 15),
                "vy": rng.uniform(-10, 10),
                "r": rng.uniform(1.0, 3.0),
                "alpha": rng.uniform(0.15, 0.5),
                "color": rng.choice([GOLD, CYAN, SOFT_BLUE, WHITE]),
            })

    def draw(self, draw_ctx, t, global_alpha=1.0):
        for p in self.particles:
            x = (p["x"] + p["vx"] * t) % W
            y = (p["y"] + p["vy"] * t) % H
            r = p["r"]
            a = int(p["alpha"] * 255 * global_alpha)
            c = p["color"] + (a,)
            draw_ctx.ellipse([x - r, y - r, x + r, y + r], fill=c)


PARTICLES = ParticleField()


# ── Text drawing helpers ────────────────────────────────────────────────────

def get_font(size):
    """Try to load a decent font, fall back to default."""
    paths = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        "/usr/share/fonts/truetype/freefont/FreeSansBold.ttf",
    ]
    for fp in paths:
        if os.path.exists(fp):
            return ImageFont.truetype(fp, size)
    return ImageFont.load_default()


def get_font_regular(size):
    paths = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
        "/usr/share/fonts/truetype/freefont/FreeSans.ttf",
    ]
    for fp in paths:
        if os.path.exists(fp):
            return ImageFont.truetype(fp, size)
    return ImageFont.load_default()


def draw_centered_text(draw, y, text, font, color=(255, 255, 255, 255)):
    bbox = draw.textbbox((0, 0), text, font=font)
    tw = bbox[2] - bbox[0]
    x = (W - tw) // 2
    draw.text((x, y), text, font=font, fill=color)
    return bbox[3] - bbox[1]


def draw_text_with_offset(draw, x, y, text, font, color):
    draw.text((x, y), text, font=font, fill=color)


def draw_glow_line(draw, y, width, color, alpha=180):
    x0 = (W - width) // 2
    for thickness in range(6, 0, -1):
        a = alpha // (7 - thickness)
        c = color + (a,)
        draw.line([(x0, y), (x0 + width, y)], fill=c, width=thickness)


def slide_in_alpha(t, start, dur=0.8):
    """Return (offset_y, alpha) for a slide-in-from-below animation."""
    progress = ease_out(max(0, min(1, (t - start) / dur)))
    return int(lerp(60, 0, progress)), lerp(0, 255, progress)


# ── Scene renderers ─────────────────────────────────────────────────────────
# Each returns a PIL Image for the given time t (0..scene_duration).

def render_scene_1(t, dur):
    """Title scene."""
    img = Image.new("RGBA", (W, H), BG_COLOR + (255,))
    draw = ImageDraw.Draw(img)
    PARTICLES.draw(draw, t, global_alpha=0.4)

    # Decorative top line
    line_w = int(lerp(0, 800, ease_out(min(1, t / 1.5))))
    draw_glow_line(draw, 280, line_w, GOLD)

    # Title
    off, a = slide_in_alpha(t, 0.3)
    font_title = get_font(72)
    draw_centered_text(draw, 310 + off, "ARTIFICIAL INTUITION", font_title, GOLD + (int(a),))

    off, a = slide_in_alpha(t, 0.6)
    font_sub = get_font(48)
    draw_centered_text(draw, 410 + off, "for Forecasting the Future", font_sub, CYAN + (int(a),))

    # Bottom line
    if t > 1.0:
        line_w2 = int(lerp(0, 800, ease_out(min(1, (t - 1.0) / 1.5))))
        draw_glow_line(draw, 490, line_w2, GOLD)

    # Authors
    off, a = slide_in_alpha(t, 1.8)
    font_auth = get_font_regular(30)
    draw_centered_text(draw, 540 + off, "Riccardo Boscariol  \u00b7  Patrizio Tressoldi", font_auth, LIGHT_GRAY + (int(a),))

    # Institution
    off, a = slide_in_alpha(t, 2.2)
    font_inst = get_font_regular(24)
    draw_centered_text(draw, 600 + off, "Studium Patavinum \u2013 Universit\u00e0 di Padova", font_inst, LIGHT_GRAY + (int(a),))

    # Pre-registered badge
    off, a = slide_in_alpha(t, 3.0)
    font_badge = get_font(28)
    badge_text = "PRE-REGISTERED STUDY"
    bbox = draw.textbbox((0, 0), badge_text, font=font_badge)
    bw = bbox[2] - bbox[0] + 40
    bx = (W - bw) // 2
    by = 680 + off
    ai = int(a)
    draw.rounded_rectangle([bx, by, bx + bw, by + 50], radius=25, outline=CYAN + (ai,), width=2)
    draw_centered_text(draw, by + 10 + 0, badge_text, font_badge, CYAN + (ai,))

    return img


def render_scene_2(t, dur):
    """The Problem."""
    img = Image.new("RGBA", (W, H), BG_COLOR + (255,))
    draw = ImageDraw.Draw(img)
    PARTICLES.draw(draw, t + 100, global_alpha=0.3)

    off, a = slide_in_alpha(t, 0.2)
    draw_centered_text(draw, 120 + off, "THE PROBLEM", get_font(60), GOLD + (int(a),))

    off, a = slide_in_alpha(t, 0.6)
    draw_glow_line(draw, 210 + off, 600, GOLD, alpha=int(a * 180 / 255))

    lines = [
        ("Financial markets are inherently", 0.9),
        ("unpredictable and chaotic.", 1.1),
        ("", 0),
        ("Traditional models rely on rational analysis,", 1.6),
        ("but human decision-making is also driven", 1.8),
        ("by unconscious, intuitive processes.", 2.0),
        ("", 0),
        ("Can we measure and harness", 2.8),
        ("this \u201cartificial intuition\u201d?", 3.0),
    ]

    font_body = get_font_regular(34)
    y = 260
    for text, start in lines:
        if not text:
            y += 20
            continue
        off, a = slide_in_alpha(t, start)
        color = WHITE if "\u201c" not in text else CYAN
        draw_centered_text(draw, y + off, text, font_body, color + (int(a),))
        y += 55

    # Animated question mark pulse
    if t > 3.5:
        pulse = 0.5 + 0.5 * math.sin((t - 3.5) * 3)
        sz = int(120 + 20 * pulse)
        font_q = get_font(sz)
        ai = int(lerp(0, 200, min(1, (t - 3.5) / 1.0)))
        draw_centered_text(draw, H - 250, "?", font_q, GOLD + (ai,))

    return img


def render_scene_3(t, dur):
    """The Insight \u2013 Decision Reliability."""
    img = Image.new("RGBA", (W, H), BG_COLOR + (255,))
    draw = ImageDraw.Draw(img)
    PARTICLES.draw(draw, t + 200, global_alpha=0.3)

    off, a = slide_in_alpha(t, 0.2)
    draw_centered_text(draw, 120 + off, "THE INSIGHT", get_font(60), CYAN + (int(a),))

    off, a = slide_in_alpha(t, 0.5)
    draw_glow_line(draw, 210 + off, 600, CYAN, alpha=int(a * 180 / 255))

    off, a = slide_in_alpha(t, 0.8)
    draw_centered_text(draw, 270 + off, "Decision Reliability", get_font(44), WHITE + (int(a),))

    blocks = [
        ("When people make consistent choices,", 1.3),
        ("their decisions tend to be more accurate.", 1.5),
        ("", 0),
        ("High reliability = High confidence = Better accuracy", 2.2),
        ("", 0),
        ("This applies even to unconscious,", 3.0),
        ("gut-level decisions about future events.", 3.2),
    ]

    font_body = get_font_regular(32)
    y = 370
    for text, start in blocks:
        if not text:
            y += 20
            continue
        off, a = slide_in_alpha(t, start)
        color = GREEN if "High reliability" in text else LIGHT_GRAY
        draw_centered_text(draw, y + off, text, font_body, color + (int(a),))
        y += 55

    # Animated reliability meter
    if t > 2.5:
        prog = ease_in_out(min(1, (t - 2.5) / 2.0))
        bar_w = 500
        bar_h = 20
        bx = (W - bar_w) // 2
        by = H - 200
        draw.rounded_rectangle([bx, by, bx + bar_w, by + bar_h], radius=10,
                               outline=LIGHT_GRAY + (150,), width=2)
        fill_w = int(bar_w * prog)
        if fill_w > 4:
            # gradient-like fill
            for i in range(fill_w):
                ratio = i / bar_w
                r = int(lerp(CYAN[0], GREEN[0], ratio))
                g = int(lerp(CYAN[1], GREEN[1], ratio))
                b = int(lerp(CYAN[2], GREEN[2], ratio))
                draw.line([(bx + i, by + 2), (bx + i, by + bar_h - 2)], fill=(r, g, b, 220))
        # Label
        pct = int(prog * 100)
        font_pct = get_font(28)
        draw_centered_text(draw, by - 40, f"Reliability: {pct}%", font_pct, GREEN + (200,))

    return img


def render_scene_4(t, dur):
    """The Experiment."""
    img = Image.new("RGBA", (W, H), BG_COLOR + (255,))
    draw = ImageDraw.Draw(img)
    PARTICLES.draw(draw, t + 300, global_alpha=0.3)

    off, a = slide_in_alpha(t, 0.2)
    draw_centered_text(draw, 100 + off, "THE EXPERIMENT", get_font(60), GOLD + (int(a),))

    off, a = slide_in_alpha(t, 0.5)
    draw_glow_line(draw, 190 + off, 700, GOLD, alpha=int(a * 180 / 255))

    # Steps as boxes
    steps = [
        ("\u2460  Hidden stock stimulus flashed (16ms)", 1.0, CYAN),
        ("\u2461  Participant makes intuitive LEFT/RIGHT choice", 1.8, SOFT_BLUE),
        ("\u2462  Decision speed & consistency recorded", 2.6, GREEN),
        ("\u2463  Repeat across 400 trials per stock", 3.4, MAGENTA),
    ]

    y = 260
    font_step = get_font_regular(32)
    for text, start, color in steps:
        off, a = slide_in_alpha(t, start)
        ai = int(a)
        # Box background
        box_w = 900
        bx = (W - box_w) // 2
        draw.rounded_rectangle([bx, y + off - 5, bx + box_w, y + off + 55],
                               radius=12, fill=(30, 30, 60, ai // 2), outline=color + (ai,), width=2)
        draw_text_with_offset(draw, bx + 25, y + off + 8, text, font_step, color + (ai,))
        y += 90

    # Subliminal flash animation
    if t > 4.5:
        flash_t = (t - 4.5) % 1.5
        if flash_t < 0.05:
            # Brief bright flash
            overlay = Image.new("RGBA", (W, H), (255, 255, 255, 40))
            img = Image.alpha_composite(img, overlay)
            draw = ImageDraw.Draw(img)
        font_ms = get_font(24)
        ai = int(lerp(0, 180, min(1, (t - 4.5) / 1.0)))
        draw_centered_text(draw, H - 150, "16ms subliminal exposure \u2014 below conscious awareness",
                           font_ms, LIGHT_GRAY + (ai,))

    return img


def render_scene_5(t, dur):
    """The Model \u2013 ML pipeline."""
    img = Image.new("RGBA", (W, H), BG_COLOR + (255,))
    draw = ImageDraw.Draw(img)
    PARTICLES.draw(draw, t + 400, global_alpha=0.25)

    off, a = slide_in_alpha(t, 0.2)
    draw_centered_text(draw, 100 + off, "THE MODEL", get_font(60), CYAN + (int(a),))

    off, a = slide_in_alpha(t, 0.5)
    draw_glow_line(draw, 190 + off, 600, CYAN, alpha=int(a * 180 / 255))

    # Pipeline steps
    pipeline = [
        ("Behavioral Features", "RT, accuracy, consistency", 1.0),
        ("\u2193", "", 1.4),
        ("Gradient Boosting", "XGBoost / LightGBM", 1.6),
        ("\u2193", "", 2.0),
        ("Probability Output", "P(stock goes up)", 2.2),
        ("\u2193", "", 2.6),
        ("Aggregated Forecast", "Weighted ensemble", 2.8),
    ]

    y = 240
    font_pipe = get_font(30)
    font_desc = get_font_regular(24)
    for title, desc, start in pipeline:
        off, a = slide_in_alpha(t, start)
        ai = int(a)
        if title == "\u2193":
            draw_centered_text(draw, y + off, title, get_font(36), GOLD + (ai,))
            y += 40
        else:
            box_w = 600
            bx = (W - box_w) // 2
            draw.rounded_rectangle([bx, y + off, bx + box_w, y + off + 65],
                                   radius=15, fill=(20, 30, 60, ai // 2),
                                   outline=SOFT_BLUE + (ai,), width=2)
            draw_centered_text(draw, y + off + 5, title, font_pipe, WHITE + (ai,))
            draw_centered_text(draw, y + off + 38, desc, font_desc, LIGHT_GRAY + (ai,))
            y += 80

    # Validation note
    off, a = slide_in_alpha(t, 4.0)
    font_note = get_font_regular(26)
    draw_centered_text(draw, H - 140 + off, "5-fold cross-validation \u00b7 LOOCV \u00b7 Bayesian optimization",
                       font_note, GREEN + (int(a),))

    return img


def render_scene_6(t, dur):
    """50 Pre-registered events."""
    img = Image.new("RGBA", (W, H), BG_COLOR + (255,))
    draw = ImageDraw.Draw(img)
    PARTICLES.draw(draw, t + 500, global_alpha=0.2)

    off, a = slide_in_alpha(t, 0.2)
    draw_centered_text(draw, 80 + off, "50 PRE-REGISTERED EVENTS", get_font(54), GOLD + (int(a),))

    off, a = slide_in_alpha(t, 0.5)
    draw_glow_line(draw, 160 + off, 800, GOLD, alpha=int(a * 180 / 255))

    stocks = ["AAPL", "MSFT", "GOOGL", "AMZN", "TSLA", "META", "NVDA", "JPM"]
    colors = [CYAN, SOFT_BLUE, GREEN, MAGENTA, GOLD, WHITE, CYAN, GREEN]

    font_stock = get_font(28)
    font_small = get_font_regular(22)

    # Grid layout: 2 rows x 4 cols
    cols, rows = 4, 2
    cell_w, cell_h = 400, 180
    grid_w = cols * cell_w
    grid_h = rows * cell_h
    x0 = (W - grid_w) // 2
    y0 = 210

    for idx, (stock, color) in enumerate(zip(stocks, colors)):
        row, col = divmod(idx, cols)
        cx = x0 + col * cell_w + cell_w // 2
        cy = y0 + row * cell_h + cell_h // 2

        delay = 0.8 + idx * 0.3
        off, a = slide_in_alpha(t, delay, dur=0.6)
        ai = int(a)

        # Card
        cw, ch = 360, 150
        draw.rounded_rectangle([cx - cw // 2, cy - ch // 2 + off, cx + cw // 2, cy + ch // 2 + off],
                               radius=15, fill=(20, 25, 50, ai // 2), outline=color + (ai,), width=2)
        draw_centered_text(draw, cy - 40 + off, stock, font_stock, color + (ai,))
        draw_centered_text(draw, cy + 5 + off, "~400 trials each", font_small, LIGHT_GRAY + (ai,))
        draw_centered_text(draw, cy + 35 + off, "50 participants", font_small, LIGHT_GRAY + (ai // 2,))

    # Total
    off, a = slide_in_alpha(t, 4.5)
    font_total = get_font(36)
    draw_centered_text(draw, H - 160 + off, "Total: ~20,000 binary predictions", font_total, GOLD + (int(a),))

    return img


def render_scene_7(t, dur):
    """Statistical Framework."""
    img = Image.new("RGBA", (W, H), BG_COLOR + (255,))
    draw = ImageDraw.Draw(img)
    PARTICLES.draw(draw, t + 600, global_alpha=0.25)

    off, a = slide_in_alpha(t, 0.2)
    draw_centered_text(draw, 100 + off, "STATISTICAL FRAMEWORK", get_font(54), CYAN + (int(a),))

    off, a = slide_in_alpha(t, 0.5)
    draw_glow_line(draw, 180 + off, 700, CYAN, alpha=int(a * 180 / 255))

    metrics = [
        ("Binomial Test", "Is accuracy > 50% chance?", "\u03b1 = 0.05", 1.0, GOLD),
        ("Brier Score", "Calibration of probabilities", "Lower = Better", 1.8, SOFT_BLUE),
        ("Bayes Factor", "Evidence strength for H\u2081", "BF > 3 = Substantial", 2.6, GREEN),
        ("Effect Size", "Practical significance", "Cohen\u2019s d / h", 3.4, MAGENTA),
    ]

    y = 240
    font_title = get_font(32)
    font_desc = get_font_regular(26)
    font_val = get_font(24)

    for title, desc, value, start, color in metrics:
        off, a = slide_in_alpha(t, start)
        ai = int(a)

        box_w = 850
        bx = (W - box_w) // 2
        draw.rounded_rectangle([bx, y + off, bx + box_w, y + off + 90],
                               radius=15, fill=(20, 25, 50, ai // 2),
                               outline=color + (ai,), width=2)

        draw_text_with_offset(draw, bx + 30, y + off + 10, title, font_title, color + (ai,))
        draw_text_with_offset(draw, bx + 30, y + off + 50, desc, font_desc, LIGHT_GRAY + (ai,))

        # Value on right
        bbox = draw.textbbox((0, 0), value, font=font_val)
        vw = bbox[2] - bbox[0]
        draw_text_with_offset(draw, bx + box_w - vw - 30, y + off + 30, value, font_val, WHITE + (ai,))

        y += 115

    # Note
    off, a = slide_in_alpha(t, 5.0)
    font_note = get_font_regular(24)
    draw_centered_text(draw, H - 130 + off,
                       "All analyses pre-registered before data collection",
                       font_note, GREEN + (int(a),))

    return img


def render_scene_8(t, dur):
    """Finale / CTA."""
    img = Image.new("RGBA", (W, H), BG_COLOR + (255,))
    draw = ImageDraw.Draw(img)
    PARTICLES.draw(draw, t + 700, global_alpha=0.5)

    # Pulsating glow circle in center
    pulse = 0.5 + 0.5 * math.sin(t * 2)
    r = int(120 + 40 * pulse)
    cx, cy = W // 2, H // 2 - 60
    for ring in range(r, r - 60, -2):
        a = int(30 * (1 - (r - ring) / 60))
        draw.ellipse([cx - ring, cy - ring, cx + ring, cy + ring],
                     outline=GOLD + (a,), width=1)

    off, a = slide_in_alpha(t, 0.3)
    draw_centered_text(draw, 200 + off, "CAN UNCONSCIOUS PROCESSES", get_font(50), WHITE + (int(a),))

    off, a = slide_in_alpha(t, 0.6)
    draw_centered_text(draw, 270 + off, "PREDICT THE MARKET?", get_font(50), GOLD + (int(a),))

    off, a = slide_in_alpha(t, 1.5)
    draw_centered_text(draw, 420 + off, "The answer lies in the data.", get_font_regular(36), CYAN + (int(a),))

    off, a = slide_in_alpha(t, 2.5)
    draw_glow_line(draw, 520 + off, 500, GOLD, alpha=int(a * 180 / 255))

    off, a = slide_in_alpha(t, 3.0)
    draw_centered_text(draw, 560 + off, "Studium Patavinum", get_font(32), WHITE + (int(a),))
    draw_centered_text(draw, 610 + off, "Universit\u00e0 di Padova", get_font_regular(28), LIGHT_GRAY + (int(a),))

    off, a = slide_in_alpha(t, 3.8)
    draw_centered_text(draw, H - 160 + off, "Boscariol & Tressoldi \u00b7 2025", get_font_regular(26), LIGHT_GRAY + (int(a),))

    return img


# ── Scene list ──────────────────────────────────────────────────────────────

SCENES = [
    render_scene_1,
    render_scene_2,
    render_scene_3,
    render_scene_4,
    render_scene_5,
    render_scene_6,
    render_scene_7,
    render_scene_8,
]


# ── Build video ─────────────────────────────────────────────────────────────

def make_scene_clip(scene_fn, duration):
    """Create a VideoClip from a scene render function."""
    def make_frame(t):
        img = scene_fn(t, duration)
        return np.array(img.convert("RGB"))
    return VideoClip(make_frame, duration=duration).with_fps(FPS)


def main():
    print("Generating scenes...")
    clips = []
    for i, (scene_fn, dur) in enumerate(zip(SCENES, SCENE_DURATIONS)):
        print(f"  Scene {i + 1}/{len(SCENES)} ({dur}s)")
        clip = make_scene_clip(scene_fn, dur)
        # Add fade in/out
        clip = clip.with_effects([
            # We'll handle fades manually via crossfade in concatenation
        ])
        clips.append(clip)

    print("Concatenating with cross-fades...")
    from moviepy import vfx

    # Apply fade in/out to each clip for smooth transitions
    processed = []
    for i, clip in enumerate(clips):
        effects = []
        if i > 0:
            effects.append(vfx.FadeIn(FADE_DUR))
        if i < len(clips) - 1:
            effects.append(vfx.FadeOut(FADE_DUR))
        if effects:
            clip = clip.with_effects(effects)
        processed.append(clip)

    video = concatenate_videoclips(processed, method="compose")

    output_path = "/home/user/pasqui/presentation.mp4"
    print(f"Writing video to {output_path} ...")
    video.write_videofile(
        output_path,
        fps=FPS,
        codec="libx264",
        preset="medium",
        bitrate="5000k",
        logger="bar",
    )
    print(f"Done! Video saved to {output_path}")


if __name__ == "__main__":
    main()
