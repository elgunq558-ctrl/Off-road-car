import os, sys, math, random, gc, tempfile
from collections import OrderedDict
from functools import lru_cache

os.environ["SDL_IOS_ORIENTATIONS"] = "LandscapeLeft LandscapeRight"
import pygame

pygame.init()
info = pygame.display.Info()
raw_w = info.current_w if info.current_w > 0 else 1280
raw_h = info.current_h if info.current_h > 0 else 720
big, small = max(raw_w, raw_h), min(raw_w, raw_h)
H = 480
W = max(720, int(H * big / max(1, small)))

flags = pygame.FULLSCREEN | pygame.SCALED
try:
    screen = pygame.display.set_mode((W, H), flags)
except pygame.error:
    screen = pygame.display.set_mode((W, H))

clock = pygame.time.Clock()
font = pygame.font.Font(None, 34)
bigfont = pygame.font.Font(None, 64)

HOR = int(H * 0.42)      # ufuq
F = H * 0.9              # kamera fokusu
CAMH = 1.15
RW = 1.6                 # yolun yari eni
DRAW = 44
HAZE = (176, 205, 225)


def mix(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def curve(i):
    return 0.016 * math.sin(i * 0.021) + 0.011 * math.sin(i * 0.057)


def hill(i):
    return 1.3 * math.sin(i * 0.035) + 0.5 * math.sin(i * 0.089)


@lru_cache(maxsize=512)
def puddle(i):
    r = random.Random(i * 7919)
    return r.uniform(-0.65, 0.65) if r.random() < 0.07 else None


@lru_cache(maxsize=512)
def rock(i):
    r = random.Random(i * 104729)
    return r.uniform(-0.75, 0.75) if i > 30 and r.random() < 0.022 else None


# ---------- Hazir sekiller ----------
def make_sky():
    s = pygame.Surface((W, HOR + 60))
    for y in range(HOR + 60):
        pygame.draw.line(s, mix((45, 120, 215), (190, 225, 250), min(1, y / max(1, HOR))), (0, y), (W, y))
    glow = pygame.Surface((220, 220), pygame.SRCALPHA)
    for r in range(110, 30, -4):
        pygame.draw.circle(glow, (255, 240, 180, 9), (110, 110), r)
    pygame.draw.circle(glow, (255, 250, 220), (110, 110), 32)
    s.blit(glow, (int(W * 0.72), 0))
    return s


def make_cloud():
    s = pygame.Surface((220, 90), pygame.SRCALPHA)
    for _ in range(28):
        x, y = random.randint(40, 180), random.randint(38, 58)
        r = random.randint(14, 30)
        pygame.draw.circle(s, (225, 235, 248, 170), (x, y + 4), r)
        pygame.draw.circle(s, (255, 255, 255, 200), (x, y - 3), r - 4)
    return s


def make_mountains(base, amp, color, snow):
    s = pygame.Surface((W * 2, 200), pygame.SRCALPHA)
    n = 24
    hs = [base + random.randint(-amp, amp) for _ in range(n)]
    hs.append(hs[0])
    step = W * 2 / n
    pts = [(i * step, 200 - hs[i]) for i in range(n + 1)]
    pygame.draw.polygon(s, color, [(0, 200)] + pts + [(W * 2, 200)])
    for i in range(1, n):
        x, y = pts[i]
        if snow and hs[i] > hs[i - 1] and hs[i] > hs[i + 1]:
            pygame.draw.polygon(
                s,
                (240, 245, 250),
                [(x, y), (x - 18, y + 20), (x - 5, y + 15), (x + 4, y + 24), (x + 18, y + 19)],
            )
    return s


def make_tree():
    s = pygame.Surface((200, 320), pygame.SRCALPHA)
    pygame.draw.ellipse(s, (44, 74, 30, 255), (35, 292, 150, 26))
    for x in range(20):
        pygame.draw.line(s, mix((55, 36, 22), (150, 108, 68), 1 - abs(x - 6) / 14), (90 + x, 120), (90 + x, 306))
    for k in range(520):
        y = 12 + 250 * (k / 520)
        half = 8 + (y - 12) * 0.34
        x = 100 + random.uniform(-half, half)
        light = max(0, min(1, 0.55 - (x - 100) / (half * 1.6) + random.uniform(-0.2, 0.2)))
        col = mix((12, 42, 24), (105, 160, 70), light)
        w = random.randint(9, 20)
        pygame.draw.polygon(s, col, [(x, y - 9), (x - w, y + 12), (x, y + 6), (x + w, y + 12)])
    return s


def make_leaf_tree():
    s = pygame.Surface((240, 300), pygame.SRCALPHA)
    pygame.draw.ellipse(s, (44, 74, 30, 255), (50, 272, 170, 26))
    pygame.draw.polygon(s, (92, 64, 40), [(105, 290), (112, 150), (130, 150), (138, 290)])
    pygame.draw.line(s, (140, 102, 66), (115, 160), (112, 285), 6)
    for dx in (-55, 50, -20, 30):
        pygame.draw.line(s, (78, 54, 34), (121, 185), (121 + dx, 105), 9)
    for k in range(750):
        a, r = random.uniform(0, 6.283), math.sqrt(random.random())
        x, y = 120 + math.cos(a) * r * 108, 105 + math.sin(a) * r * 95
        light = max(0, min(1, 0.55 - (x - 120) / 260 - (y - 105) / 200 + random.uniform(-0.2, 0.2)))
        pygame.draw.circle(s, mix((20, 55, 22), (150, 190, 70), light), (int(x), int(y)), random.randint(5, 12))
    return s


def make_rock():
    s = pygame.Surface((100, 70), pygame.SRCALPHA)
    pygame.draw.ellipse(s, (72, 52, 34, 255), (0, 45, 100, 25))
    pygame.draw.polygon(s, (105, 100, 94), [(8, 58), (18, 24), (46, 6), (78, 18), (94, 56), (55, 66)])
    pygame.draw.polygon(s, (160, 155, 145), [(18, 24), (46, 6), (78, 18), (50, 30)])
    return s


def make_car():
    s = pygame.Surface((300, 230), pygame.SRCALPHA)
    R = pygame.draw.rect
    pygame.draw.ellipse(s, (0, 0, 0, 90), (15, 190, 270, 38))
    for x in (22, 218):
        R(s, (22, 22, 22), (x, 120, 60, 94), border_radius=16)
    R(s, (35, 35, 38), (60, 165, 180, 22))
    pygame.draw.polygon(s, (170, 28, 24), [(78, 30), (222, 30), (248, 100), (52, 100)])
    pygame.draw.polygon(s, (60, 95, 125), [(90, 42), (210, 42), (230, 94), (70, 94)])
    pygame.draw.polygon(s, (130, 180, 210), [(96, 46), (140, 46), (100, 90), (76, 90)])
    R(s, (205, 38, 30), (42, 96, 216, 78), border_radius=14)
    R(s, (240, 90, 70), (48, 100, 204, 8), border_radius=4)
    R(s, (130, 20, 18), (42, 150, 216, 24), border_radius=8)
    for x in (52, 220):
        R(s, (255, 60, 40), (x, 112, 28, 30), border_radius=6)
        R(s, (255, 190, 150), (x + 5, 116, 8, 8))
    pygame.draw.circle(s, (25, 25, 25), (150, 122), 40)
    pygame.draw.circle(s, (170, 175, 180), (150, 122), 18)
    pygame.draw.circle(s, (80, 85, 90), (150, 122), 7)
    R(s, (45, 45, 48), (50, 172, 200, 14), border_radius=6)
    R(s, (30, 30, 30), (80, 20, 140, 8))
    for x in (90, 130, 170, 210):
        pygame.draw.circle(s, (255, 235, 140), (x, 17), 8)
    for _ in range(260):
        x, y = random.randint(30, 270), random.randint(140, 200)
        if s.get_at((x, y)).a > 200:
            pygame.draw.circle(s, random.choice([(105, 72, 42), (80, 54, 32)]), (x, y), random.randint(1, 4))
    return s


def fast(img):
    out = pygame.Surface(img.get_size()).convert()
    out.fill((255, 0, 255))
    out.blit(img, (0, 0))
    out.set_colorkey((255, 0, 255), pygame.RLEACCEL)
    return out


sky, cloud = make_sky(), make_cloud()
far_m = make_mountains(100, 55, (112, 145, 180), True)
near_m = make_mountains(55, 25, (62, 115, 82), False)
tree, leaf, rockimg = make_tree().convert_alpha(), make_leaf_tree().convert_alpha(), make_rock().convert_alpha()
car = make_car()
car = pygame.transform.smoothscale(car, (270, 207)).convert_alpha()


def realistic(img):
    w, h = img.get_size()
    out = img.copy()
    for y in range(h):
        v = int(255 - 95 * max(0, y / h - .25) / .75)
        out.fill((v, v, v), (0, y, w, 1), special_flags=pygame.BLEND_RGB_MULT)
    for x_ in range(w):
        v = int(255 - 100 * abs(x_ / max(1, w - 1) * 2 - 1) ** 3)
        out.fill((v, v, v), (x_, 0, 1, h), special_flags=pygame.BLEND_RGB_MULT)
    for k in range(5):
        out.fill((11, 11, 12), (62 + k * 9, 85 + k, 146 - k * 18, 10 - k * 2), special_flags=pygame.BLEND_RGB_ADD)
        pygame.draw.line(out, (150 + k * 14, 200 + k * 8, 228, 255), (96 + k, 80), (116 + k, 46))
    side = img.copy()
    side.fill((85, 70, 70), special_flags=pygame.BLEND_RGB_MULT)
    full = pygame.Surface((w, h), pygame.SRCALPHA)
    full.blit(side, (0, -5))
    full.blit(out, (0, 0))
    return full.convert_alpha()


car = realistic(car)
cars = {d: pygame.transform.rotate(car, -d * 4) for d in (-1, 0, 1)}
sky = sky.convert()
cloud = cloud.convert_alpha()
far_m, near_m = fast(far_m), fast(near_m)

cache, cache_px = OrderedDict(), 0


def sprite(img, width, fog):
    global cache_px
    width = min(520, max(6, int(1.12 ** round(math.log(max(6, width), 1.12)))))
    level = int(fog * 6)
    key = (id(img), width, level)
    pic = cache.get(key)
    if pic is not None:
        cache.move_to_end(key)
        return pic
    pic = pygame.transform.scale(img, (width, max(1, width * img.get_height() // max(1, img.get_width()))))
    if level:
        f = level / 8
        k = int(255 * (1 - f))
        pic.fill((k, k, k), special_flags=pygame.BLEND_RGB_MULT)
        pic.fill(tuple(int(c * f) for c in HAZE), special_flags=pygame.BLEND_RGB_ADD)
    pic = fast(pic)
    cache[key] = pic
    cache_px += pic.get_width() * pic.get_height()
    while cache_px > 14000000 and len(cache) > 1:
        old = cache.popitem(last=False)[1]
        cache_px -= old.get_width() * old.get_height()
    return pic


@lru_cache(maxsize=512)
def trees(i):
    r = random.Random(i * 7717 + 3)
    out = []
    for side in (-1, 1):
        if r.random() < .36:
            out.append((r.choice((0, 1)), side * r.uniform(1.35, 5.5), r.uniform(1.5, 3.0)))
    return tuple(out)


@lru_cache(maxsize=512)
def middle(i):
    r = random.Random(i * 9973 + 1)
    return tuple((r.random(), r.uniform(2.6, 4.8), r.choice((0, 1)), r.uniform(1.8, 2.9)) for _ in range(3))


def mix_pal(n, band):
    fog = (n / DRAW) ** 1.6
    base_colors = (
        (78, 138, 46) if band else (90, 152, 52),
        (112, 76, 45) if band else (103, 69, 40),
        (138, 108, 66), (70, 45, 27), (92, 64, 42), (140, 100, 62), (150, 185, 70),
        (66, 46, 30), (108, 128, 140), (168, 200, 222),
    )
    return fog, tuple(mix(c, HAZE, fog) for c in base_colors)


@lru_cache(maxsize=256)
def text(f, value, color, back=None):
    args = (value, True, color) if back is None else (value, True, color, back)
    return f.render(*args).convert_alpha()


def make_sign(dirs):
    s = pygame.Surface((180, 200), pygame.SRCALPHA)
    pygame.draw.ellipse(s, (44, 74, 30, 255), (50, 184, 80, 16))
    pygame.draw.rect(s, (96, 66, 40), (82, 80, 16, 112))
    pygame.draw.rect(s, (245, 245, 235), (4, 4, 172, 96), border_radius=12)
    pygame.draw.rect(s, (250, 190, 30), (10, 10, 160, 84), border_radius=8)
    ink = (25, 25, 28)
    for d in dirs:
        cx = 90 if len(dirs) == 1 else 90 + d * 40
        half = 50 if len(dirs) == 1 else 28
        pygame.draw.line(s, ink, (cx - d * half, 36), (cx + d * half * 0.4, 36), 14)
        pygame.draw.polygon(s, ink, [(cx + d * half, 36), (cx + d * half * 0.2, 14), (cx + d * half * 0.2, 58)])
        word = bigfont.render("SOL" if d < 0 else "SAĞ", True, ink)
        if len(dirs) == 2:
            word = pygame.transform.smoothscale(word, (word.get_width() * 3 // 4, word.get_height() * 3 // 4))
        s.blit(word, word.get_rect(center=(cx, 75)))
    return s.convert_alpha()


signs = {-1: make_sign((-1,)), 1: make_sign((1,)), 0: make_sign((-1, 1))}

# ---------- Duymeler ----------
left_btn = pygame.Rect(25, H - 145, 120, 120)
right_btn = pygame.Rect(165, H - 145, 120, 120)
brake_btn = pygame.Rect(W - 290, H - 130, 130, 105)
gas_btn = pygame.Rect(W - 135, H - 215, 105, 190)


def make_ui(keys):
    ui = pygame.Surface((W, H), pygame.SRCALPHA)
    for rect, name, d in ((left_btn, "left", -1), (right_btn, "right", 1)):
        c = rect.center
        pygame.draw.circle(ui, (255, 200, 60, 220) if name in keys else (20, 20, 25, 140), c, 60)
        pygame.draw.circle(ui, (230, 230, 235, 220), c, 60, 4)
        pygame.draw.polygon(ui, (255, 255, 255, 235), [(c[0] + 30 * d, c[1]), (c[0] - 18 * d, c[1] - 32), (c[0] - 18 * d, c[1] + 32)])
    for rect, name, label in ((brake_btn, "brake", "TORMOZ"), (gas_btn, "gas", "QAZ")):
        down = name in keys
        r = rect.move(0, 7 if down else 0)
        pygame.draw.rect(ui, (0, 0, 0, 110), r.move(6, 8), border_radius=18)
        pygame.draw.rect(ui, (120, 125, 132, 235) if down else (178, 184, 192, 235), r, border_radius=18)
        pygame.draw.rect(ui, (235, 238, 242), r, 4, border_radius=18)
        for y in range(r.top + 16, r.bottom - 30, 20):
            pygame.draw.rect(ui, (45, 47, 52), (r.left + 14, y, r.width - 28, 10), border_radius=5)
        t = font.render(label, True, (60, 220, 90) if name == "gas" else (255, 80, 70), (25, 25, 28))
        ui.blit(t, t.get_rect(center=(r.centerx, r.bottom - 17)))
    return ui


ui_cache = {}


def draw_buttons(keys):
    areas = (left_btn.inflate(8, 8), right_btn.inflate(8, 8), brake_btn.inflate(16, 24), gas_btn.inflate(16, 24))
    for name, area in zip(("left", "right", "brake", "gas"), areas):
        key = (name, name in keys)
        if key not in ui_cache:
            clip = area.clip(screen.get_rect())
            if clip.width > 0 and clip.height > 0:
                ui_cache[key] = make_ui({name} if name in keys else set()).subsurface(clip).copy()
        clip = area.clip(screen.get_rect())
        if key in ui_cache and clip.width > 0 and clip.height > 0:
            screen.blit(ui_cache[key], clip)


def pressed(fingers):
    keys = set()
    for p in fingers.values():
        for rect, name in ((left_btn, "left"), (right_btn, "right"), (gas_btn, "gas"), (brake_btn, "brake")):
            if rect.inflate(16, 16).collidepoint(p):
                keys.add(name)
    k = pygame.key.get_pressed()
    for code, name in ((pygame.K_LEFT, "left"), (pygame.K_RIGHT, "right"), (pygame.K_UP, "gas"), (pygame.K_DOWN, "brake")):
        if k[code]:
            keys.add(name)
    return keys


for down in (set(), {"left", "right", "gas", "brake"}):
    draw_buttons(down)

screen.fill((20, 30, 25))
screen.blit(bigfont.render("Yüklənir...", True, (255, 255, 255)), (W // 2 - 90, H // 2 - 20))
pygame.display.flip()
done_ = set()
for n4 in range(DRAW * 4 - 1, -1, -1):
    pygame.event.pump()
    z_ = n4 / 4 + .6
    for img, wides in ((tree, (1.7, 2.0, 2.3, 2.6, 2.8)), (leaf, (1.7, 2.0, 2.3, 2.6, 2.8)), (rockimg, (.6, .7))):
        for wide in wides:
            ow = int(wide * F / z_)
            if 5 < ow < 520:
                pic = sprite(img, ow, min(1, (z_ / DRAW)) ** 1.6)
                if id(pic) not in done_:
                    done_.add(id(pic))
                    screen.blit(pic, (0, 0))
del done_

# ---------- Icerden gorunus ----------
cam_btn = pygame.Rect(W - 160, 12, 145, 50)
CX, CY, WR = W // 2, H - 38, 132


def make_cabin():
    s = pygame.Surface((W, H), pygame.SRCALPHA)
    D, P, L = pygame.draw, pygame.draw.polygon, pygame.draw.line
    top = H - 150
    hood = [(W * .24, top + 4), (W * .37, top - 42), (W * .63, top - 42), (W * .76, top + 4)]
    P(s, (150, 24, 20), hood)
    P(s, (196, 40, 30), [(W * .33, top + 4), (W * .42, top - 42), (W * .58, top - 42), (W * .67, top + 4)])
    L(s, (255, 130, 110), (W * .40, top - 34), (W * .34, top - 4), 4)
    L(s, (100, 14, 12), (W * .5, top - 42), (W * .5, top), 3)
    for y in range(top, H):
        k = (y - top) / max(1, H - top)
        c = int(52 - 34 * k)
        L(s, (c, c, c + 4), (0, y), (W, y))
    grain = random.Random(8)
    for _ in range(2200):
        x, y = grain.randrange(W), grain.randrange(top + 3, H)
        c = grain.randint(14, 58)
        s.set_at((x, y), (c, c, c + 3, 255))
    L(s, (110, 112, 120), (0, top), (W, top), 3)
    for x in range(6, W, 16):
        L(s, (168, 128, 82), (x, top + 11), (x + 8, top + 11), 2)
    for vx in (int(W * .17), int(W * .83)):
        D.circle(s, (150, 154, 162), (vx, top + 50), 30)
        D.circle(s, (12, 12, 14), (vx, top + 50), 25)
        for k in (-12, 0, 12):
            L(s, (80, 82, 90), (vx - 20, top + 50 + k), (vx + 20, top + 50 + k), 4)
    D.ellipse(s, (8, 8, 10), (CX - 120, top + 8, 240, 135))
    D.circle(s, (170, 175, 184), (CX, H - 92), 50, 3)
    D.circle(s, (14, 16, 22), (CX, H - 92), 47)
    for k in range(11):
        a = math.radians(150 + k * 24)
        L(s, (235, 240, 245), (CX + 36 * math.cos(a), H - 92 + 36 * math.sin(a)), (CX + 44 * math.cos(a), H - 92 + 44 * math.sin(a)), 2)
    P(s, (22, 22, 25), [(0, 0), (W, 0), (W - 100, 14), (100, 14)])
    for flip in (False, True):
        X = (lambda x: W - x) if flip else (lambda x: x)
        P(s, (20, 20, 23), [(X(0), 0), (X(105), 0), (X(38), top + 2), (X(0), top + 2)])
        P(s, (44, 45, 50), [(X(82), 0), (X(105), 0), (X(38), top + 2), (X(24), top + 2)])
        L(s, (120, 124, 134), (X(105), 0), (X(38), top), 2)
    D.rect(s, (16, 16, 18), (CX - 82, 6, 164, 48), border_radius=14)
    D.rect(s, (120, 170, 215), (CX - 74, 12, 148, 36), border_radius=10)
    P(s, (72, 122, 62), [(CX - 72, 34), (CX - 20, 27), (CX + 30, 33), (CX + 72, 28), (CX + 72, 46), (CX - 72, 46)])
    P(s, (112, 80, 50), [(CX - 4, 30), (CX + 4, 30), (CX + 24, 46), (CX - 24, 46)])
    return s.convert_alpha()


def make_wheel_art():
    n = (WR + 20) * 4
    s = pygame.Surface((n, n), pygame.SRCALPHA)
    c, r = (n // 2, n // 2), WR * 2
    for deg in (180, 0, 90):
        a = math.radians(deg)
        end = (c[0] + r * math.cos(a), c[1] + r * math.sin(a))
        pygame.draw.line(s, (28, 29, 33), c, end, 46)
        pygame.draw.line(s, (120, 125, 136), c, end, 16)
    pygame.draw.circle(s, (14, 14, 16), c, r + 18, 38)
    pygame.draw.circle(s, (46, 46, 52), c, r + 11, 20)
    pygame.draw.circle(s, (92, 92, 102), c, r + 5, 4)
    for k in range(72):
        a = k * math.tau / 72
        pygame.draw.line(
            s,
            (170, 130, 84),
            (c[0] + (r - 15) * math.cos(a), c[1] + (r - 15) * math.sin(a)),
            (c[0] + (r - 15) * math.cos(a + .045), c[1] + (r - 15) * math.sin(a + .045)),
            3,
        )
    pygame.draw.line(s, (220, 40, 30), (c[0], c[1] - r - 16), (c[0], c[1] - r + 16), 12)
    pygame.draw.circle(s, (20, 20, 23), c, 66)
    pygame.draw.circle(s, (52, 54, 60), c, 56)
    pygame.draw.circle(s, (150, 156, 168), c, 22, 5)
    return s.convert_alpha()


def make_hand(flip):
    s = pygame.Surface((160, 160), pygame.SRCALPHA)
    D = pygame.draw
    skin, dark, light = (214, 156, 116), (160, 106, 76), (238, 188, 150)
    D.ellipse(s, dark, (42, 44, 66, 82))
    D.ellipse(s, skin, (45, 44, 60, 78))
    for k in range(4):
        y = 48 + k * 17
        D.line(s, dark, (62, y), (114, y + 3), 17)
        D.line(s, skin, (62, y - 1), (113, y + 2), 13)
        D.circle(s, skin, (113, y + 2), 7)
        D.circle(s, light, (92, y - 1), 4)
        D.ellipse(s, (236, 200, 184), (109, y - 2, 9, 7))
    D.line(s, dark, (62, 108), (82, 34), 23)
    D.line(s, skin, (62, 108), (82, 35), 19)
    D.circle(s, skin, (82, 35), 10)
    D.ellipse(s, (236, 200, 184), (78, 27, 9, 12))
    s = pygame.transform.smoothscale(s, (96, 96))
    return pygame.transform.flip(s, flip, False).convert_alpha()


cabin, wheel_art = fast(make_cabin()), make_wheel_art()
hands = {-1: make_hand(False), 1: make_hand(True)}
rot_cache = {}


def rotated(key, img, deg, zoom):
    k = (key, deg)
    if k not in rot_cache:
        rot_cache[k] = pygame.transform.rotozoom(img, -deg, zoom)
    return rot_cache[k]


def draw_cockpit(angle, speed, jolt):
    dy = int(jolt * .35)
    screen.blit(cabin, (0, dy))
    a = math.radians(150 + min(speed / 32, 1) * 240)
    pygame.draw.line(screen, (255, 70, 50), (CX, H - 92 + dy), (CX + 40 * math.cos(a), H - 92 + dy + 40 * math.sin(a)), 4)
    num = text(font, "%d" % int(speed * 4), (255, 255, 255))
    screen.blit(num, num.get_rect(center=(CX, H - 68 + dy)))
    deg = int(round(angle / 3)) * 3
    w = rotated(0, wheel_art, deg, .5)
    screen.blit(w, w.get_rect(center=(CX, CY + dy)))
    for side, base_deg in ((-1, 195), (1, 345)):
        a = math.radians(base_deg + deg)
        hx, hy = CX + WR * math.cos(a), CY + dy + WR * math.sin(a)
        sx, sy = CX + side * 285, H + 60
        ex, ey = (hx + sx) / 2 + side * 38, (hy + sy) / 2 + 22
        mx, my = (hx + ex) / 2, (hy + ey) / 2
        for p0, p1, w0, w1, col in (
            ((sx, sy), (ex, ey), 38, 29, (38, 58, 88)),
            ((ex, ey), (mx, my), 29, 21, (46, 70, 104)),
            ((mx, my), (hx, hy), 18, 12, (206, 148, 110)),
        ):
            vx, vy = p1[0] - p0[0], p1[1] - p0[1]
            ln = math.hypot(vx, vy) or 1
            nx, ny = -vy / ln, vx / ln
            pygame.draw.polygon(
                screen,
                col,
                [
                    (p0[0] + nx * w0, p0[1] + ny * w0),
                    (p1[0] + nx * w1, p1[1] + ny * w1),
                    (p1[0] - nx * w1, p1[1] - ny * w1),
                    (p0[0] - nx * w0, p0[1] - ny * w0),
                ],
            )
            pygame.draw.circle(screen, col, (int(p1[0]), int(p1[1])), w1)
        h = rotated(side, hands[side], deg, 1)
        screen.blit(h, h.get_rect(center=(hx, hy)))


for deg in range(-90, 91, 3):
    rotated(0, wheel_art, deg, .5)
    rotated(-1, hands[-1], deg, 1)
    rotated(1, hands[1], deg, 1)

# ---------- Yol sethleri ----------
SURF = {
    "qum":    ("Qum", (206, 172, 112), (176, 142, 90), (222, 194, 138), (236, 212, 160), 3.0, .42, 19, (222, 196, 142)),
    "cinqil": ("Çınqıl", (132, 128, 122), (104, 100, 96), (150, 142, 128), (188, 184, 176), 4.5, .16, 24, (165, 160, 150)),
    "torpaq": ("Quru torpaq", (150, 104, 66), (116, 78, 48), (166, 128, 84), (182, 140, 96), 7.0, .08, 27, (188, 148, 104)),
    "palciq": ("Palçıq", (92, 62, 40), (56, 36, 22), (118, 90, 58), (128, 94, 62), 2.2, .55, 15, (84, 56, 34)),
}
K, HALF = 0.014, 1.6


def make_pal(kind, n, band):
    fog = (n / DRAW) ** 1.6
    _, base_, rut, edge, stone = SURF[kind][:5]
    k = 1.0 if band else .93
    return tuple(mix(tuple(int(v * k) for v in c), HAZE, fog) for c in (base_, rut, edge, stone, tuple(int(v * .6) for v in base_)))


SPAL = {k: [(make_pal(k, n, 0), make_pal(k, n, 1)) for n in range(DRAW)] for k in SURF}
GRASS = [(mix((90, 152, 52), HAZE, (n / DRAW) ** 1.6), mix((78, 138, 46), HAZE, (n / DRAW) ** 1.6)) for n in range(DRAW)]


@lru_cache(maxsize=256)
def grit(i):
    r = random.Random(i * 613)
    return tuple((r.uniform(-.95, .95), r.random(), r.uniform(.5, 1.5)) for _ in range(9))


# ---------- Oyun ----------
pos, speed, x, psi, vpsi, camyaw, shake, t = 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0
view, angle, crash = 0, 0.0, 0.0
fingers, parts, drops, turns = {}, [], [], []
touch_active = False
kinds = list(SURF)
sections = [(-999, random.choice(kinds))]


def new_fork(at, cur):
    a, b = random.sample([k for k in kinds if k != cur], 2)
    return {"f": at, -1: a, 1: b}


fork = new_fork(110, sections[0][1])


def surf_at(i):
    for st, k in reversed(sections):
        if i >= st:
            return k


def bend(i):
    c = curve(i)
    for f, side in turns:
        if f <= i < f + 30:
            c += side * K
    return c


def off(i, side):
    d = i - fork["f"]
    if d <= 0:
        return 0.0
    return side * K * (d * d / 2 if d < 30 else 450 + 30 * (d - 30))


def roads_at(i):
    if i < fork["f"]:
        return ((0.0, surf_at(i)),)
    return ((off(i, -1), fork[-1]), (off(i, 1), fork[1]))


def trees_at(i):
    centres = [c for c, _ in roads_at(i)]
    for f, side in turns[-1:]:
        d = i - f
        if 0 < d < 150:
            prof = d * d / 2 if d < 30 else 450 + 30 * (d - 30)
            centres.append(centres[0] - side * 2 * K * prof)
    centres.sort()
    out = [
        (leaf if kd else tree, c + u * 2, wide)
        for c in centres
        for kd, u, wide in trees(i)
        if all(abs(c + u * 2 - o) > HALF + .7 for o in centres)
    ]
    if len(centres) > 1:
        left, right = centres[0], centres[-1]
        a, b, c = middle(i)
        spots = [(left + a[1], a), (right - b[1], b)]
        if right - left > 8:
            spots.append((left + c[0] * (right - left), c))
        for u, (chance, _, kd, wide) in spots:
            if (chance < .5 or u == left + c[0] * (right - left)) and all(abs(u - o) > HALF + .7 for o in centres):
                out.append((leaf if kd else tree, u, wide))
    return out


def reset():
    global pos, speed, x, psi, vpsi, camyaw, shake, angle, crash, parts, drops, turns, sections, fork, fingers
    pos = speed = x = psi = vpsi = camyaw = shake = angle = crash = 0.0
    parts, drops, turns, fingers = [], [], [], {}
    sections = [(-999, random.choice(kinds))]
    fork = new_fork(110, sections[0][1])
    global tire_mud, off_dist, gear, coin_seed, sus, sus_v, old_speed, old_gear
    sus = sus_v = old_speed = 0.0
    old_gear = 1
    coin_seed = random.randrange(100000)
    coin.cache_clear()
    taken.clear()
    gear = 1
    tire_mud = off_dist = 0.0


# ---------- Menyu ve Game Over ----------
B1 = pygame.Rect(W // 2 - 150, 235, 300, 66)
B2 = pygame.Rect(W // 2 - 150, 320, 300, 66)


def panel(title, color, first, second):
    pygame.draw.rect(screen, (18, 20, 26), (W // 2 - 210, 95, 420, 320), border_radius=24)
    pygame.draw.rect(screen, color, (W // 2 - 210, 95, 420, 320), 5, border_radius=24)
    head = pygame.font.Font(None, 92).render(title, True, color)
    screen.blit(head, head.get_rect(center=(W // 2, 165)))
    for r, label, fill in ((B1, first, (40, 150, 70)), (B2, second, (80, 86, 100))):
        pygame.draw.rect(screen, fill, r, border_radius=18)
        pygame.draw.rect(screen, (240, 240, 240), r, 3, border_radius=18)
        img = bigfont.render(label, True, (255, 255, 255))
        screen.blit(img, img.get_rect(center=r.center))
    if title == "OFFROAD":
        total = font.render("Coin: %d" % coins, True, (255, 215, 40))
        box = total.get_rect(center=(W // 2 + 16, 212))
        screen.blit(total, box)
        pygame.draw.circle(screen, (168, 112, 8), (box.left - 20, 212), 13)
        pygame.draw.circle(screen, (255, 206, 30), (box.left - 20, 212), 10)
    pygame.display.flip()


def show_menu():
    screen.blit(sky, (0, 0))
    screen.blit(far_m, (0, HOR - 165))
    screen.blit(near_m, (0, HOR - 140))
    screen.fill((90, 152, 52), (0, HOR + 58, W, H))
    pygame.draw.polygon(screen, (132, 92, 58), [(W // 2 - 60, HOR + 58), (W // 2 + 60, HOR + 58), (W * 3 // 4, H), (W // 4, H)])
    screen.blit(car, (W - 290, H - 215))
    panel("OFFROAD", (250, 190, 40), "BAŞLA", "ÇIXIŞ")


STICK = {
    "palciq": ((84, 56, 32), 4, 30),
    "qum": ((214, 182, 122), 1, 46),
    "torpaq": ((158, 112, 72), 2, 34),
    "cinqil": ((150, 146, 138), 2, 20),
}
GEARS = {1: (6, 9), 2: (11, 9), 3: (17, 9), 4: (24, 8.5), 5: (32, 8)}
gear = 1
down_btn = pygame.Rect(25, H - 222, 92, 64)
up_btn = pygame.Rect(193, H - 222, 92, 64)
gear_box = pygame.Rect(123, H - 222, 64, 64)


def shift(p):
    global gear
    step = 1 if up_btn.collidepoint(p) else -1 if down_btn.collidepoint(p) else 0
    new = max(-1, min(5, gear + step))
    if (new == -1 or gear == -1) and new != gear and abs(speed) > 1:
        return
    gear = new


def draw_gears():
    for r, d in ((down_btn, 1), (up_btn, -1)):
        pygame.draw.rect(screen, (22, 26, 34), r, border_radius=14)
        pygame.draw.rect(screen, (230, 232, 236), r, 3, border_radius=14)
        cx, cy = r.center
        up = d < 0
        tip, back = (cy - 18, cy + 12) if up else (cy + 18, cy - 12)
        pygame.draw.polygon(screen, (255, 255, 255), [(cx, tip), (cx - 22, back), (cx + 22, back)])
    pygame.draw.rect(screen, (12, 14, 18), gear_box, border_radius=10)
    pygame.draw.rect(screen, (250, 190, 40), gear_box, 3, border_radius=10)
    mark = text(bigfont, "R" if gear < 0 else "N" if gear == 0 else str(gear), (255, 80, 70) if gear < 0 else (255, 220, 80))
    screen.blit(mark, mark.get_rect(center=gear_box.center))


# ---------- Android-uygun Coin yaddasi ----------
def resolve_coin_file():
    candidates = [
        os.environ.get("ANDROID_PRIVATE"),
        os.environ.get("XDG_DATA_HOME"),
        os.environ.get("HOME"),
        tempfile.gettempdir(),
    ]
    for base in candidates:
        if not base:
            continue
        try:
            os.makedirs(base, exist_ok=True)
            test_path = os.path.join(base, "offroad_coins.txt")
            with open(test_path, "a", encoding="utf-8"):
                pass
            return test_path
        except OSError:
            continue
    return os.path.join(tempfile.gettempdir(), "offroad_coins.txt")


COIN_FILE = resolve_coin_file()


def load_coins():
    try:
        with open(COIN_FILE, "r", encoding="utf-8") as f:
            return int(f.read().strip())
    except (OSError, ValueError):
        return 0


def save_coins():
    try:
        tmp = COIN_FILE + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            f.write(str(coins))
        os.replace(tmp, COIN_FILE)
    except OSError:
        pass


coins, taken, coin_flash = load_coins(), set(), 0.0
coin_seed = random.randrange(100000)


@lru_cache(maxsize=512)
def coin(i):
    r = random.Random(i * 31337 + coin_seed)
    return r.uniform(-.7, .7) if i > 25 and r.random() < 1 / 70 else None


def make_coin(w):
    c = pygame.Surface((100, 120), pygame.SRCALPHA)
    pygame.draw.ellipse(c, (70, 52, 30, 255), (28, 108, 44, 10))
    pygame.draw.ellipse(c, (168, 112, 8), (50 - w // 2, 10, w, 84))
    pygame.draw.ellipse(c, (255, 206, 30), (50 - w * 7 // 16, 15, w * 7 // 8, 74))
    pygame.draw.ellipse(c, (222, 164, 12), (50 - w * 5 // 16, 25, w * 5 // 8, 54), 4)
    pygame.draw.ellipse(c, (255, 245, 170), (50 - w * 5 // 16, 24, max(4, w // 5), 20))
    return c.convert_alpha()


COIN_FRAMES = [make_coin(w) for w in (84, 70, 46, 24, 46, 70)]

soft_shadow = pygame.Surface((300, 60), pygame.SRCALPHA)
for k in range(8):
    pygame.draw.ellipse(soft_shadow, (0, 0, 0, 22), (k * 8, k * 3, 300 - k * 16, 60 - k * 6))
soft_shadow = soft_shadow.convert_alpha()
sus, sus_v, old_speed, old_gear, shift_flash = 0.0, 0.0, 0.0, 1, 0.0


def speed_lines(v):
    for _ in range(int((v - 12) * .7)):
        side = random.choice((-1, 1))
        px_ = W / 2 + side * random.uniform(W * .28, W * .5)
        py_ = random.uniform(70, H - 60)
        dx_, dy_ = px_ - W / 2, py_ - HOR
        k = .04 + v * .0035
        pygame.draw.line(screen, (225, 236, 245), (px_, py_), (px_ + dx_ * k, py_ + dy_ * k), 2)


off_dist = 0.0
OFF_LIMIT = 7.0
tire_kind, tire_mud, spin_phase = "torpaq", 0.0, 0.0


def draw_wheels(cx, cy, d):
    a = math.radians(d * 4)
    ca, sa = math.cos(a), math.sin(a)

    def at(lx, ly):
        return cx + lx * ca - ly * sa, cy + lx * sa + ly * ca

    color, size, count = STICK[tire_kind]
    mixk = min(1, tire_mud * 1.2)
    for side in (-1, 1):
        wx, wy = at(side * 90, 73)
        pygame.draw.rect(screen, (16, 16, 18), (wx - 34, wy - 38, 68, 74), border_radius=17)
        step = .42
        shift_p = (-spin_phase) % step
        for k in range(-4, 4):
            ang = k * step + shift_p
            if -1.45 < ang < 1.45:
                c_ = math.cos(ang)
                y = wy - 1 + 35 * math.sin(ang)
                h = max(2, int(10 * c_))
                col = mix((int(48 + 75 * c_),) * 3, color, mixk * .6)
                pygame.draw.line(screen, col, (wx - 28, y - 4), (wx, y + 3), h)
                pygame.draw.line(screen, col, (wx, y + 3), (wx + 28, y - 4), h)
                pygame.draw.rect(screen, col, (wx + side * 33 - 5, y - h // 2, 10, h))
        light = mix(color, (255, 255, 255), .22)
        for k in range(int(tire_mud * count)):
            ang = (k * 2.39 - spin_phase) % math.tau - math.pi
            if -1.4 < ang < 1.4:
                px_ = int(wx + ((k * 37) % 62) - 31)
                py_ = int(wy + 36 * math.sin(ang))
                r_ = max(1, int((size + k % 3) * math.cos(ang)))
                pygame.draw.circle(screen, color, (px_, py_), r_)
                if r_ > 2:
                    pygame.draw.circle(screen, light, (px_ - 1, py_ - 2), r_ // 2)
        if tire_kind == "palciq" and tire_mud > .5:
            for k in range(3):
                pygame.draw.circle(screen, color, (int(wx - 18 + k * 18), int(wy + 36 + k % 2 * 3)), int(3 + tire_mud * 4))


# ---------- 360 baxis ----------
def sub(a, b): return (a[0] - b[0], a[1] - b[1], a[2] - b[2])
def dot(a, b): return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def normal(p):
    x_ = y_ = z_ = 0.0
    for i in range(len(p)):
        a, b = p[i - 1], p[i]
        x_ += (a[1] - b[1]) * (a[2] + b[2])
        y_ += (a[2] - b[2]) * (a[0] + b[0])
        z_ += (a[0] - b[0]) * (a[1] + b[1])
    d = math.sqrt(x_ * x_ + y_ * y_ + z_ * z_) or 1
    return (x_ / d, y_ / d, z_ / d)


MODEL = []


def face(pts, col, out):
    n = normal(pts)
    if dot(n, out) < 0:
        pts, n = pts[::-1], (-n[0], -n[1], -n[2])
    MODEL.append((pts, n, col))


def solid(a, b, col):
    mid = [sum(p[i] for p in a + b) / (2 * len(a)) for i in range(3)]
    for f in [a, b] + [[a[i - 1], a[i], b[i], b[i - 1]] for i in range(len(a))]:
        c = [sum(p[i] for p in f) / len(f) for i in range(3)]
        face(f, col, sub(c, mid))


def side_face(profile, x0, x1, col):
    solid([(x0, y, z) for z, y in profile], [(x1, y, z) for z, y in profile], col)


def box(x0, x1, y0, y1, z0, z1, col):
    side_face([(z0, y0), (z1, y0), (z1, y1), (z0, y1)], x0, x1, col)


def split(f, n, d):
    pts = f[0]
    ds = [dot(n, p) - d for p in pts]
    if all(abs(v) < 1e-4 for v in ds):
        return (f, None) if dot(n, f[1]) > 0 else (None, f)
    if min(ds) > -1e-4:
        return f, None
    if max(ds) < 1e-4:
        return None, f
    a, b = [], []
    for i in range(len(pts)):
        p, q, u, v = pts[i - 1], pts[i], ds[i - 1], ds[i]
        if u * v < 0 and abs(u - v) > 1e-4:
            k = u / (u - v)
            m = tuple(p[j] + (q[j] - p[j]) * k for j in range(3))
            a.append(m)
            b.append(m)
        if v >= -1e-4:
            a.append(q)
        if v <= 1e-4:
            b.append(q)
    return (a, f[1], f[2]), (b, f[1], f[2])


def build(faces):
    if not faces:
        return None
    root = faces[len(faces) // 2]
    n, d = root[1], dot(root[1], root[0][0])
    front, back = [], []
    for f in faces:
        if f is not root:
            a, b = split(f, n, d)
            if a:
                front.append(a)
            if b:
                back.append(b)
    return n, d, root, build(front), build(back)


def order(node, eye, out):
    if node:
        n, d, f, front, back = node
        if dot(n, eye) > d:
            order(back, eye, out)
            out.append(f)
            order(front, eye, out)
        else:
            order(front, eye, out)
            order(back, eye, out)


RED, DARK, GLASS_, ROOF = (205, 38, 30), (36, 36, 40), (100, 160, 200), (170, 28, 24)
side_face([(-1.95, .8), (1.95, .8), (2.0, 1.45), (-1.95, 1.5)], -.98, .98, RED)
side_face([(.6, 1.45), (1.98, 1.45), (1.9, 1.64), (.6, 1.74)], -.82, .82, RED)
side_face([(-1.75, 1.48), (.62, 1.46), (.22, 2.35), (-1.55, 2.35)], -.88, .88, ROOF)
box(-.8, .8, 2.35, 2.45, -1.0, -.86, DARK)
for x_ in (-.66, -.28, .1, .48):
    box(x_, x_ + .2, 2.42, 2.6, -1.0, -.85, (255, 232, 130))
box(-1.02, 1.02, .66, .95, -2.14, -1.96, DARK)
box(-1.02, 1.02, .66, .95, 1.97, 2.18, DARK)
ring_ = [(math.cos(i * math.pi / 6), math.sin(i * math.pi / 6)) for i in range(12)]
for rad, z0, z1, col in ((.5, -2.28, -1.97, DARK), (.22, -2.31, -2.29, (175, 180, 190))):
    solid([(c_ * rad, 1.4 + s_ * rad, z0) for c_, s_ in ring_], [(c_ * rad, 1.4 + s_ * rad, z1) for c_, s_ in ring_], col)
face([(-.76, 1.6, .575), (.76, 1.6, .575), (.76, 2.26, .275), (-.76, 2.26, .275)], GLASS_, (0, .4, 1))
face([(-.7, 1.66, -1.736), (.7, 1.66, -1.736), (.7, 2.2, -1.596), (-.7, 2.2, -1.596)], GLASS_, (0, .2, -1))
for s_ in (-1, 1):
    for q in ([(-.5, 1.6), (.42, 1.6), (.16, 2.22), (-.5, 2.22)], [(-1.55, 1.6), (-.66, 1.6), (-.66, 2.22), (-1.44, 2.22)]):
        face([(s_ * .895, y, z) for z, y in q], GLASS_, (s_, 0, 0))
    face([(s_ * .99, 1.3, -.45), (s_ * .99, 1.3, -.2), (s_ * .99, 1.37, -.2), (s_ * .99, 1.37, -.45)], DARK, (s_, 0, 0))
    for y0, y1, z, col, dz in ((1.08, 1.38, -1.975, (255, 62, 42), -1), (1.14, 1.36, 2.01, (255, 248, 205), 1)):
        a, b = sorted((s_ * .6, s_ * .9))
        face([(a, y0, z), (b, y0, z), (b, y1, z), (a, y1, z)], col, (0, 0, dz))
for y in (1.14, 1.24, 1.34):
    face([(-.45, y, 2.02), (.45, y, 2.02), (.45, y + .05, 2.02), (-.45, y + .05, 2.02)], DARK, (0, 0, 1))
BODY = build(MODEL)

orbit, az, lift, drag_from = False, 0.0, 2.8, {}
back_btn = pygame.Rect(W // 2 - 110, H - 78, 220, 58)


def orbit_event(e):
    global orbit, az, lift, fingers, touch_active
    if state != "play":
        drag_from.clear()
        return False
    if e.type in (pygame.FINGERDOWN, pygame.FINGERMOTION, pygame.FINGERUP):
        touch_active = True
        key, p = e.finger_id, (e.x * W, e.y * H)
        down, move, up = e.type == pygame.FINGERDOWN, e.type == pygame.FINGERMOTION, e.type == pygame.FINGERUP
    elif e.type in (pygame.MOUSEBUTTONDOWN, pygame.MOUSEMOTION, pygame.MOUSEBUTTONUP) and not touch_active and not getattr(e, "touch", False):
        key, p = "m", e.pos
        down, move, up = e.type == pygame.MOUSEBUTTONDOWN, e.type == pygame.MOUSEMOTION, e.type == pygame.MOUSEBUTTONUP
    else:
        return False
    if down:
        if orbit and back_btn.collidepoint(p):
            orbit, fingers = False, {}
            drag_from.clear()
            return True
        busy = any(r.inflate(24, 24).collidepoint(p) for r in (left_btn, right_btn, gas_btn, brake_btn, up_btn, down_btn, cam_btn))
        if orbit or (view == 0 and not busy):
            drag_from[key] = p
    elif up:
        drag_from.pop(key, None)
    elif move and key in drag_from:
        dx_, dy_ = p[0] - drag_from[key][0], p[1] - drag_from[key][1]
        if not orbit and math.hypot(dx_, dy_) > 22:
            orbit, az, lift, fingers = True, 0.0, 2.8, {}
        if orbit:
            az = (az + dx_ * .011) % math.tau
            lift = max(1.5, min(5.5, lift + dy_ * .02))
            drag_from[key] = p
    return orbit


def draw_orbit():
    dist = 9.0
    eye = (dist * math.sin(az), lift, -dist * math.cos(az))
    fw = (-eye[0], 1.3 - eye[1], -eye[2])
    ln = math.sqrt(dot(fw, fw)) or 1
    fw = tuple(v / ln for v in fw)
    hl = math.hypot(fw[0], fw[2]) or 1
    rt = (fw[2] / hl, 0.0, -fw[0] / hl)
    upv = (fw[1] * rt[2] - fw[2] * rt[1], fw[2] * rt[0] - fw[0] * rt[2], fw[0] * rt[1] - fw[1] * rt[0])

    def P(p):
        d_ = (p[0] - eye[0], p[1] - eye[1], p[2] - eye[2])
        z_ = max(.3, dot(d_, fw))
        return (W / 2 + 560 * dot(d_, rt) / z_, H * .5 - 560 * dot(d_, upv) / z_, z_)

    hy = int(P((eye[0] + fw[0] / hl * 900, 0, eye[2] + fw[2] / hl * 900))[1])
    screen.fill((120, 175, 235))
    screen.blit(sky, (0, hy - HOR))
    off_ = int(az / math.tau * W * 2) % (W * 2)
    for img, y in ((far_m, hy - 200), (near_m, hy - 180)):
        screen.blit(img, (-off_, y))
        screen.blit(img, (W * 2 - off_, y))
    screen.fill((86, 146, 50), (0, hy, W, H - hy))
    disc = [P((7 * math.cos(k * .314), 0, 7 * math.sin(k * .314)))[:2] for k in range(20)]
    pygame.draw.polygon(screen, (148, 108, 70), disc)
    pygame.draw.polygon(screen, (84, 60, 38), [P((1.7 * math.cos(k * .524), 0, 2.6 * math.sin(k * .524)))[:2] for k in range(12)])
    around = []
    for k in range(18):
        r = 15 + k * 7 % 6
        q = P((r * math.sin(k * .349), 0, r * math.cos(k * .349)))
        d_ = (r * math.sin(k * .349) - eye[0], -eye[1], r * math.cos(k * .349) - eye[2])
        if dot(d_, fw) > 3:
            around.append((q[2], q[0], q[1], k))
    for z_, sx_, sy_, k in sorted(around, reverse=True):
        ow = min(400, int(560 * (2.6 + k % 3 * .5) / z_))
        pic = sprite(leaf if k % 3 == 0 else tree, max(8, ow), .12)
        screen.blit(pic, (sx_ - pic.get_width() / 2, sy_ - pic.get_height() * .95))

    def poly_(pts, col):
        pygame.draw.polygon(screen, col, [P(p)[:2] for p in pts])

    def lit(f):
        n = f[1]
        k = .62 + .5 * max(0, -.4 * n[0] + .8 * n[1] - .45 * n[2])
        return tuple(min(255, int(c * k)) for c in f[2])

    def wheel(sx_, wz):
        a_ = [i * math.pi / 8 for i in range(16)]
        inner, outer = sx_ * .9, sx_ * 1.34

        def ring(x_, r):
            return [(x_, .6 + r * math.sin(a), wz + r * math.cos(a)) for a in a_]

        i_, o_ = ring(inner, .62), ring(outer, .62)
        mid = (sx_ * 1.12, .6, wz)
        for k in range(16):
            q = [i_[k - 1], o_[k - 1], o_[k], i_[k]]
            nq = normal(q)
            if dot(nq, sub(q[0], mid)) < 0:
                nq = (-nq[0], -nq[1], -nq[2])
            if dot(nq, sub(eye, q[0])) > 0:
                poly_(q, (44, 44, 48) if k % 2 else (20, 20, 22))
        if (eye[0] - outer) * sx_ > 0:
            poly_(o_, (26, 26, 29))
            poly_(ring(outer * 1.003, .38), (185, 190, 200))
            poly_(ring(outer * 1.005, .3), (50, 52, 60))
            for k in range(5):
                b = k * math.tau / 5
                poly_(
                    [(outer * 1.008, .6 + r * math.sin(b + da), wz + r * math.cos(b + da)) for r, da in ((.06, -1), (.33, -.14), (.33, .14), (.06, 1))],
                    (200, 205, 214),
                )
            poly_(ring(outer * 1.012, .09), (90, 94, 104))
        elif (eye[0] - inner) * sx_ < 0:
            poly_(i_, (22, 22, 25))

    near = [s_ for s_ in (-1, 1) if eye[0] * s_ > .98]
    order_z = (-1.35, 1.35) if eye[2] > 0 else (1.35, -1.35)
    for s_ in (-1, 1):
        if s_ not in near:
            for wz in order_z:
                wheel(s_, wz)
    visible = []
    order(BODY, eye, visible)
    for f in visible:
        poly_(f[0], lit(f))
    for s_ in near:
        for wz in order_z:
            wheel(s_, wz)
    hint = text(font, "Barmağınla fırlat", (255, 255, 255), (30, 34, 40))
    screen.blit(hint, hint.get_rect(center=(W // 2, 34)))
    pygame.draw.rect(screen, (40, 150, 70), back_btn, border_radius=18)
    pygame.draw.rect(screen, (240, 240, 240), back_btn, 3, border_radius=18)
    lab = text(bigfont, "DAVAM ET", (255, 255, 255))
    screen.blit(lab, lab.get_rect(center=back_btn.center))
    pygame.display.flip()


gc.collect()
gc.disable()
running = True
state, wait = "menu", 0.0
show_menu()
while running:
    dt = min(clock.tick(45) / 1000, .05)
    t += dt
    for e in pygame.event.get():
        if orbit_event(e):
            continue
        if e.type == pygame.QUIT or (e.type == pygame.KEYDOWN and e.key == pygame.K_AC_BACK):
            running = False
        elif e.type in (pygame.FINGERDOWN, pygame.FINGERMOTION):
            touch_active = True
            fingers[e.finger_id] = (e.x * W, e.y * H)
            if e.type == pygame.FINGERDOWN and cam_btn.collidepoint(fingers[e.finger_id]):
                view = 1 - view
            if e.type == pygame.FINGERDOWN and state == "play":
                shift(fingers[e.finger_id])
        elif e.type == pygame.FINGERUP:
            fingers.pop(e.finger_id, None)
        elif e.type == pygame.MOUSEBUTTONDOWN and not touch_active and not getattr(e, "touch", False):
            fingers["m"] = e.pos
            if cam_btn.collidepoint(e.pos):
                view = 1 - view
            if state == "play":
                shift(e.pos)
        elif e.type == pygame.MOUSEBUTTONUP and not touch_active:
            fingers.pop("m", None)
    if orbit:
        draw_orbit()
        continue
    if state != "play":
        wait -= dt
        tapped = list(fingers.values())
        fingers = {}
        for p in tapped:
            if wait > 0:
                break
            if B1.collidepoint(p):
                reset()
                state = "play"
                break
            if B2.collidepoint(p):
                if state == "menu":
                    running = False
                else:
                    state, wait = "menu", .4
                    reset()
                    show_menu()
                break
        pygame.event.pump()
        continue
    keys = pressed(fingers)
    steer = ("right" in keys) - ("left" in keys)

    # ---------- Fizika ----------
    pc = pos + 2
    roads = roads_at(pc)
    centre, kind = min(roads, key=lambda r: abs(x - r[0]))
    offroad = abs(x - centre) > HALF * 1.05
    grip, drag, top = SURF[kind][5:8]
    if offroad:
        grip, drag, top = 3.0, .7, 13
    pull = min(1, .4 + grip / 6)
    if gear > 0:
        limit = GEARS[gear][0] * top / 27
        if speed > limit + .5:
            speed -= 12 * dt
        elif "gas" in keys:
            speed = min(limit, speed + GEARS[gear][1] * pull * dt)
    elif gear < 0 and "gas" in keys:
        speed -= 8 * dt * max(0, 1 + speed / 5) * pull
    if "brake" in keys:
        step = min(18, grip * 4) * dt
        speed = max(0, speed - step) if speed > 0 else min(0, speed + step)
    if not (gear > 0 and "gas" in keys):
        speed -= speed * drag * dt
    if "gas" not in keys and "brake" not in keys and abs(speed) < .6:
        speed = 0
    speed = max(-5, speed)
    psi += steer * 1.25 * dt * max(-1, min(1, speed / 6))
    turn = bend(int(pc)) * speed * dt
    psi -= turn
    vpsi -= turn
    camyaw -= turn
    psi = max(-1.0, min(1.0, psi))
    vpsi += (psi - vpsi) * min(1, grip * dt)
    x += math.sin(vpsi) * speed * dt
    x = max(-14, min(14, x))
    camyaw += (psi * .8 - camyaw) * min(1, dt * 3.5)
    angle += (steer * 88 - angle) * min(1, dt * (3 + abs(speed) * .25))
    old = pos
    pos = max(0, pos + speed * math.cos(vpsi) * dt)
    pc = pos + 2

    if pc >= fork["f"] + 22:
        side = 1 if x > 0 else -1
        slope = side * K * min(30, pc - fork["f"])
        x -= off(pc, side)
        psi -= slope
        vpsi -= slope
        camyaw -= slope
        sections.append((fork["f"], fork[side]))
        turns.append((fork["f"], side))
        del turns[:-3], sections[:-4]
        fork = new_fork(fork["f"] + random.randint(190, 320), fork[side])

    for i in range(int(old + 2) + 1, int(pc) + 1):
        for _, u, wide in trees_at(i):
            if abs(x - u) < .55:
                state = "over"
        r = rock(i)
        if r is not None and any(abs(x - c - r * HALF) < .45 for c, _k in roads_at(i)):
            speed, shake = speed * .4, 13
    if speed < 0 and any(abs(x - u) < .55 for _, u, _w in trees_at(int(pc))):
        state = "over"
    coin_flash -= dt
    for i in range(int(old + 2) + 1, int(pc) + 1):
        u = coin(i)
        if u is not None and i not in taken and any(abs(x - c - u * HALF) < .75 for c, _k in roads_at(i)):
            taken.add(i)
            coins += 1
            coin_flash = .9
            save_coins()
    wet = False
    if kind == "palciq" and not offroad:
        p = puddle(int(pc))
        wet = p is not None and abs(x - centre - p * HALF) < .75 and abs(speed) > 2
        if wet:
            speed -= speed * 1.2 * dt
    crash -= dt
    accel = (speed - old_speed) / max(dt, .001)
    old_speed = speed
    if gear != old_gear:
        sus_v -= 70
        old_gear, shift_flash = gear, 1.2
    shift_flash -= dt
    sus_v += (140 * (max(-8, min(8, accel * .8)) - sus) - 11 * sus_v) * dt
    sus = max(-9, min(9, sus + sus_v * dt))
    off_dist = off_dist + abs(speed) * dt if offroad else 0.0
    if off_dist > OFF_LIMIT:
        state = "over"
    spin_phase += max(-9, min(9, speed * .32)) * dt
    if speed > 2 and not offroad:
        if kind != tire_kind:
            tire_mud -= dt * 1.5
            if tire_mud <= 0:
                tire_kind, tire_mud = kind, 0.0
        else:
            tire_mud = min(1, tire_mud + dt * (.5 if kind == "palciq" else .3))
    else:
        tire_mud = max(0, tire_mud - dt * speed / 90)
    shake = max(0, shake - 30 * dt)
    rough = {"cinqil": .2, "palciq": .08, "torpaq": .07, "qum": .03}[kind] + (.22 if offroad else 0)
    bounce = math.sin(t * 31) * abs(speed) * rough + random.uniform(-shake, shake)

    # ---------- Cekilis ----------
    screen.set_clip((0, 0, W, H - 138) if view == 1 else None)
    pan = camyaw * 600
    screen.blit(sky, (0, 0))
    for k in range(4):
        screen.blit(cloud, ((k * W / 3 + t * (6 + k * 2) - pan * .3) % (W + 240) - 220, 20 + (k % 3) * 40))
    for img, factor, y in ((far_m, .5, HOR - 165), (near_m, .9, HOR - 140)):
        ox = int(pan * factor) % (W * 2)
        screen.blit(img, (-ox, y))
        screen.blit(img, (W * 2 - ox, y))

    base = int(pos)
    frac = pos - base
    camy = hill(base) + (hill(base + 1) - hill(base)) * frac
    pts = []
    rx, dx = 0.0, -bend(base) * frac
    for n in range(DRAW + 1):
        z = max(.6, n + 1 - frac)
        sc = F / z
        pts.append((W / 2 + sc * (rx - x - camyaw * (z - 2)), HOR + sc * (CAMH + camy - hill(base + n + 1)), sc))
        rx += dx
        dx += bend(base + n)
    pts.insert(0, (pts[0][0], H + 250, F / .4))
    gap = int(pts[-2][1]) - (HOR + 58)
    screen.fill((112, 148, 105), (0, HOR + 58, W, max(0, gap) + 1))

    detail = 22 if clock.get_fps() > 36 else 11
    for n in range(DRAW - 1, -1, -1):
        x1, y1, s1 = pts[n]
        x2, y2, s2 = pts[n + 1]
        i = base + n
        band = (i // 2) % 2
        top_, bot = int(min(y1, y2)), int(max(y1, y2)) + 1
        screen.fill(GRASS[n][band], (0, top_, W, bot - top_))
        near_r, far_r = roads_at(i), roads_at(i + 1)
        if len(near_r) < len(far_r):
            near_r = near_r * 2
        lines = [(x1 + a[0] * s1, x2 + b[0] * s2, b[1], a[0], b[0]) for a, b in zip(near_r, far_r)]

        def quad(l, a, b, color):
            pygame.draw.polygon(screen, color, [(l[0] + a * s1, y1), (l[0] + b * s1, y1), (l[1] + b * s2, y2), (l[1] + a * s2, y2)])

        for l in lines:
            quad(l, -HALF - .3, HALF + .3, SPAL[l[2]][n][band][2])
        for l in lines:
            col, rut, edge, stone, dark = SPAL[l[2]][n][band]
            quad(l, -HALF, HALF, col)
            for s_ in ((-.68, .68) if n < 34 else ()):
                quad(l, s_ - .22, s_ + .22, rut)
            if n < detail:
                for u, v, size in grit(i):
                    gx, gy = l[1] + u * HALF * s2, y2 + (y1 - y2) * v
                    if -30 < gx < W + 30:
                        rad = max(1, int(s2 * .028 * size))
                        if l[2] == "cinqil":
                            pygame.draw.circle(screen, dark, (int(gx), int(gy + 1)), rad)
                            pygame.draw.circle(screen, stone, (int(gx), int(gy)), max(1, rad - 1))
                        elif l[2] == "qum":
                            pygame.draw.line(screen, stone, (gx - rad * 5, gy), (gx + rad * 5, gy - rad), max(1, rad // 2))
                        elif l[2] == "torpaq":
                            pygame.draw.lines(screen, dark, False, [(gx, gy), (gx + rad * 3, gy - rad), (gx + rad * 4, gy + rad)], 1)
                        else:
                            pygame.draw.ellipse(screen, stone if size > 1.2 else dark, (gx, gy, rad * 4, rad * 2))
            p = puddle(i)
            if p is not None and l[2] == "palciq":
                pw, ph = 1.1 * s2, max(2, (y1 - y2) * 1.3)
                rc = pygame.Rect(l[1] + p * HALF * s2 - pw / 2, y2, pw, ph)
                pygame.draw.ellipse(screen, rut, rc.inflate(pw * .15, ph * .3))
                pygame.draw.ellipse(screen, mix((108, 128, 140), HAZE, (n / DRAW) ** 1.6), rc)
                pygame.draw.ellipse(screen, mix((170, 204, 226), HAZE, (n / DRAW) ** 1.6), rc.inflate(-pw * .45, -ph * .6))
        fog = (n / DRAW) ** 1.6
        centres = [b[0] for b in far_r]
        objs = trees_at(i)
        r = rock(i)
        if r is not None:
            objs += [(rockimg, c + r * HALF, .7) for c in centres]
        u = coin(i)
        if u is not None and i not in taken:
            objs += [(COIN_FRAMES[int(t * 9) % 6], c + u * HALF, .55) for c in centres]
        if i == fork["f"] - 25:
            objs += [(signs[-1], -2.3, 1.3), (signs[1], 2.3, 1.3)]
        for img, u, wide in objs:
            ow = int(wide * s2)
            cx = x2 + u * s2
            if 5 < ow < W and -ow / 2 < cx < W + ow / 2:
                pic = sprite(img, ow, fog + max(0, n - DRAW + 12) / 12 * max(0, 1.34 - fog))
                screen.blit(pic, (cx - pic.get_width() / 2, y2 - pic.get_height() * .95))

    # ---------- Masin ve hissecikler ----------
    if speed > 14:
        speed_lines(speed)
    turn_img = steer if abs(speed) > 3 else 0
    cx, cy = W / 2 + turn_img * 14, H - 125 + bounce
    if view == 0:
        body = cars[turn_img]
        screen.blit(soft_shadow, (cx - 150, H - 125 + 62))
        screen.blit(body, body.get_rect(center=(cx, cy + sus)))
        draw_wheels(cx, cy, turn_img)
    if abs(speed) > 1.5:
        for side in (-1, 1):
            wx = cx + side * 104 if view == 0 else W / 2 + side * W * .28
            wy = cy + 84 if view == 0 else H - 160
            color = (196, 216, 226) if wet else SURF[kind][8] if not offroad else (96, 140, 60)
            for _ in range(5 if wet else 1):
                if wet or random.random() < abs(speed) / 22:
                    size = random.randint(2, 4) if wet or kind in ("cinqil", "palciq") else random.randint(5, 9)
                    parts.append([wx, wy, side * random.uniform(20, 200), -random.uniform(50, 260), random.uniform(.3, .6), color, size])
            if wet and view == 1 and random.random() < .3:
                drops.append([W / 2 + side * random.uniform(60, W * .38), random.uniform(90, H - 200), 1.4, random.randint(2, 6)])
    for p in parts:
        p[0] += p[2] * dt
        p[1] += p[3] * dt
        p[3] += 650 * dt
        p[4] -= dt
        pygame.draw.circle(screen, p[5], (int(p[0]), int(p[1])), max(1, int(p[6] * min(1, p[4] * 3))))
    parts = [p for p in parts if p[4] > 0][-90:]
    if view == 1:
        for d in drops:
            d[2] -= dt
            d[1] += 25 * dt
            pygame.draw.circle(screen, (180, 205, 220), (int(d[0]), int(d[1])), d[3], 1)
        drops = [d for d in drops if d[2] > 0][-30:]
        screen.set_clip(None)
        draw_cockpit(angle, abs(speed), bounce)

    # ---------- Yazilar ----------
    screen.blit(text(bigfont, "%d m" % int(pos * 3), (255, 255, 255), (30, 34, 40)), (20, 18))
    screen.blit(text(font, "%d km/s   %s" % (int(abs(speed) * 4), "Otluq" if offroad else SURF[kind][0]), (255, 255, 255)), (20, 68))
    screen.blit(text(font, "FPS %d" % clock.get_fps(), (255, 255, 255)), (20, 96))
    if 0 < fork["f"] - pc < 60:
        hint = text(font, "SOL: %s     |     SAĞ: %s" % (SURF[fork[-1]][0], SURF[fork[1]][0]), (255, 225, 90), (25, 25, 28))
        screen.blit(hint, hint.get_rect(center=(W // 2, 135)))
    if crash > 0:
        msg = text(bigfont, "TOQQUŞMA!", (255, 80, 60), (25, 25, 28))
        screen.blit(msg, msg.get_rect(center=(W // 2, 180)))
    if off_dist > 0 and state == "play":
        warn = text(bigfont, "YOLA QAYIT!", (255, 220, 60), (150, 30, 25))
        screen.blit(warn, warn.get_rect(center=(W // 2, 230)))
    if coin_flash > 0:
        plus = text(bigfont, "+1 coin", (255, 215, 40), (30, 34, 40))
        screen.blit(plus, plus.get_rect(center=(W // 2, 280)))
    draw_buttons(keys)
    draw_gears()
    if shift_flash > 0 and gear > 0:
        tip = text(font, "Skors %d: %d km/s-a qeder" % (gear, int(GEARS[gear][0] * top / 27 * 4)), (255, 230, 100), (25, 25, 28))
        screen.blit(tip, (300, H - 205))
    pygame.draw.rect(screen, (22, 26, 34), cam_btn, border_radius=14)
    pygame.draw.rect(screen, (230, 232, 236), cam_btn, 3, border_radius=14)
    label = text(font, "KAMERA", (255, 255, 255))
    screen.blit(label, label.get_rect(center=cam_btn.center))
    if state == "over":
        veil = pygame.Surface((W, H), pygame.SRCALPHA)
        veil.fill((0, 0, 0, 140))
        screen.blit(veil, (0, 0))
        panel("GAME OVER", (240, 60, 50), "RESTART", "MAIN MENU")
        fingers, wait = {}, .6
    else:
        pygame.display.flip()

pygame.quit()
sys.exit(0)
