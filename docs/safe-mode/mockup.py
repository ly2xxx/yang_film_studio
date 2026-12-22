"""The drawing behind stage.jpg and faces.jpg, the approved look of Safe Mode.

    python docs/safe-mode/mockup.py OUT_DIR   # OUT_DIR/stage.png and faces.png

Not part of the show: look.py and stage.py start from its shapes, colours and positions.
"""

import math
import random
import sys

from PIL import Image, ImageDraw, ImageFont

W, H = 1280, 720
INK = (33, 26, 38)
CREAM = (250, 244, 228)
WALL = (126, 150, 140)
RACK = (214, 201, 172)
RACKD = (150, 138, 112)
VEST = (122, 46, 77)
SHIRT = (190, 212, 232)
SKIN = (246, 208, 178)
HAIR = (178, 84, 42)
LAN = (240, 127, 46)
BLUE = (47, 93, 168)
AMBER = (246, 186, 56)
TROU = (92, 74, 58)
D = "/usr/share/fonts/truetype/dejavu/DejaVuSans"
f = lambda s, b=True, c=False: ImageFont.truetype(D + "" + ("-Bold" if b else "") + ".ttf", s)


def stage():
    r = random.Random(4)
    im = Image.new("RGB", (W, H), WALL)
    d = ImageDraw.Draw(im)
    for n, y in enumerate(range(40, 600, 56)):
        for x in range(-70 if n % 2 else 0, W, 140):
            c = r.randint(-5, 5)
            d.rectangle([x + 2, y + 2, x + 138, y + 54], fill=tuple(v + c for v in WALL), outline=(112, 135, 126))
    d.rectangle([0, 0, W, 40], fill=(206, 206, 194))
    for x in range(0, W, 128):
        d.line([(x, 0), (x, 40)], fill=(170, 170, 160), width=2)
    d.rectangle([300, 10, 540, 30], fill=(255, 255, 240), outline=(150, 150, 140), width=2)
    d.rectangle([0, 590, W, H], fill=(96, 98, 108))
    for x in range(-600, W, 110):
        d.line([(x + 330, 590), (x, H)], fill=(80, 82, 92), width=2)
    d.rectangle([0, 586, W, 594], fill=(60, 60, 70))
    for x0 in (14, 1130):
        d.rounded_rectangle([x0, 96, x0 + 136, 592], 6, fill=RACK, outline=INK, width=4)
        for u in range(9):
            y = 112 + u * 52
            d.rectangle([x0 + 12, y, x0 + 124, y + 42], fill=(72, 70, 82), outline=INK, width=2)
            for k in range(4):
                d.line([(x0 + 58, y + 10 + k * 7), (x0 + 116, y + 10 + k * 7)], fill=(104, 102, 116), width=3)
            for k in range(3):
                d.ellipse([x0 + 20 + k * 12, y + 16, x0 + 28 + k * 12, y + 24], fill=r.choice([AMBER, AMBER, (120, 220, 150), (90, 86, 96)]))
    for c, o in ((LAN, 0), ((84, 150, 214), 16), ((222, 96, 140), 34)):  # cables, as bunting
        pts = [(150 + i * (980 / 60), 92 + o + math.sin(i / 60 * math.pi * 4) ** 2 * 34) for i in range(61)]
        d.line(pts, fill=INK, width=10, joint="curve")
        d.line(pts, fill=c, width=6, joint="curve")
    d.polygon([(180, 176), (334, 168), (337, 262), (183, 268)], fill=CREAM, outline=INK)
    d.text((196, 180), "COMEDY NIGHT", font=f(15), fill=INK)
    d.text((196, 204), "(booked as", font=f(15, False), fill=INK)
    d.text((196, 222), "maintenance", font=f(15, False), fill=INK)
    d.text((196, 240), "window)", font=f(15, False), fill=INK)
    glow = Image.new("L", (W, H), 0)
    g = ImageDraw.Draw(glow)
    for i in range(40):
        g.ellipse([420 - 420 + i * 7, 330 - 400 + i * 7, 420 + 420 - i * 7, 330 + 400 - i * 7], fill=60 + int(i * 3.6))
    im = Image.composite(im, Image.blend(im, Image.new("RGB", (W, H), (38, 40, 66)), 0.62), glow.point(lambda v: min(255, 30 + v)))
    return im


