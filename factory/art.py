"""Storybook scene painter. Everything is drawn at 2560x1440 from a 1600x900 virtual canvas."""
import math, random
from PIL import Image, ImageDraw, ImageFilter

VW, VH = 1600, 900
S = 1.6  # virtual -> pixel
W, H = int(VW * S), int(VH * S)


def px(v):
    return v * S


SKIES = {
    "day":   [(135, 206, 250), (214, 240, 255)],
    "dusk":  [(255, 154, 118), (255, 214, 150)],
    "night": [(18, 24, 64), (66, 62, 130)],
    "dawn":  [(255, 196, 170), (255, 236, 200)],
    "rainy": [(140, 152, 170), (196, 206, 218)],
}
HILLS = {
    "day":   [(138, 200, 120), (104, 176, 100), (78, 150, 84)],
    "dusk":  [(150, 150, 110), (116, 128, 96), (84, 104, 84)],
    "night": [(40, 78, 96), (32, 62, 84), (26, 48, 72)],
    "dawn":  [(176, 210, 140), (140, 190, 120), (104, 164, 100)],
    "rainy": [(112, 160, 122), (92, 142, 108), (74, 124, 96)],
}
FUR = {
    "bunny": (245, 238, 232), "bear": (176, 120, 78), "owl": (166, 132, 98),
    "fox": (236, 126, 52), "mouse": (190, 190, 200), "turtle": (110, 180, 110),
    "hedgehog": (160, 116, 82), "frog": (116, 196, 92), "duck": (252, 250, 238), "cat": (160, 164, 178),
}


def shade(c, f):
    return tuple(max(0, min(255, int(v * f))) for v in c[:3])


