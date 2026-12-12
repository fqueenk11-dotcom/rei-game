"""Small pixel-art toolkit used by the asset generators (Pillow only)."""
import os
from PIL import Image, ImageDraw

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
SPR = os.path.join(ROOT, "assets", "sprites")
os.makedirs(SPR, exist_ok=True)


def hexc(h, a=255):
    h = h.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), a)


class Canvas:
    def __init__(self, w=64, h=64):
        self.im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        self.d = ImageDraw.Draw(self.im)

    @property
    def w(self):
        return self.im.width

    @property
    def h(self):
        return self.im.height

    def px(self, x, y, c):
        x = int(round(x))
        y = int(round(y))
        if 0 <= x < self.w and 0 <= y < self.h:
            self.im.putpixel((x, y), c)

    def rect(self, x0, y0, x1, y1, c):
        x0, y0, x1, y1 = int(x0), int(y0), int(x1), int(y1)
        if x1 < x0 or y1 < y0:
            return
        self.d.rectangle([x0, y0, x1, y1], fill=c)

    def poly(self, pts, c, outline=None):
        self.d.polygon([(int(round(x)), int(round(y))) for x, y in pts], fill=c, outline=outline)

    def ellipse(self, x0, y0, x1, y1, c, outline=None):
        self.d.ellipse([int(x0), int(y0), int(x1), int(y1)], fill=c, outline=outline)

    def line(self, x0, y0, x1, y1, c, w=1):
        x0, y0, x1, y1 = [int(round(v)) for v in (x0, y0, x1, y1)]
        dx = abs(x1 - x0)
        dy = -abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx + dy
        o = -((w - 1) // 2)
        while True:
            self.rect(x0 + o, y0 + o, x0 + o + w - 1, y0 + o + w - 1, c)
            if x0 == x1 and y0 == y1:
                break
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x0 += sx
            if e2 <= dx:
                err += dx
                y0 += sy


def outline(im, color=(6, 7, 12, 255), diagonal=False):
    """Add a 1px outline around opaque pixels (only on transparent neighbours)."""
    src = im.copy()
    w, h = im.size
    sp = src.load()
    dp = im.load()
    for y in range(h):
        for x in range(w):
            if sp[x, y][3] != 0:
                continue
            hit = False
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nx, ny = x + dx, y + dy
                if 0 <= nx < w and 0 <= ny < h and sp[nx, ny][3] > 200:
                    hit = True
                    break
            if hit:
                dp[x, y] = color
    return im


def tint(im, color):
    """Replace every opaque pixel's RGB with color (keeps alpha)."""
    out = im.copy()
    p = out.load()
    for y in range(out.height):
        for x in range(out.width):
            a = p[x, y][3]
            if a:
                p[x, y] = (color[0], color[1], color[2], a)
    return out


def checker(im, parity=0):
    """Keep only a checkerboard of pixels (dithered translucency)."""
    out = im.copy()
    p = out.load()
    for y in range(out.height):
        for x in range(out.width):
            if (x + y + parity) % 2:
                p[x, y] = (0, 0, 0, 0)
    return out


def save(im, name):
    path = os.path.join(SPR, name)
    im.save(path)
    return path