def norbert(im, cx, cy, mood="happy", talk=False, free=None):
    d = ImageDraw.Draw(im)
    w = 4
    for s in (-1, 1):
        x = cx + s * 24
        d.rounded_rectangle([x - 16, cy + 180, x + 16, cy + 334], 6, fill=TROU, outline=INK, width=3)
        d.ellipse([x - 22 + s * 6, cy + 322, x + 24 + s * 6, cy + 346], fill=INK)
    d.rounded_rectangle([cx - 86, cy + 70, cx + 86, cy + 212], 38, fill=SHIRT, outline=INK, width=w)
    d.rounded_rectangle([cx - 64, cy + 74, cx + 64, cy + 212], 20, fill=VEST, outline=INK, width=w)
    for r in range(3):
        pts = [(cx - 60 + i * 12, cy + 124 + r * 24 + (8 if i % 2 else 0)) for i in range(11)]
        d.line(pts, fill=AMBER if r == 1 else (170, 92, 122), width=5, joint="curve")
    d.polygon([(cx - 30, cy + 70), (cx + 30, cy + 70), (cx, cy + 108)], fill=SHIRT, outline=INK)
    d.ellipse([cx - 4, cy + 78, cx + 4, cy + 86], fill=INK)
    d.line([(cx - 26, cy + 76), (cx + 2, cy + 150), (cx + 26, cy + 76)], fill=LAN, width=6)
    d.rounded_rectangle([cx - 20, cy + 146, cx + 22, cy + 186], 4, fill=CREAM, outline=INK, width=3)
    d.ellipse([cx - 13, cy + 152, cx + 1, cy + 166], fill=SKIN, outline=INK)
    d.line([(cx + 5, cy + 157), (cx + 16, cy + 157)], fill=INK, width=2)
    d.line([(cx - 12, cy + 175), (cx + 14, cy + 175)], fill=INK, width=2)
    d.rectangle([cx - 18, cy + 52, cx + 18, cy + 78], fill=SKIN, outline=INK, width=w)
    for s in (-1, 1):
        d.ellipse([cx + s * 62 - 14, cy - 10, cx + s * 62 + 14, cy + 20], fill=SKIN, outline=INK, width=w)
    d.rounded_rectangle([cx - 62, cy - 84, cx + 62, cy + 66], 52, fill=SKIN, outline=INK, width=w)
    d.polygon(
        [
            (cx - 66, cy - 28),
            (cx - 68, cy - 70),
            (cx - 44, cy - 102),
            (cx + 30, cy - 106),
            (cx + 62, cy - 82),
            (cx + 66, cy - 28),
            (cx + 54, cy - 52),
            (cx + 6, cy - 62),
            (cx - 34, cy - 76),
            (cx - 54, cy - 52),
        ],
        fill=HAIR,
        outline=INK,
    )
    d.line([(cx - 34, cy - 76), (cx - 40, cy - 101)], fill=INK, width=3)
    d.line([(cx + 30, cy - 105), (cx + 42, cy - 122), (cx + 50, cy - 114)], fill=HAIR, width=7)
    lift = {"shock": -9, "excited": -6, "deadpan": 5}.get(mood, 0)
    for s in (-1, 1):
        d.rounded_rectangle([cx + s * 29 - 26, cy - 34, cx + s * 29 + 26, cy + 12], 8, fill=(236, 246, 250), outline=INK, width=6)
        e = 7 if mood == "shock" else 6
        d.ellipse([cx + s * 29 - e + 2, cy - 14 - e, cx + s * 29 + e + 2, cy - 14 + e], fill=INK)
        if mood == "deadpan":
            d.rectangle([cx + s * 29 - 23, cy - 31, cx + s * 29 + 23, cy - 17], fill=SKIN)
        d.line([(cx + s * 29 - 20, cy - 46 + lift - (4 * s if mood == "happy" else 0)), (cx + s * 29 + 20, cy - 46 + lift)], fill=HAIR, width=7)
    d.line([(cx - 4, cy - 14), (cx + 4, cy - 14)], fill=INK, width=6)
    d.arc([cx - 8, cy + 10, cx + 8, cy + 24], 20, 170, fill=INK, width=3)
    if mood == "shock":
        d.ellipse([cx - 12, cy + 30, cx + 12, cy + 56], fill=(90, 26, 30), outline=INK, width=3)
    elif mood == "deadpan":
        d.line([(cx - 18, cy + 42), (cx + 16, cy + 42)], fill=INK, width=5)
    elif mood == "excited" or talk:
        d.chord([cx - 24, cy + 20, cx + 24, cy + 56], 0, 180, fill=(90, 26, 30), outline=INK, width=3)
        d.rectangle([cx - 10, cy + 38, cx + 10, cy + 45], fill=CREAM)
    else:
        d.line([(cx - 20, cy + 38), (cx - 8, cy + 44), (cx + 10, cy + 44), (cx + 22, cy + 36)], fill=INK, width=4, joint="curve")
    fr = (
        free
        or {
            "happy": ((-104, 150), (-70, 196)),
            "excited": ((-126, 112), (-132, 20)),
            "shock": ((-112, 40), (-74, -40)),
            "deadpan": ((-92, 150), (-94, 222)),
        }[mood]
    )

    def arm(a, b, c):
        p = [(cx + q[0], cy + q[1]) for q in (a, b, c)]
        d.line(p, fill=INK, width=28, joint="curve")
        d.line(p, fill=SHIRT, width=20, joint="curve")
        x, y = p[2]
        d.ellipse([x - 13, y - 13, x + 13, y + 13], fill=SKIN, outline=INK, width=3)
        if a[0] < 0 and mood == "excited":
            d.line([(x, y - 8), (x, y - 32)], fill=INK, width=13)
            d.line([(x, y - 8), (x, y - 30)], fill=SKIN, width=7)

    arm((-74, 88), *fr)
    hx, hy = cx + 56, cy + 92
    d.line([(hx, hy), (hx - 14, hy - 24)], fill=INK, width=10)
    d.ellipse([hx - 28, hy - 40, hx - 2, hy - 14], fill=(84, 84, 96), outline=INK, width=3)
    arm((74, 88), (108, 160), (56, 92))


