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
    "winter": [(166, 178, 214), (234, 228, 244)],
}
SNOW_HILLS = {
    "night": [(140, 160, 200), (168, 188, 222), (196, 212, 238)],
    "winter": [(206, 220, 240), (226, 236, 249), (242, 246, 253)],
}
HILLS = {
    "winter": [(206, 220, 240), (226, 236, 249), (242, 246, 253)],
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
    "squirrel": (206, 116, 60), "goat": (240, 230, 208), "monkey": (146, 96, 62), "sparrow": (168, 122, 86),
}


def shade(c, f):
    return tuple(max(0, min(255, int(v * f))) for v in c[:3])


class Scene:
    def __init__(self, sky="day", seed=1):
        self.sky = sky
        self.autumn = False
        self.snow = False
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
        cols = SNOW_HILLS.get(self.sky, SNOW_HILLS["winter"]) if self.snow else HILLS[self.sky]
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
        self.rect(0, 770, VW, VH, shade(cols[2], 0.97 if self.snow else 0.92))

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
                if self.snow:
                    k = 0.42
                    self.poly([(x - w * k * s, by - hh * (1 - k) * s), (x + w * k * s, by - hh * (1 - k) * s), (x, by - hh * s)],
                              (244, 248, 255))
        else:
            self.rect(x - 22 * s, y - 150 * s, x + 22 * s, y, trunk, r=10 * s)
            self.ell(x, y - 230 * s, 120 * s, 105 * s, leaf)
            self.ell(x - 70 * s, y - 180 * s, 75 * s, 65 * s, leaf)
            self.ell(x + 75 * s, y - 185 * s, 78 * s, 66 * s, leaf)
            self.ell(x - 25 * s, y - 260 * s, 55 * s, 45 * s, leaf2)
            if self.snow:
                for dx, dy, rx, ry in [(-5, -318, 74, 22), (-72, -238, 46, 16), (74, -243, 50, 17)]:
                    self.ell(x + dx * s, y + dy * s, rx * s, ry * s, (244, 248, 255))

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

    # ---- extra props (winter, kite adventure) ----
    def snowfall(self, n=150):
        layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ld = ImageDraw.Draw(layer)
        for i in range(n):
            x, y = self.rnd.uniform(0, VW), self.rnd.uniform(0, VH)
            r = self.rnd.choice([3, 4, 4, 5, 6])
            ld.ellipse([px(x - r), px(y - r), px(x + r), px(y + r)], fill=(255, 255, 255, 225))
        for i in range(14):  # a few larger six-armed flakes
            x, y = self.rnd.uniform(60, VW - 60), self.rnd.uniform(200, 760)
            r = self.rnd.uniform(11, 17)
            for k in range(3):
                a = k * math.pi / 3
                ld.line([px(x - r * math.cos(a)), px(y - r * math.sin(a)), px(x + r * math.cos(a)), px(y + r * math.sin(a))],
                        fill=(255, 255, 255, 240), width=int(px(3)))
        self.img.alpha_composite(layer)
        self.d = ImageDraw.Draw(self.img)

    def wind(self):
        for x, y, ln in [(120, 300, 260), (520, 390, 200), (980, 250, 240), (1300, 450, 190), (330, 520, 170)]:
            pts = [(x + i * ln / 30, y + math.sin(i / 30 * math.pi * 2) * 16) for i in range(31)]
            self.d.line([(px(a), px(b)) for a, b in pts], fill=(255, 255, 255), width=int(px(5)), joint="curve")
            self.arc(x + ln, y - 18, 20, 18, 270, 90, (255, 255, 255), 5)

    def hollow(self):
        """inside of a tree hollow: wooden walls, round window onto a snowy night, leaf bed"""
        self.rect(0, 0, VW, VH, (122, 82, 54))
        for i in range(17):
            x = i * 100 + self.rnd.uniform(-20, 20)
            pts = [(x + math.sin(y / 130 + i) * 18, y) for y in range(0, 940, 40)]
            self.d.line([(px(a), px(b)) for a, b in pts], fill=(104, 68, 44), width=int(px(9)), joint="curve")
        self.ell(800, 640, 640, 560, (158, 110, 74))
        self.ell(800, 680, 540, 470, (174, 124, 84))
        # round window
        wx, wy, wr = 1120, 420, 138
        self.ell(wx, wy, wr + 24, wr + 24, (92, 58, 38))
        self.ell(wx, wy, wr, wr, (38, 48, 98))
        self.ell(wx + 48, wy - 52, 30, 30, (255, 246, 208))
        for _ in range(34):
            a, rr = self.rnd.uniform(0, 6.28), math.sqrt(self.rnd.random()) * (wr - 8)
            r = self.rnd.choice([3, 4, 5])
            self.ell(wx + math.cos(a) * rr, wy + math.sin(a) * rr, r, r, (255, 255, 255))
        self.ell(wx, wy + wr - 8, wr * 0.72, 22, (236, 242, 252))
        # little shelf with acorns
        self.rect(330, 470, 600, 492, (92, 58, 38), r=8)
        for ax in (370, 430, 490, 550):
            self.ell(ax, 452, 17, 21, (196, 138, 80))
            self.ell(ax, 434, 20, 13, (104, 72, 48))
        # floor and leaf bed
        self.rect(0, 800, VW, VH, (98, 64, 42))
        self.ell(800, 830, 520, 62, (148, 96, 52))
        cols = [(222, 140, 60), (236, 176, 72), (196, 96, 52), (172, 130, 60)]
        for _ in range(170):
            x, y = self.rnd.uniform(330, 1270), self.rnd.uniform(796, 868)
            self.ell(x, y, 24, 10, self.rnd.choice(cols))

    def stream(self):
        water = (92, 164, 214) if self.sky != "night" else (40, 76, 136)
        top = [(x, 752 + math.sin(x / 170) * 14) for x in range(0, VW + 40, 40)]
        bot = [(x, 878 + math.sin(x / 210 + 2) * 12) for x in range(VW, -40, -40)]
        self.poly(top + bot, water)
        for _ in range(34):
            x, y = self.rnd.uniform(0, VW), self.rnd.uniform(775, 865)
            self.arc(x, y, 30, 8, 200, 340, (232, 247, 255), 3)

    def stone(self, x, y=818, rx=112):
        self.ell(x, y + 12, rx, 30, (104, 108, 118))
        self.ell(x, y, rx, 28, (164, 168, 178))
        self.ell(x - rx * 0.3, y - 8, rx * 0.35, 8, (196, 200, 208))

    def bigtree(self, x=1120, branch_y=600):
        """large climbing tree with one long branch reaching left"""
        trunk, dark = (122, 86, 58), (100, 68, 46)
        leaf = (76, 150, 82)
        self.poly([(x - 75, 870), (x + 85, 870), (x + 50, 250), (x - 45, 250)], trunk)
        self.d.line([px(x + 10), px(840), px(x - 6), px(330)], fill=dark, width=int(px(10)))
        for dx, dy, rx, ry in [(0, 230, 270, 160), (-250, 300, 190, 120), (240, 300, 190, 130), (-90, 150, 190, 110),
                               (130, 150, 180, 110), (-420, 330, 120, 85)]:
            self.ell(x + dx, dy, rx, ry, leaf)
        for dx, dy, rx, ry in [(-60, 180, 110, 62), (170, 240, 100, 58), (-280, 270, 90, 50)]:
            self.ell(x + dx, dy, rx, ry, shade(leaf, 1.14))
        self.poly([(x - 30, branch_y - 6), (x - 560, branch_y + 2), (x - 560, branch_y + 26), (x - 30, branch_y + 58)], trunk)
        self.ell(x - 560, branch_y + 14, 12, 12, trunk)
        for dx in (-556, -590):
            self.ell(x + dx, branch_y - 4, 36, 18, leaf)
            self.ell(x + dx + 16, branch_y + 34, 30, 15, shade(leaf, 1.14))

    def dam(self, x, y=850, s=1.0):
        """Heap of fallen leaves, twigs and stones packed across the stream (added 2026-12-28)."""
        rnd = random.Random(11)
        cols = [(222, 126, 52), (236, 170, 60), (190, 84, 48), (160, 104, 52)]
        for dx in (-190, -95, 0, 95, 190):
            self.ell(x + dx * s, y - 12 * s, 78 * s, 34 * s, (112, 116, 128))
            self.ell(x + dx * s, y - 20 * s, 66 * s, 24 * s, (156, 160, 172))
        pts = [(x - 270 * s, y), (x - 210 * s, y - 90 * s), (x - 120 * s, y - 170 * s), (x, y - 205 * s),
               (x + 120 * s, y - 170 * s), (x + 210 * s, y - 90 * s), (x + 270 * s, y)]
        self.poly(pts, (170, 108, 54))
        for _ in range(int(170 * s) + 40):
            lx = rnd.uniform(-245, 245)
            h = max(14, 195 * (1 - (abs(lx) / 270) ** 1.7))
            ly = y - rnd.uniform(6, h)
            self.ell(x + lx * s, y - (y - ly) * s, 20 * s, 9 * s, rnd.choice(cols))
        for _ in range(16):
            bx, by = x + rnd.uniform(-230, 230) * s, y - rnd.uniform(40, 150) * s
            ang, ln = rnd.uniform(-1.3, 1.3), rnd.uniform(55, 110) * s
            ex, ey = bx + math.sin(ang) * ln, by - abs(math.cos(ang)) * ln * 0.8
            self.d.line([(px(bx), px(by)), (px(ex), px(ey))], fill=(98, 68, 42), width=max(2, int(px(5 * s))))

    def bow(self, x, y, s=1.0):
        col, dk = (255, 210, 44), (214, 160, 20)
        for sx in (-1, 1):
            self.poly([(x, y), (x + sx * 38 * s, y - 22 * s), (x + sx * 34 * s, y + 18 * s)], col)
            self.poly([(x, y), (x + sx * 8 * s, y + 6 * s), (x + sx * 24 * s, y + 42 * s), (x + sx * 10 * s, y + 40 * s)], dk)
        self.ell(x, y, 10 * s, 11 * s, dk)

    def kite(self, x, y, s=1.0, tail="bows", string=None, tilt=18):
        a = math.radians(tilt)

        def rot(dx, dy):
            return (x + (dx * math.cos(a) - dy * math.sin(a)) * s, y + (dx * math.sin(a) + dy * math.cos(a)) * s)

        top, right, bot, left, mid = rot(0, -105), rot(78, -22), rot(0, 108), rot(-78, -22), rot(0, -22)
        if string:
            sx, sy = string
            pts = []
            for i in range(31):
                t = i / 30
                pts.append((mid[0] + (sx - mid[0]) * t, mid[1] + (sy - mid[1]) * t + math.sin(t * math.pi) * 55))
            self.d.line([(px(a_), px(b_)) for a_, b_ in pts], fill=(90, 66, 60), width=int(px(3)), joint="curve")
        if tail in ("bows", "grass"):
            pts = []
            for i in range(41):
                t = i / 40
                pts.append(rot(math.sin(t * math.pi * 3) * 30 - t * 60, 108 + t * 190))
            if tail == "bows":
                self.d.line([(px(a_), px(b_)) for a_, b_ in pts], fill=(90, 66, 60), width=int(px(4 * s)), joint="curve")
                for i in (10, 22, 34):
                    self.bow(pts[i][0], pts[i][1], 0.72 * s)
            else:
                for off, col in ((-6, (188, 176, 84)), (5, (132, 164, 70))):
                    self.d.line([(px(a_ + off * s * math.sin(k * 0.9)), px(b_)) for k, (a_, b_) in enumerate(pts)],
                                fill=col, width=int(px(9 * s)), joint="curve")
                for k in (-16, 0, 16):
                    self.d.line([px(pts[-1][0]), px(pts[-1][1]), px(pts[-1][0] + k * s), px(pts[-1][1] + 36 * s)],
                                fill=(188, 176, 84), width=int(px(6 * s)))
        self.poly([top, right, mid], (232, 66, 62))
        self.poly([top, mid, left], (204, 46, 52))
        self.poly([left, mid, bot], (232, 66, 62))
        self.poly([mid, right, bot], (204, 46, 52))
        for p0, p1 in ((top, bot), (left, right)):
            self.d.line([px(p0[0]), px(p0[1]), px(p1[0]), px(p1[1])], fill=(120, 40, 36), width=int(px(5 * s)))

    def nest(self, x, y, s=1.0, bows=True, eggs=True):
        if eggs:
            for dx in (-78, -46, 72):
                self.ell(x + dx * s, y - 30 * s, 19 * s, 25 * s, (214, 236, 244))
                for ex, ey in ((-6, -8), (7, 2), (-2, 10)):
                    self.ell(x + (dx + ex) * s, y + (ey - 30) * s, 3 * s, 3 * s, (120, 110, 120))
        self.d.chord([px(x - 112 * s), px(y - 66 * s), px(x + 112 * s), px(y + 44 * s)], 0, 180, fill=(150, 106, 62))
        for _ in range(46):
            a, b = self.rnd.uniform(-102, 102), self.rnd.uniform(-14, 30)
            half = 30 * s
            tilt = self.rnd.uniform(-9, 9) * s
            self.d.line([px(x + a * s - half), px(y + b * s - tilt), px(x + a * s + half), px(y + b * s + tilt)],
                        fill=self.rnd.choice([(122, 82, 48), (184, 140, 84), (104, 70, 42)]), width=int(px(4 * s)))
        if bows:
            self.bow(x - 80 * s, y + 4 * s, 0.6 * s)
            self.bow(x + 82 * s, y + 2 * s, 0.6 * s)

    # ---- extra characters ----
    def _squirrel(self, x, y, s, fur, belly, mood):
        light = shade(fur, 1.22)
        for dx, dy, r in [(62, -40, 38), (104, -74, 52), (122, -134, 60), (112, -200, 62), (86, -252, 52), (52, -270, 36)]:
            self.ell(x + dx * s, y + dy * s, r * s, r * s, fur)
        for dx, dy, r in [(108, -110, 26), (114, -172, 30), (98, -226, 28), (70, -254, 20)]:
            self.ell(x + dx * s, y + dy * s, r * s, r * s, light)
        self.ell(x, y - 82 * s, 64 * s, 76 * s, fur)
        self.ell(x, y - 70 * s, 40 * s, 54 * s, belly)
        for sx in (-1, 1):
            self.ell(x + sx * 34 * s, y - 12 * s, 30 * s, 15 * s, shade(fur, 0.88))
            self.ell(x + sx * 24 * s, y - 92 * s, 17 * s, 21 * s, shade(fur, 0.92))
        hy = y - 186 * s
        for sx in (-1, 1):
            self.poly([(x + sx * 62 * s, hy - 22 * s), (x + sx * 50 * s, hy - 92 * s), (x + sx * 20 * s, hy - 50 * s)], fur)
            self.ell(x + sx * 43 * s, hy - 56 * s, 9 * s, 18 * s, (255, 190, 180))
            self.ell(x + sx * 50 * s, hy - 92 * s, 7 * s, 11 * s, shade(fur, 0.7))
        self.ell(x, hy, 68 * s, 60 * s, fur)
        for sx in (-1, 1):
            self.ell(x + sx * 22 * s, hy + 26 * s, 28 * s, 22 * s, belly)
        self.face(x, hy - 6 * s, s * 0.92, mood, eye_dx=30, nose=(120, 62, 52))
        if mood == "happy":
            self.rect(x - 8 * s, hy + 34 * s, x - 1 * s, hy + 45 * s, (255, 255, 255))
            self.rect(x + 1 * s, hy + 34 * s, x + 8 * s, hy + 45 * s, (255, 255, 255))

    def _goat(self, x, y, s, fur, belly, mood):
        horn, hoof, patch = (156, 134, 112), (92, 68, 56), (190, 140, 100)
        for sx in (-1, 1):
            self.rect(x + (sx * 40 - 15) * s, y - 68 * s, x + (sx * 40 + 15) * s, y - 8 * s, fur, r=10 * s)
            self.rect(x + (sx * 40 - 17) * s, y - 20 * s, x + (sx * 40 + 17) * s, y, hoof, r=6 * s)
        self.ell(x, y - 100 * s, 82 * s, 72 * s, fur)
        self.ell(x + 44 * s, y - 118 * s, 26 * s, 22 * s, patch)
        self.ell(x, y - 86 * s, 46 * s, 50 * s, belly)
        hy = y - 205 * s
        for sx in (-1, 1):  # horns, then floppy ears
            curve = [(14, -54), (20, -92), (40, -118), (68, -128), (98, -116), (112, -92), (90, -98), (70, -102),
                     (54, -90), (48, -72), (46, -50)]
            self.poly([(x + sx * a * s, hy + b * s) for a, b in curve], horn)
            for (a0, b0), (a1, b1) in (((20, -84), (48, -74)), ((34, -108), (56, -90)), ((62, -124), (70, -102))):
                self.d.line([px(x + sx * a0 * s), px(hy + b0 * s), px(x + sx * a1 * s), px(hy + b1 * s)],
                            fill=(122, 96, 72), width=max(1, int(px(4 * s))))
            self.poly([(x + sx * 52 * s, hy - 30 * s), (x + sx * 122 * s, hy - 12 * s), (x + sx * 134 * s, hy + 14 * s),
                       (x + sx * 62 * s, hy + 8 * s)], patch)
            self.poly([(x + sx * 66 * s, hy - 18 * s), (x + sx * 116 * s, hy - 4 * s), (x + sx * 120 * s, hy + 8 * s),
                       (x + sx * 70 * s, hy - 1 * s)], (250, 188, 180))
        self.ell(x, hy, 72 * s, 66 * s, fur)
        self.poly([(x - 18 * s, hy + 54 * s), (x + 18 * s, hy + 54 * s), (x, hy + 96 * s)], shade(fur, 0.86))
        self.ell(x, hy + 28 * s, 44 * s, 34 * s, belly)
        self.face(x, hy - 8 * s, s * 0.95, mood, eye_dx=31, nose=(206, 120, 130))

    def _monkey(self, x, y, s, fur, belly, mood):
        tan = shade((242, 206, 164), 1.0 if self.sky != "night" else 0.84)
        self.arc(x + 72 * s, y - 80 * s, 56 * s, 66 * s, 270, 150, fur, 17 * s)
        self.arc(x + 108 * s, y - 138 * s, 22 * s, 22 * s, 100, 360, fur, 15 * s)
        self.ell(x, y - 88 * s, 64 * s, 76 * s, fur)
        self.ell(x, y - 76 * s, 38 * s, 52 * s, tan)
        for sx in (-1, 1):
            self.ell(x + sx * 36 * s, y - 14 * s, 32 * s, 17 * s, tan)
            self.ell(x + sx * 62 * s, y - 96 * s, 18 * s, 46 * s, shade(fur, 0.9))
            self.ell(x + sx * 64 * s, y - 54 * s, 18 * s, 16 * s, tan)
        hy = y - 196 * s
        for sx in (-1, 1):
            self.ell(x + sx * 74 * s, hy - 4 * s, 30 * s, 32 * s, fur)
            self.ell(x + sx * 76 * s, hy - 4 * s, 18 * s, 20 * s, tan)
        self.ell(x, hy, 72 * s, 68 * s, fur)
        for sx in (-1, 1):
            self.ell(x + sx * 27 * s, hy - 8 * s, 34 * s, 36 * s, tan)
        self.ell(x, hy + 22 * s, 55 * s, 38 * s, tan)
        self.ell(x, hy - 62 * s, 12 * s, 20 * s, fur)  # tuft
        self.face(x, hy - 6 * s, s * 0.92, mood, eye_dx=29, nose=(96, 60, 46))

    def _sparrow(self, x, y, s, fur, belly, mood):
        dk = shade(fur, 0.72)
        self.poly([(x - 52 * s, y - 66 * s), (x - 116 * s, y - 96 * s), (x - 104 * s, y - 40 * s)], dk)
        self.ell(x, y - 76 * s, 70 * s, 72 * s, fur)
        self.ell(x, y - 58 * s, 46 * s, 48 * s, shade((250, 236, 214), 1.0 if self.sky != "night" else 0.85))
        for sx in (-1, 1):
            self.ell(x + sx * 60 * s, y - 68 * s, 24 * s, 40 * s, dk)
            self.ell(x + sx * 24 * s, y - 6 * s, 15 * s, 8 * s, (224, 140, 60))
        self.ell(x, y - 138 * s, 26 * s, 12 * s, dk)  # cap
        hy = y - 100 * s
        for sx in (-1, 1):
            ex = x + sx * 26 * s
            if mood == "sleepy":
                self.arc(ex, hy - 6 * s, 13 * s, 11 * s, 20, 160, (50, 40, 50), 4 * s)
            else:
                rr = 13 if mood in ("surprised", "sad") else 11
                self.ell(ex, hy - 6 * s, rr * s, rr * s, (40, 34, 46))
                self.ell(ex + 3 * s, hy - 10 * s, 4 * s, 4 * s, (255, 255, 255))
            self.ell(x + sx * 42 * s, hy + 14 * s, 11 * s, 8 * s, (255, 170, 160))
        self.poly([(x - 15 * s, hy + 6 * s), (x + 15 * s, hy + 6 * s), (x, hy + 30 * s)], (240, 160, 50))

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
    if "snow" in things:
        sc.snow = True
    if "hollow" in things:
        sc.hollow()
    elif "sea" in things:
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
    if "bigtree" in spec:
        bt = spec["bigtree"]
        sc.bigtree(bt.get("x", 0.7) * VW, bt.get("branch_y", 600))
    if "stream" in things:
        sc.stream()
    for xf in spec.get("stones", []):
        sc.stone(xf * VW)
    dm = spec.get("dam")
    if dm:
        sc.dam(dm["x"] * VW, dm.get("y", 850), dm.get("s", 1.0))
    if "wind" in things:
        sc.wind()
    for xf, y, scale in spec.get("bows", []):
        sc.bow(xf * VW, y, scale)
    k = spec.get("kite")
    if k:
        st = k.get("string")
        sc.kite(k["x"] * VW, k["y"], k.get("s", 1.0), k.get("tail", "bows"), (st[0] * VW, st[1]) if st else None, k.get("tilt", 18))
    for c in spec.get("chars", []):  # [kind, x_frac, mood, scale, optional ground y]
        kind, xf, mood, scale = c[:4]
        sc.character(kind, xf * VW, c[4] if len(c) > 4 else 812, scale, mood)
    n = spec.get("nest")
    if n:
        sc.nest(n[0] * VW, n[1], n[2])
    if "fireflies" in things:
        sc.fireflies()
    if "rain" in things:
        sc.rain()
    if "snowfall" in things:
        sc.snowfall()
    return sc