class Scene:
    def __init__(self, sky="day", seed=1):
        self.sky = sky
        self.autumn = False
        self.rnd = random.Random(seed)
        self.img = Image.new("RGBA", (W, H))
        self.d = ImageDraw.Draw(self.img)
        top, bot = SKIES[sky]
        grad = Image.new("RGB", (1, H))
        for y in range(H):
            t = y / H
            grad.putpixel((0, y), tuple(int(top[i] + (bot[i] - top[i]) * t) for i in range(3)))
        self.img.paste(grad.resize((W, H)), (0, 0))
        self.d = ImageDraw.Draw(self.img)

    # ---- primitives (virtual coords) ----
    def ell(self, cx, cy, rx, ry, fill, outline=None, width=0):
        self.d.ellipse([px(cx - rx), px(cy - ry), px(cx + rx), px(cy + ry)], fill=fill,
                       outline=outline, width=int(px(width)) if width else 0)

    def rect(self, x0, y0, x1, y1, fill, r=0):
        if r:
            self.d.rounded_rectangle([px(x0), px(y0), px(x1), px(y1)], radius=px(r), fill=fill)
        else:
            self.d.rectangle([px(x0), px(y0), px(x1), px(y1)], fill=fill)

    def poly(self, pts, fill):
        self.d.polygon([(px(x), px(y)) for x, y in pts], fill=fill)

    def arc(self, cx, cy, rx, ry, a0, a1, fill, width):
        self.d.arc([px(cx - rx), px(cy - ry), px(cx + rx), px(cy + ry)], a0, a1, fill=fill, width=max(1, int(px(width))))

    def glow(self, cx, cy, r, color, strength=160):
        layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ld = ImageDraw.Draw(layer)
        ld.ellipse([px(cx - r), px(cy - r), px(cx + r), px(cy + r)], fill=color + (strength,))
        layer = layer.filter(ImageFilter.GaussianBlur(px(r * 0.55)))
        self.img.alpha_composite(layer)
        self.d = ImageDraw.Draw(self.img)

    # ---- sky things ----
    def stars(self, n=70):
        for _ in range(n):
            x, y = self.rnd.uniform(0, VW), self.rnd.uniform(0, 430)
            r = self.rnd.choice([2, 2, 3, 4])
            self.ell(x, y, r, r, (255, 250, 220))
        for _ in range(7):
            x, y = self.rnd.uniform(60, VW - 60), self.rnd.uniform(30, 330)
            self.sparkle(x, y, self.rnd.uniform(11, 20))

    def sparkle(self, x, y, r):
        pts = []
        for i in range(8):
            a = math.pi / 4 * i
            rr = r if i % 2 == 0 else r * 0.28
            pts.append((x + math.cos(a) * rr, y + math.sin(a) * rr))
        self.poly(pts, (255, 248, 200))

    def moon(self, x=1230, y=170, r=78):
        self.glow(x, y, r * 2.1, (255, 244, 190), 120)
        self.ell(x, y, r, r, (255, 247, 214))
        self.ell(x - r * 0.35, y - r * 0.2, r * 0.18, r * 0.18, (240, 228, 190))
        self.ell(x + r * 0.3, y + r * 0.3, r * 0.22, r * 0.22, (240, 228, 190))

    def sun(self, x=1250, y=170, r=82):
        self.glow(x, y, r * 2.2, (255, 244, 190), 80)
        self.ell(x, y, r, r, (255, 226, 110))

    def cloud(self, x, y, s=1.0, tint=(255, 255, 255)):
        for dx, dy, r in [(-60, 10, 42), (-15, -14, 54), (40, -4, 48), (85, 12, 36), (10, 16, 46)]:
            self.ell(x + dx * s, y + dy * s, r * s, r * s * 0.9, tint)

    # ---- landscape ----
    def hills(self, horizon=520):
        cols = HILLS[self.sky]
        for i, col in enumerate(cols):
            base = horizon + i * 70
            amp = 60 - i * 12
            ph = self.rnd.uniform(0, 6)
            pts = [(0, VH)]
            for x in range(0, VW + 40, 40):
                pts.append((x, base + math.sin(x / (230 + 60 * i) + ph) * amp))
            pts.append((VW, VH))
            self.poly(pts, col)
        # foreground meadow
        self.rect(0, 770, VW, VH, shade(cols[2], 0.92))

    def tree(self, x, y, s=1.0, kind="round"):
        night = self.sky == "night"
        trunk = (112, 80, 56) if not night else (66, 52, 54)
        leaf = (86, 168, 90) if not night else (36, 92, 84)
        if self.autumn:
            leaf = (222, 126, 52) if not night else (120, 70, 50)
        leaf2 = shade(leaf, 1.14)
        if kind == "pine":
            self.rect(x - 14 * s, y - 70 * s, x + 14 * s, y, trunk)
            for i, (w, hh) in enumerate([(130, 120), (105, 110), (78, 100)]):
                by = y - 60 * s - i * 70 * s
                self.poly([(x - w * s, by), (x + w * s, by), (x, by - hh * s)], shade(leaf, 0.9 + i * 0.07))
        else:
            self.rect(x - 22 * s, y - 150 * s, x + 22 * s, y, trunk, r=10 * s)
            self.ell(x, y - 230 * s, 120 * s, 105 * s, leaf)
            self.ell(x - 70 * s, y - 180 * s, 75 * s, 65 * s, leaf)
            self.ell(x + 75 * s, y - 185 * s, 78 * s, 66 * s, leaf)
            self.ell(x - 25 * s, y - 260 * s, 55 * s, 45 * s, leaf2)

    def flowers(self, n=18, y0=790, y1=880):
        pal = [(255, 120, 160), (255, 210, 90), (200, 150, 255), (255, 255, 255), (255, 150, 90)]
        if self.sky == "night":
            pal = [shade(c, 0.78) for c in pal]
        for _ in range(n):
            x, y = self.rnd.uniform(20, VW - 20), self.rnd.uniform(y0, y1)
            c = self.rnd.choice(pal)
            self.rect(x - 2, y, x + 2, y + 30, (70, 140, 70))
            for k in range(5):
                a = k * 2 * math.pi / 5
                self.ell(x + math.cos(a) * 10, y + math.sin(a) * 10, 8, 8, c)
            self.ell(x, y, 6, 6, (255, 220, 100))

    def mushrooms(self, x, y, s=1.0):
        for dx, sc in [(-40, 0.8), (0, 1.1), (45, 0.7)]:
            cx = x + dx * s
            self.rect(cx - 9 * sc * s, y - 34 * sc * s, cx + 9 * sc * s, y, (250, 240, 220), r=6)
            self.ell(cx, y - 38 * sc * s, 34 * sc * s, 24 * sc * s, (226, 76, 76))
            for ox in (-14, 6, 18):
                self.ell(cx + ox * sc * s, y - 42 * sc * s, 5 * sc * s, 5 * sc * s, (255, 245, 235))

    def pond(self, x=420, y=815, rx=250, ry=46):
        night = self.sky == "night"
        base = (92, 160, 210) if not night else (34, 70, 130)
        self.ell(x, y, rx + 12, ry + 8, shade(base, 0.8))
        self.ell(x, y, rx, ry, base)
        self.ell(x - rx * 0.35, y - 6, rx * 0.25, ry * 0.2, shade(base, 1.25))
        if night:
            self.ell(x + rx * 0.4, y - 4, 20, 8, (255, 246, 200))
        for dx in (-rx * 0.55, rx * 0.5):  # lily pads
            self.ell(x + dx, y + 8, 28, 10, (92, 170, 96))

    def house(self, x=1180, y=800, s=1.0):
        night = self.sky == "night"
        wall = (246, 224, 188) if not night else (150, 130, 130)
        roof = (200, 84, 72) if not night else (118, 56, 66)
        self.rect(x - 130 * s, y - 150 * s, x + 130 * s, y, wall, r=10)
        self.poly([(x - 160 * s, y - 140 * s), (x + 160 * s, y - 140 * s), (x, y - 270 * s)], roof)
        self.rect(x + 70 * s, y - 330 * s, x + 105 * s, y - 210 * s, (160, 110, 90))
        self.rect(x - 28 * s, y - 100 * s, x + 28 * s, y, (140, 92, 62), r=8)
        self.ell(x + 14 * s, y - 50 * s, 4 * s, 4 * s, (255, 220, 120))
        for wx in (-85, 85):
            if night:
                self.glow(x + wx * s, y - 95 * s, 70 * s, (255, 214, 110), 150)
            self.rect(x + (wx - 26) * s, y - 125 * s, x + (wx + 26) * s, y - 70 * s,
                      (255, 224, 140) if night else (190, 225, 245), r=6)
            self.rect(x + (wx - 2) * s, y - 125 * s, x + (wx + 2) * s, y - 70 * s, (120, 80, 60))

    def fence(self, x0=0, x1=1600, y=800):
        for x in range(int(x0), int(x1), 70):
            self.rect(x, y - 70, x + 30, y, (236, 220, 196), r=8)
        self.rect(x0, y - 52, x1, y - 38, (226, 208, 182))
        self.rect(x0, y - 24, x1, y - 10, (226, 208, 182))

    def path(self):
        self.poly([(560, 900), (1040, 900), (900, 770), (700, 770)], (226, 202, 156))

    def fireflies(self, n=16):
        for _ in range(n):
            x, y = self.rnd.uniform(40, VW - 40), self.rnd.uniform(380, 760)
            self.glow(x, y, 26, (255, 245, 150), 190)
            self.ell(x, y, 4, 4, (255, 255, 210))

    def rainbow(self, x=800, y=620, r=520):
        cols = [(255, 99, 99), (255, 170, 80), (255, 232, 100), (110, 205, 120), (100, 170, 245), (160, 120, 230)]
        for i, c in enumerate(cols):
            rr = r - i * 24
            self.arc(x, y, rr, rr * 0.95, 180, 360, c, 26)

    def snow_hat(self):
        pass

    def rain(self, n=170):
        layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ld = ImageDraw.Draw(layer)
        for _ in range(n):
            x, y = self.rnd.uniform(0, VW), self.rnd.uniform(0, VH)
            ld.line([px(x), px(y), px(x - 10), px(y + 34)], fill=(235, 242, 255, 150), width=int(px(2.5)))
        self.img.alpha_composite(layer)
        self.d = ImageDraw.Draw(self.img)

    def puddles(self):
        for x, y, rx in [(300, 840, 120), (700, 860, 90), (1100, 835, 130), (1420, 860, 80)]:
            self.ell(x, y, rx, rx * 0.17, (150, 190, 225))
            self.ell(x - rx * 0.3, y - 2, rx * 0.35, rx * 0.05, (215, 235, 250))

    def sea(self):
        top, bot = (96, 170, 220), (52, 124, 190)
        if self.sky == "night":
            top, bot = (30, 60, 120), (20, 40, 90)
        for i in range(10):
            t = i / 9
            col = tuple(int(top[k] + (bot[k] - top[k]) * t) for k in range(3))
            self.rect(0, 470 + i * 26, VW, 470 + (i + 1) * 26, col)
        for _ in range(26):
            x, y = self.rnd.uniform(0, VW), self.rnd.uniform(500, 700)
            self.arc(x, y, 34, 10, 200, 340, (235, 248, 255), 3)
        pts = [(0, VH)]
        for x in range(0, VW + 40, 40):
            pts.append((x, 735 + math.sin(x / 190.0) * 18))
        pts.append((VW, VH))
        self.poly(pts, (246, 226, 170) if self.sky != "night" else (150, 140, 120))
        self.rect(0, 800, VW, VH, (238, 214, 156) if self.sky != "night" else (140, 130, 112))

    def acorns(self, n=14):
        for _ in range(n):
            x, y = self.rnd.uniform(60, VW - 60), self.rnd.uniform(800, 880)
            self.ell(x, y + 6, 11, 14, (176, 120, 70))
            self.ell(x, y - 6, 13, 9, (110, 76, 50))
            self.rect(x - 1.5, y - 18, x + 1.5, y - 10, (90, 64, 44))

    def pebbles(self):
        """smooth stones with painted dots, in the foreground"""
        pal = [(255, 208, 72), (92, 168, 236), (244, 118, 150), (132, 204, 118), (180, 140, 232)]
        spots = [(180, 866), (330, 846), (520, 872), (690, 852), (800, 880), (915, 858), (1090, 874), (1270, 848), (1420, 868)]
        for i, (x, y) in enumerate(spots):
            c = pal[i % len(pal)]
            if self.sky == "night":
                c = shade(c, 0.75)
            self.ell(x, y + 5, 36, 20, (60, 96, 66))
            self.ell(x, y, 34, 21, c)
            self.ell(x - 12, y - 8, 9, 5, shade(c, 1.35))
            for dx, dy in [(-8, 5), (6, -2), (16, 7)]:
                self.ell(x + dx, y + dy, 4.5, 4.5, (255, 255, 255))

    def leaves(self, n=28):
        cols = [(222, 126, 52), (236, 170, 60), (190, 84, 48)]
        for _ in range(n):
            x, y = self.rnd.uniform(0, VW), self.rnd.uniform(420, 880)
            self.ell(x, y, 9, 5, self.rnd.choice(cols))

    # ---- characters ----
    def face(self, cx, cy, s, mood="happy", eye_dx=34, eye_r=16, nose=(60, 40, 40)):
        for sx in (-1, 1):
            ex = cx + sx * eye_dx * s
            if mood == "sleepy":
                self.arc(ex, cy, eye_r * s, eye_r * 0.8 * s, 20, 160, (50, 40, 50), 4 * s)
            else:
                rr = eye_r * (1.2 if mood == "surprised" else 1.0)
                self.ell(ex, cy, rr * s, rr * s, (40, 34, 46))
                self.ell(ex + 5 * s, cy - 6 * s, rr * 0.38 * s, rr * 0.38 * s, (255, 255, 255))
        self.ell(cx - (eye_dx + 26) * s, cy + 26 * s, 15 * s, 10 * s, (255, 160, 170))
        self.ell(cx + (eye_dx + 26) * s, cy + 26 * s, 15 * s, 10 * s, (255, 160, 170))
        self.ell(cx, cy + 14 * s, 9 * s, 7 * s, nose)
        if mood == "surprised":
            self.ell(cx, cy + 44 * s, 8 * s, 11 * s, (120, 50, 60))
        elif mood == "sad":
            self.arc(cx, cy + 58 * s, 22 * s, 14 * s, 200, 340, (70, 40, 50), 4 * s)
        else:
            self.arc(cx, cy + 28 * s, 22 * s, 16 * s, 25, 155, (70, 40, 50), 4 * s)

    def character(self, kind, x, y, s=1.0, mood="happy"):
        """x,y = point on the ground under the character."""
        fur = FUR[kind]
        if self.sky == "night":
            fur = shade(fur, 0.88)
        belly = shade((255, 250, 240), 0.95 if self.sky != "night" else 0.82)
        layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(layer).ellipse([px(x - 95 * s), px(y - 8 * s), px(x + 95 * s), px(y + 22 * s)], fill=(0, 0, 0, 70))
        layer = layer.filter(ImageFilter.GaussianBlur(px(5)))
        self.img.alpha_composite(layer)
        self.d = ImageDraw.Draw(self.img)
        getattr(self, "_" + kind)(x, y, s, fur, belly, mood)

    def _bunny(self, x, y, s, fur, belly, mood):
        pink = (255, 190, 200)
        self.ell(x - 70 * s, y - 62 * s, 34 * s, 30 * s, belly)  # tail puff
        self.ell(x, y - 95 * s, 78 * s, 88 * s, fur)  # body
        self.ell(x, y - 80 * s, 48 * s, 62 * s, belly)
        for sx in (-1, 1):
            self.ell(x + sx * 40 * s, y - 14 * s, 34 * s, 18 * s, fur)  # feet
        hy = y - 215 * s
        for sx in (-1, 1):  # ears
            self.ell(x + sx * 32 * s, hy - 92 * s, 22 * s, 84 * s, fur)
            self.ell(x + sx * 32 * s, hy - 88 * s, 11 * s, 62 * s, pink)
        self.ell(x, hy, 72 * s, 64 * s, fur)
        self.face(x, hy - 4 * s, s, mood, nose=(255, 120, 140))

    def _bear(self, x, y, s, fur, belly, mood):
        for sx in (-1, 1):
            self.ell(x + sx * 44 * s, y - 14 * s, 36 * s, 20 * s, shade(fur, 0.9))
        self.ell(x, y - 100 * s, 90 * s, 98 * s, fur)
        self.ell(x, y - 86 * s, 55 * s, 68 * s, shade(fur, 1.25))
        for sx in (-1, 1):
            self.ell(x + sx * 78 * s, y - 120 * s, 26 * s, 40 * s, shade(fur, 0.95))
        hy = y - 230 * s
        for sx in (-1, 1):
            self.ell(x + sx * 58 * s, hy - 52 * s, 28 * s, 28 * s, fur)
            self.ell(x + sx * 58 * s, hy - 50 * s, 15 * s, 15 * s, shade(fur, 1.3))
        self.ell(x, hy, 80 * s, 70 * s, fur)
        self.ell(x, hy + 24 * s, 38 * s, 28 * s, shade(fur, 1.3))
        self.face(x, hy - 6 * s, s, mood, eye_dx=36)

    def _owl(self, x, y, s, fur, belly, mood):
        self.ell(x, y - 110 * s, 92 * s, 112 * s, fur)
        self.ell(x, y - 92 * s, 60 * s, 82 * s, shade(fur, 1.25))
        for sx in (-1, 1):
            self.ell(x + sx * 84 * s, y - 108 * s, 28 * s, 70 * s, shade(fur, 0.85))
            self.ell(x + sx * 28 * s, y - 8 * s, 22 * s, 10 * s, (240, 170, 70))
        hy = y - 190 * s
        for sx in (-1, 1):
            self.poly([(x + sx * 78 * s, hy - 40 * s), (x + sx * 40 * s, hy - 86 * s), (x + sx * 30 * s, hy - 46 * s)], fur)
        for sx in (-1, 1):
            self.ell(x + sx * 36 * s, hy, 36 * s, 36 * s, (255, 248, 230))
            if mood == "sleepy":
                self.arc(x + sx * 36 * s, hy, 22 * s, 16 * s, 20, 160, (50, 40, 50), 4 * s)
            else:
                self.ell(x + sx * 36 * s, hy, 18 * s, 18 * s, (50, 40, 50))
                self.ell(x + sx * 36 * s + 5 * s, hy - 6 * s, 6 * s, 6 * s, (255, 255, 255))
        self.poly([(x - 12 * s, hy + 14 * s), (x + 12 * s, hy + 14 * s), (x, hy + 40 * s)], (244, 170, 60))

    def _fox(self, x, y, s, fur, belly, mood):
        self.ell(x + 85 * s, y - 70 * s, 70 * s, 34 * s, fur)  # tail
        self.ell(x + 135 * s, y - 62 * s, 30 * s, 24 * s, (255, 250, 240))
        self.ell(x, y - 95 * s, 78 * s, 90 * s, fur)
        self.ell(x, y - 80 * s, 46 * s, 64 * s, (255, 244, 230))
        for sx in (-1, 1):
            self.ell(x + sx * 38 * s, y - 14 * s, 32 * s, 17 * s, (90, 60, 50))
        hy = y - 215 * s
        for sx in (-1, 1):
            self.poly([(x + sx * 66 * s, hy - 18 * s), (x + sx * 52 * s, hy - 98 * s), (x + sx * 14 * s, hy - 46 * s)], fur)
            self.poly([(x + sx * 54 * s, hy - 30 * s), (x + sx * 48 * s, hy - 76 * s), (x + sx * 26 * s, hy - 46 * s)], (90, 60, 50))
        self.ell(x, hy, 76 * s, 62 * s, fur)
        self.poly([(x - 66 * s, hy + 18 * s), (x + 66 * s, hy + 18 * s), (x, hy + 62 * s)], (255, 244, 230))
        self.face(x, hy - 6 * s, s, mood, nose=(50, 40, 40))

    def _mouse(self, x, y, s, fur, belly, mood):
        pink = (255, 190, 200)
        self.arc(x - 80 * s, y - 40 * s, 70 * s, 50 * s, 90, 250, (230, 170, 180), 6 * s)  # tail
        self.ell(x, y - 80 * s, 62 * s, 76 * s, fur)
        self.ell(x, y - 66 * s, 38 * s, 52 * s, belly)
        for sx in (-1, 1):
            self.ell(x + sx * 30 * s, y - 12 * s, 26 * s, 14 * s, pink)
        hy = y - 175 * s
        for sx in (-1, 1):
            self.ell(x + sx * 58 * s, hy - 34 * s, 40 * s, 40 * s, fur)
            self.ell(x + sx * 58 * s, hy - 34 * s, 26 * s, 26 * s, pink)
        self.ell(x, hy, 62 * s, 54 * s, fur)
        self.face(x, hy - 2 * s, s * 0.9, mood, eye_dx=30, nose=(255, 130, 150))

    def _turtle(self, x, y, s, fur, belly, mood):
        shell = (96, 150, 90) if self.sky != "night" else (60, 100, 80)
        for sx in (-1, 1):
            self.ell(x + sx * 62 * s, y - 14 * s, 26 * s, 18 * s, fur)
        self.ell(x, y - 64 * s, 120 * s, 84 * s, shell)
        for dx, dy in [(0, -92), (-52, -60), (52, -60), (0, -40)]:
            self.ell(x + dx * s, y + dy * s, 26 * s, 20 * s, shade(shell, 1.18))
        self.ell(x + 124 * s, y - 84 * s, 44 * s, 38 * s, fur)
        self.ell(x + 140 * s, y - 92 * s, 7 * s, 7 * s, (40, 34, 46))
        self.arc(x + 138 * s, y - 80 * s, 14 * s, 10 * s, 25, 155, (70, 40, 50), 3 * s)

    def _hedgehog(self, x, y, s, fur, belly, mood):
        spike = shade(fur, 0.68)
        cy = y - 112 * s
        for i in range(19):  # prickles around the back
            a = math.radians(140 + i * (260 / 18))
            tip = (x + math.cos(a) * 128 * s, cy + math.sin(a) * 130 * s)
            l = (x + math.cos(a - 0.17) * 84 * s, cy + math.sin(a - 0.17) * 86 * s)
            r = (x + math.cos(a + 0.17) * 84 * s, cy + math.sin(a + 0.17) * 86 * s)
            self.poly([l, tip, r], spike)
        self.ell(x, cy, 94 * s, 100 * s, shade(fur, 0.82))
        for sx in (-1, 1):
            self.ell(x + sx * 40 * s, y - 12 * s, 28 * s, 15 * s, shade(fur, 1.15))
        face_col = shade((246, 222, 190), 1.0 if self.sky != "night" else 0.86)
        self.ell(x, y - 76 * s, 60 * s, 66 * s, face_col)  # tummy
        hy = y - 142 * s
        for sx in (-1, 1):
            self.ell(x + sx * 56 * s, hy - 42 * s, 20 * s, 20 * s, face_col)
            self.ell(x + sx * 56 * s, hy - 41 * s, 10 * s, 10 * s, (240, 170, 160))
        self.ell(x, hy, 70 * s, 62 * s, face_col)
        self.face(x, hy - 6 * s, s * 0.92, mood, eye_dx=30, nose=(60, 40, 40))
        for sx in (-1, 1):
            self.ell(x + sx * 50 * s, y - 84 * s, 17 * s, 24 * s, shade(face_col, 0.93))

    def _frog(self, x, y, s, fur, belly, mood):
        dark = shade(fur, 0.82)
        for sx in (-1, 1):
            self.ell(x + sx * 70 * s, y - 48 * s, 40 * s, 46 * s, dark)  # folded legs
            for k in (-22, 0, 22):
                self.ell(x + sx * (70 * s) + k * s, y - 6 * s, 13 * s, 10 * s, dark)
        self.ell(x, y - 80 * s, 76 * s, 78 * s, fur)
        self.ell(x, y - 66 * s, 48 * s, 54 * s, shade((226, 244, 178), 1.0 if self.sky != "night" else 0.85))
        hy = y - 165 * s
        self.ell(x, hy, 88 * s, 58 * s, fur)
        for sx in (-1, 1):
            ex = x + sx * 46 * s
            self.ell(ex, hy - 50 * s, 34 * s, 34 * s, fur)
            self.ell(ex, hy - 52 * s, 25 * s, 25 * s, (255, 255, 250))
            if mood == "sleepy":
                self.arc(ex, hy - 54 * s, 18 * s, 14 * s, 20, 160, (50, 40, 50), 4 * s)
            else:
                rr = 15 if mood == "surprised" else 12
                self.ell(ex, hy - 50 * s, rr * s, rr * s, (40, 34, 46))
                self.ell(ex + 4 * s, hy - 55 * s, 4.5 * s, 4.5 * s, (255, 255, 255))
        for sx in (-1, 1):
            self.ell(x + sx * 62 * s, hy + 8 * s, 13 * s, 9 * s, (255, 160, 170))
            self.ell(x + sx * 9 * s, hy - 8 * s, 3.5 * s, 3.5 * s, shade(fur, 0.55))
        if mood == "surprised":
            self.ell(x, hy + 22 * s, 12 * s, 15 * s, (120, 50, 60))
        elif mood == "sad":
            self.arc(x, hy + 34 * s, 34 * s, 18 * s, 200, 340, (46, 80, 40), 5 * s)
        else:
            self.arc(x, hy - 2 * s, 46 * s, 30 * s, 25, 155, (46, 80, 40), 5 * s)

    def _duck(self, x, y, s, fur, belly, mood):
        orange = (244, 158, 52) if self.sky != "night" else (200, 130, 60)
        for sx in (-1, 1):
            self.rect(x + (sx * 30 - 6) * s, y - 38 * s, x + (sx * 30 + 6) * s, y - 8 * s, orange)
            self.ell(x + sx * 34 * s, y - 8 * s, 28 * s, 11 * s, orange)
        self.poly([(x - 70 * s, y - 118 * s), (x - 118 * s, y - 138 * s), (x - 76 * s, y - 70 * s)], shade(fur, 0.93))
        self.ell(x, y - 92 * s, 86 * s, 70 * s, fur)
        for sx in (-1, 1):
            self.ell(x + sx * 62 * s, y - 94 * s, 28 * s, 46 * s, shade(fur, 0.9))
        hy = y - 196 * s
        self.ell(x, hy, 62 * s, 60 * s, fur)
        for k in (-14, 4):
            self.ell(x + k * s, hy - 62 * s, 7 * s, 15 * s, fur)  # tuft
        for sx in (-1, 1):
            ex = x + sx * 26 * s
            if mood == "sleepy":
                self.arc(ex, hy - 14 * s, 13 * s, 11 * s, 20, 160, (50, 40, 50), 4 * s)
            else:
                rr = 13 if mood == "surprised" else 11
                self.ell(ex, hy - 12 * s, rr * s, rr * s, (40, 34, 46))
                self.ell(ex + 3 * s, hy - 16 * s, 4 * s, 4 * s, (255, 255, 255))
            self.ell(x + sx * 44 * s, hy + 10 * s, 11 * s, 8 * s, (255, 170, 175))
        if mood in ("surprised", "happy"):
            self.ell(x, hy + 30 * s, 20 * s, 12 * s, shade(orange, 0.8))
        self.ell(x, hy + 17 * s, 31 * s, 14 * s, orange)

    def _cat(self, x, y, s, fur, belly, mood):
        pink = (255, 180, 192)
        self.arc(x + 70 * s, y - 62 * s, 54 * s, 56 * s, 300, 120, fur, 24 * s)  # curled tail
        self.ell(x, y - 88 * s, 70 * s, 84 * s, fur)
        self.ell(x, y - 74 * s, 40 * s, 56 * s, belly)
        for sx in (-1, 1):
            self.ell(x + sx * 32 * s, y - 12 * s, 26 * s, 15 * s, belly)
        hy = y - 200 * s
        for sx in (-1, 1):
            self.poly([(x + sx * 70 * s, hy - 14 * s), (x + sx * 58 * s, hy - 88 * s), (x + sx * 16 * s, hy - 52 * s)], fur)
            self.poly([(x + sx * 58 * s, hy - 30 * s), (x + sx * 53 * s, hy - 68 * s), (x + sx * 30 * s, hy - 48 * s)], pink)
        self.ell(x, hy, 74 * s, 62 * s, fur)
        self.face(x, hy - 6 * s, s * 0.95, mood, eye_dx=32, nose=(240, 120, 140))
        for sx in (-1, 1):
            for dy, tilt in ((14, -10), (28, 6)):
                self.d.line([px(x + sx * 34 * s), px(hy + dy * s), px(x + sx * 100 * s), px(hy + (dy + tilt) * s)],
                            fill=(250, 250, 250), width=max(1, int(px(2.5 * s))))

    # ---- output ----
    def save(self, path):
        self.img.convert("RGB").save(path, quality=95)