def monitor(im, title, big, label):
    d = ImageDraw.Draw(im)
    d.rectangle([880, 500, 1000, 566], fill=RACKD, outline=INK, width=4)
    d.rectangle([760, 562, 1100, 582], fill=(84, 84, 96), outline=INK, width=4)
    for x in (790, 1070):
        d.ellipse([x - 14, 578, x + 14, 606], fill=INK)
    d.rounded_rectangle([690, 140, 1112, 506], 22, fill=RACK, outline=INK, width=5)
    d.rounded_rectangle([714, 162, 1088, 470], 12, fill=(58, 110, 150), outline=INK, width=4)
    d.ellipse([1060, 480, 1072, 492], fill=AMBER, outline=INK)
    d.rectangle([734, 186, 1068, 446], fill=(236, 233, 224), outline=INK, width=3)
    d.rectangle([734, 186, 1068, 220], fill=BLUE, outline=INK, width=3)
    d.text((746, 193), title, font=f(17, c=True), fill=CREAM)
    d.rectangle([1040, 192, 1062, 214], fill=RACK, outline=INK, width=2)
    d.line([(1045, 197), (1057, 209)], fill=INK, width=3)
    d.line([(1057, 197), (1045, 209)], fill=INK, width=3)
    d.text((756, 238), big, font=f(66), fill=INK)
    for i, line in enumerate(label):
        d.text((758, 334 + i * 27), line, font=f(18, False), fill=INK)
    d.rectangle([946, 402, 1054, 434], fill=RACK, outline=INK, width=2)
    d.text((970, 407), "Oh no", font=f(17, c=True), fill=INK)


im = stage()
monitor(im, "Strava: Year in Sport", "$80", ("a year for a summary of", "your own exercise"))
norbert(im, 430, 262, "excited", True)
d = ImageDraw.Draw(im)
r = random.Random(3)
for y, s, st in ((648, 19, 66), (684, 24, 82), (728, 31, 104)):
    for x in range(r.randint(-20, 20), W + 40, st):
        x += r.randint(-8, 8)
        d.ellipse([x - s * 1.9, y + s * 0.8, x + s * 1.9, y + s * 3.6], fill=(24, 22, 34))
        d.ellipse([x - s, y - s, x + s, y + s], fill=(24, 22, 34))
d.rounded_rectangle([170, 14, 1110, 82], 8, fill=AMBER, outline=INK, width=4)
d.polygon([(210, 24), (238, 72), (182, 72)], fill=CREAM, outline=INK)
d.text((205, 34), "!", font=f(30), fill=INK)
d.text((262, 28), "Pay eighty dollars. See your own legs.", font=f(29), fill=INK)
d.rectangle([130, 610, 1150, 700], fill=(24, 22, 34))
a = "That is not a feature."
b = " That is a hostage note."
x = 640 - d.textlength(a + b, font=f(30)) / 2
d.text((x, 636), a, font=f(30), fill=AMBER)
d.text((x + d.textlength(a, font=f(30)), 636), b, font=f(30), fill=CREAM)
im.save(sys.argv[1] + "/stage.png")
s = Image.new("RGB", (1280, 520), CREAM)
dd = ImageDraw.Draw(s)
for i, m in enumerate(("happy", "excited", "shock", "deadpan")):
    norbert(s, 170 + i * 312, 140, m)
    dd.text((170 + i * 312 - dd.textlength(m, font=f(26)) / 2, 488), m, font=f(26), fill=INK)
s.save(sys.argv[1] + "/faces.png")
