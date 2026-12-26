#!/usr/bin/env python3
"""One image: a joyful young woman splashing in shallow beach waves.

Original deterministic Pillow illustration, drawn at 4x and downscaled
to the required 1024x1024 PNG. No text, no watermark, no collage.
"""
import math
import os
import random

from PIL import Image, ImageDraw, ImageFilter

S = 4                 # supersample factor
W = H = 1024 * S


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def vgrad(draw, y0, y1, top, bottom, x0=0, x1=W):
    for y in range(y0, y1):
        t = (y - y0) / max(1, y1 - y0)
        draw.line([(x0, y), (x1, y)], fill=lerp(top, bottom, t))


def thick_line(draw, pts, width, fill):
    draw.line(pts, fill=fill, width=width, joint="curve")
    r = width // 2
    for x, y in (pts[0], pts[-1]):
        draw.ellipse([x - r, y - r, x + r, y + r], fill=fill)


def blob(draw, cx, cy, rx, ry, fill):
    draw.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=fill)


def sparkle(draw, cx, cy, r, fill=(255, 255, 255)):
    draw.polygon([(cx, cy - r), (cx + r // 4, cy - r // 4),
                  (cx + r, cy), (cx + r // 4, cy + r // 4),
                  (cx, cy + r), (cx - r // 4, cy + r // 4),
                  (cx - r, cy), (cx - r // 4, cy - r // 4)], fill=fill)


def cloud(draw, cx, cy, scale):
    white = (255, 252, 245)
    for dx, dy, rx, ry in [(-150, 20, 150, 62), (0, -30, 190, 88),
                           (160, 25, 145, 58), (30, 45, 210, 55)]:
        blob(draw, cx + dx * scale // 4, cy + dy * scale // 4,
             rx * scale // 4, ry * scale // 4, white)


def wave_band(draw, y_base, amp, wavelength, phase, fill, bottom):
    pts = []
    for x in range(0, W + 40, 40):
        y = y_base + int(amp * math.sin(phase + x / wavelength))
        pts.append((x, y))
    draw.polygon(pts + [(W, bottom), (0, bottom)], fill=fill)
    return pts


def foam_scallops(draw, y_base, amp, wavelength, phase, r, fill=(255, 255, 255)):
    x = -r
    while x < W + r:
        y = y_base + int(amp * math.sin(phase + x / wavelength))
        blob(draw, x, y, r, int(r * 0.55), fill)
        x += int(r * 1.35)


def droplets(draw, rng, cx, cy, spread_x, spread_y, n, r_max):
    for _ in range(n):
        x = cx + rng.randint(-spread_x, spread_x)
        y = cy + rng.randint(-spread_y, spread_y // 2)
        r = rng.randint(r_max // 3, r_max)
        blob(draw, x, y, r, int(r * 1.25), (235, 252, 255))
        blob(draw, x - r // 3, y - r // 3, max(3, r // 3), max(3, r // 3),
             (255, 255, 255))


def splash_crown(draw, cx, cy, scale):
    """Arc of white foam spikes + droplets around a foot/hand."""
    for i in range(-4, 5):
        ang = math.radians(-90 + i * 20)
        length = scale * (1.0 - abs(i) * 0.10)
        x2 = cx + int(length * math.cos(ang))
        y2 = cy + int(length * math.sin(ang))
        thick_line(draw, [(cx, cy), (x2, y2)], max(10, scale // 7),
                   (240, 253, 255))
        blob(draw, x2, y2, scale // 9, scale // 9, (255, 255, 255))
    blob(draw, cx, cy, int(scale * 0.92), int(scale * 0.24), (255, 255, 255))
    blob(draw, cx, cy - scale // 8, int(scale * 0.8), int(scale * 0.26),
         (205, 244, 252))


def draw_woman(draw, rng):
    skin = (238, 172, 128)
    skin_shadow = (214, 140, 98)
    hair = (92, 48, 28)
    hair_light = (140, 82, 44)
    dress = (255, 92, 110)          # coral sundress, pops on turquoise
    dress_dark = (226, 58, 84)
    dress_light = (255, 150, 158)

    cx = W // 2
    head_cy = 1020
    head_r = 262

    # --- flowing hair behind everything (wind-blown to her left) ---
    hair_pts = [
        (cx - 60, head_cy - 340), (cx + 330, head_cy - 260),
        (cx + 380, head_cy + 60), (cx + 300, head_cy + 420),
        (cx + 430, head_cy + 640), (cx + 180, head_cy + 560),
        (cx + 210, head_cy + 820), (cx - 40, head_cy + 640),
        (cx - 330, head_cy + 780), (cx - 260, head_cy + 430),
        (cx - 560, head_cy + 520), (cx - 430, head_cy + 200),
        (cx - 640, head_cy + 60), (cx - 420, head_cy - 60),
        (cx - 520, head_cy - 300), (cx - 260, head_cy - 380),
    ]
    draw.polygon(hair_pts, fill=hair)
    # soften the silhouette with overlapping wavy locks
    for lx, ly, lr in [(-430, -120, 190), (-360, 180, 200), (-300, 480, 185),
                       (-140, 660, 175), (90, 700, 170), (280, 560, 180),
                       (330, 260, 195), (300, -60, 200), (120, -280, 210),
                       (-140, -300, 205), (-360, -260, 185)]:
        blob(draw, cx + lx, head_cy + ly, lr, int(lr * 1.25), hair)
    for i in range(6):  # curved strands catching light
        sx = cx - 330 + i * 125
        thick_line(draw, [(sx, head_cy - 230), (sx - 90, head_cy + 60),
                          (sx - 30, head_cy + 360), (sx - 95, head_cy + 600)],
                   30, hair_light)

    # --- arms raised wide, mid-splash (behind dress, over hair) ---
    shoulder_y = head_cy + 470
    # left arm up-out
    thick_line(draw, [(cx - 210, shoulder_y), (cx - 640, shoulder_y - 260),
                      (cx - 980, shoulder_y - 640)], 128, skin)
    # right arm up-out, higher
    thick_line(draw, [(cx + 210, shoulder_y), (cx + 660, shoulder_y - 330),
                      (cx + 1010, shoulder_y - 760)], 128, skin)
    # hands: open palms with finger bumps
    for hx, hy in [(cx - 1010, shoulder_y - 680), (cx + 1040, shoulder_y - 800)]:
        blob(draw, hx, hy, 105, 120, skin)
        for k in range(-2, 3):
            thick_line(draw, [(hx + k * 42, hy - 70),
                              (hx + k * 58, hy - 190)], 40, skin)

    # --- legs stepping through the shallows ---
    hip_y = head_cy + 1380
    thick_line(draw, [(cx - 170, hip_y), (cx - 330, hip_y + 520),
                      (cx - 300, hip_y + 1010)], 185, skin)
    thick_line(draw, [(cx + 190, hip_y), (cx + 430, hip_y + 470),
                      (cx + 560, hip_y + 900)], 185, skin_shadow)
    # feet
    blob(draw, cx - 270, hip_y + 1040, 130, 62, skin)
    blob(draw, cx + 600, hip_y + 930, 130, 62, skin_shadow)

    # --- sundress: fitted bodice, skirt flaring and lifted by play ---
    skirt = [
        (cx - 250, shoulder_y - 40), (cx + 250, shoulder_y - 40),
        (cx + 330, hip_y - 160), (cx + 760, hip_y + 420),
        (cx + 520, hip_y + 560), (cx + 300, hip_y + 430),
        (cx + 60, hip_y + 600), (cx - 200, hip_y + 440),
        (cx - 470, hip_y + 580), (cx - 720, hip_y + 380),
        (cx - 330, hip_y - 160),
    ]
    draw.polygon(skirt, fill=dress)
    # skirt shading + sunlit fold
    draw.polygon([(cx + 60, hip_y - 120), (cx + 330, hip_y - 160),
                  (cx + 760, hip_y + 420), (cx + 520, hip_y + 560),
                  (cx + 300, hip_y + 430)], fill=dress_dark)
    draw.polygon([(cx - 250, shoulder_y - 40), (cx - 60, shoulder_y - 40),
                  (cx - 120, hip_y + 480), (cx - 470, hip_y + 580),
                  (cx - 720, hip_y + 380), (cx - 330, hip_y - 160)],
                 fill=dress_light)
    # soft white hem band on the skirt
    draw.polygon([(cx-720,hip_y+380),(cx-470,hip_y+580),(cx-200,hip_y+440),(cx+60,hip_y+600),(cx+300,hip_y+430),(cx+520,hip_y+560),(cx+760,hip_y+420),(cx+700,hip_y+300),(cx+470,hip_y+430),(cx+270,hip_y+320),(cx+40,hip_y+470),(cx-210,hip_y+330),(cx-450,hip_y+460),(cx-650,hip_y+290)], fill=(255,244,238))
    # waist sash + neckline
    draw.rectangle([cx - 300, hip_y - 210, cx + 300, hip_y - 110],
                   fill=(255, 214, 92))
    blob(draw, cx, shoulder_y - 30, 215, 120, skin)   # neckline skin
    draw.arc([cx - 225, shoulder_y - 160, cx + 225, shoulder_y + 110],
             start=15, end=165, fill=dress_dark, width=36)
    # neck
    draw.polygon([(cx - 68, head_cy + 210), (cx + 68, head_cy + 210),
                  (cx + 88, shoulder_y + 40), (cx - 88, shoulder_y + 40)],
                 fill=skin_shadow)

    # --- head: laughing, eyes closed in joy ---
    blob(draw, cx, head_cy, head_r, int(head_r * 1.08), skin)
    # ears
    blob(draw, cx - head_r, head_cy + 40, 62, 84, skin)
    blob(draw, cx + head_r, head_cy + 40, 62, 84, skin)
    # hair cap + side sweep
    draw.pieslice([cx - head_r - 30, head_cy - int(head_r * 1.18),
                   cx + head_r + 30, head_cy + 130],
                  start=180, end=360, fill=hair)
    draw.polygon([(cx - head_r - 20, head_cy - 60), (cx - 60, head_cy - 330),
                  (cx + head_r + 10, head_cy - 190),
                  (cx + head_r - 40, head_cy - 40),
                  (cx + 60, head_cy - 190), (cx - head_r + 90, head_cy + 30)],
                 fill=hair)
    thick_line(draw, [(cx - 280, head_cy - 250), (cx + 40, head_cy - 350),
                      (cx + 300, head_cy - 230)], 40, hair_light)
    # flower tucked in hair
    fx, fy = cx + 300, head_cy - 215
    for k in range(5):
        ang = math.radians(k * 72 - 90)
        blob(draw, fx + int(78 * math.cos(ang)), fy + int(78 * math.sin(ang)),
             62, 62, (255, 255, 255))
    blob(draw, fx, fy, 48, 48, (255, 196, 64))

    # closed happy eyes (upward arcs), brows, nose
    for ex in (cx - 135, cx + 135):
        draw.arc([ex - 78, head_cy - 30, ex + 78, head_cy + 95],
                 start=200, end=340, fill=(60, 34, 24), width=34)
        draw.arc([ex - 84, head_cy - 150, ex + 84, head_cy - 30],
                 start=205, end=335, fill=hair, width=30)
    thick_line(draw, [(cx + 8, head_cy + 60), (cx - 22, head_cy + 140),
                      (cx + 26, head_cy + 152)], 26, skin_shadow)
    # big open laughing mouth with teeth + tongue
    draw.pieslice([cx - 112, head_cy + 105, cx + 112, head_cy + 300],
                  start=0, end=180, fill=(146, 44, 52))
    draw.chord([cx - 112, head_cy + 105, cx + 112, head_cy + 300],
               start=0, end=180, fill=(146, 44, 52))
    draw.chord([cx - 100, head_cy + 118, cx + 100, head_cy + 230],
               start=0, end=180, fill=(255, 255, 255))
    blob(draw, cx, head_cy + 248, 68, 38, (244, 114, 128))
    draw.arc([cx - 112, head_cy + 105, cx + 112, head_cy + 300],
             start=0, end=180, fill=(120, 40, 40), width=20)
    # rosy cheeks + freckles
    for chx in (cx - 215, cx + 215):
        blob(draw, chx, head_cy + 150, 82, 52, (250, 150, 130))
    for _ in range(7):
        blob(draw, cx + rng.randint(-190, 190), head_cy + rng.randint(95, 165),
             9, 9, (196, 120, 80))

    return {
        "left_hand": (cx - 1010, shoulder_y - 680),
        "right_hand": (cx + 1040, shoulder_y - 800),
        "left_foot": (cx - 300, hip_y + 1010),
        "right_foot": (cx + 560, hip_y + 900),
    }


def build():
    rng = random.Random(20261227)
    img = Image.new("RGB", (W, H), (140, 220, 245))
    d = ImageDraw.Draw(img, "RGBA")

    # sky: warm morning gradient
    vgrad(d, 0, 1750, (86, 186, 240), (196, 240, 250))
    # sun with glow, top right
    for r, col in [(760, (255, 244, 190, 70)), (560, (255, 240, 170, 110)),
                   (400, (255, 236, 150, 160))]:
        blob(d, 3350, 620, r, r, col)
    blob(d, 3350, 620, 300, 300, (255, 224, 110))
    blob(d, 3350, 620, 255, 255, (255, 238, 160))
    cloud(d, 760, 520, 4)
    cloud(d, 2050, 330, 3)
    cloud(d, 3560, 1250, 3)
    # distant headland + sailboat
    d.polygon([(0, 1750), (0, 1420), (520, 1330), (980, 1500), (1180, 1750)],
              fill=(96, 168, 150))
    d.polygon([(3120, 1680), (3120, 1330), (3360, 1680)], fill=(255, 255, 255))
    d.polygon([(3090, 1680), (3090, 1420), (2900, 1680)], fill=(255, 214, 92))
    d.polygon([(2860, 1680), (3400, 1680), (3320, 1760), (2930, 1760)],
              fill=(196, 84, 72))

    # sea: layered turquoise bands with foam crests
    vgrad(d, 1720, 3300, (46, 196, 214), (24, 158, 196))
    wave_band(d, 2050, 46, 620, 0.6, (64, 210, 224), 3300)
    foam_scallops(d, 2050, 46, 620, 0.6, 66)
    wave_band(d, 2480, 56, 540, 2.4, (88, 222, 230), 3300)
    foam_scallops(d, 2480, 56, 540, 2.4, 78)
    # sun glitter path on water
    for _ in range(130):
        x = rng.randint(2650, 3950)
        y = rng.randint(1800, 3150)
        ln = rng.randint(50, 170)
        d.line([(x - ln // 2, y), (x + ln // 2, y)],
               fill=(255, 246, 190), width=rng.randint(10, 20))
    for _ in range(70):
        sparkle(d, rng.randint(80, W - 80), rng.randint(1820, 3200),
                rng.randint(22, 46), (230, 252, 255))

    # wet sand foreground with foam edge
    wave_band(d, 3260, 60, 700, 1.2, (250, 226, 168), H)
    foam_scallops(d, 3260, 60, 700, 1.2, 92)
    vgrad(d, 3560, H, (252, 232, 182), (244, 206, 140))
    # shallow water sheet over sand around her feet
    blob(d, W // 2, 3520, 1750, 330, (120, 226, 236, 150))
    foam_scallops(d, 3380, 44, 560, 4.0, 64)
    # shells + starfish accents
    for sx, sy in [(520, 3820), (3560, 3900), (820, 3980)]:
        blob(d, sx, sy, 74, 52, (255, 196, 178))
        for k in range(-2, 3):
            d.line([(sx, sy + 40), (sx + k * 30, sy - 42)],
                   fill=(226, 140, 120), width=12)
    star_cx, star_cy = 3300, 3720
    star = []
    for k in range(10):
        ang = math.radians(-90 + k * 36)
        r = 130 if k % 2 == 0 else 56
        star.append((star_cx + int(r * math.cos(ang)),
                     star_cy + int(r * math.sin(ang))))
    d.polygon(star, fill=(255, 150, 84))
    blob(d, star_cx, star_cy, 30, 30, (255, 196, 120))

    # the woman, centre stage
    anchors = draw_woman(d, rng)

    # splashes: crowns at feet, arcs + droplets from both hands
    splash_crown(d, anchors["left_foot"][0], anchors["left_foot"][1] + 30, 430)
    splash_crown(d, anchors["right_foot"][0], anchors["right_foot"][1] + 30, 380)
    for key in ("left_hand", "right_hand"):
        hx, hy = anchors[key]
        droplets(d, rng, hx, hy - 320, 420, 300, 26, 44)
    droplets(d, rng, W // 2, 3300, 950, 420, 40, 40)
    for _ in range(16):
        sparkle(d, rng.randint(300, W - 300), rng.randint(700, 3200),
                rng.randint(30, 58))

    # warm vignette glow
    glow = Image.new("L", (W // 4, H // 4), 0)
    gd = ImageDraw.Draw(glow)
    gd.ellipse([-W // 16, -H // 10, W // 4 + W // 16, H // 4 + H // 12],
               fill=255)
    glow = glow.filter(ImageFilter.GaussianBlur(90)).resize((W, H))
    warm = Image.new("RGB", (W, H), (255, 236, 200))
    img = Image.composite(img, Image.blend(img, warm, 0.35),
                          glow.point(lambda v: 255 - v // 3))

    return img.resize((1024, 1024), Image.LANCZOS)


def main():
    out = os.environ.get("ENTRY_OUT", "/output/entry.png")
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    build().save(out, "PNG", optimize=True)


if __name__ == "__main__":
    main()