def build(spec, seed=1):
    """spec: {sky, set:[...], chars:[[kind, x_frac, mood, scale], ...]}"""
    sc = Scene(spec.get("sky", "day"), seed)
    sky = spec.get("sky", "day")
    things = spec.get("set", [])
    if sky == "night":
        if spec.get("stars", True):
            sc.stars()
            sc.moon(*spec.get("moon", (1230, 170)))
    elif sky in ("day", "dawn"):
        sc.sun(*spec.get("sun", (1250, 170)))
    elif sky == "rainy":
        for cx, cy, cs in [(200, 140, 1.5), (620, 90, 1.7), (1020, 150, 1.5), (1400, 100, 1.6)]:
            sc.cloud(cx, cy, cs, (120, 128, 146))
    elif sky == "dusk":
        sc.sun(1250, 400, 90)
    if "clouds" in things:
        for cx, cy, cs in [(260, 150, 1.0), (700, 250, 0.8), (1050, 120, 0.9)]:
            sc.cloud(cx, cy, cs, (255, 255, 255) if sky != "night" else (90, 92, 150))
    if "autumn" in things:
        sc.autumn = True
    if "sea" in things:
        sc.sea()
    else:
        sc.hills()
    if "rainbow" in things:
        sc.rainbow()
    if "pines" in things:
        for tx, ty, ts in [(90, 720, 1.2), (230, 740, 0.9), (1480, 720, 1.2), (1360, 745, 0.9)]:
            sc.tree(tx, ty, ts, "pine")
    if "trees" in things:
        for tx, ty, ts in [(130, 740, 1.0), (1450, 745, 1.1)]:
            sc.tree(tx, ty, ts)
    if "house" in things:
        sc.house(1150, 790, 1.0)
    if "fence" in things:
        sc.fence(0, 1600, 800)
    if "pond" in things:
        sc.pond()
    if "path" in things:
        sc.path()
    if "mushrooms" in things:
        sc.mushrooms(1300, 840, 1.0)
    if "flowers" in things:
        sc.flowers()
    if "puddles" in things:
        sc.puddles()
    if "acorns" in things:
        sc.acorns()
    if "leaves" in things:
        sc.leaves()
    if "pebbles" in things:
        sc.pebbles()
    for kind, xf, mood, scale in spec.get("chars", []):
        sc.character(kind, xf * VW, 812, scale, mood)
    if "fireflies" in things:
        sc.fireflies()
    if "rain" in things:
        sc.rain()
    return sc
