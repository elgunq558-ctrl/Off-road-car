import os, math, random, gc
from collections import OrderedDict
from functools import lru_cache
os.environ["SDL_IOS_ORIENTATIONS"] = "LandscapeLeft LandscapeRight"  # Android-de de isleyir
import pygame

pygame.init()
info = pygame.display.Info()
big, small = max(info.current_w, info.current_h), min(info.current_w, info.current_h)
H = 480
W = max(720, int(H * big / small))
screen = pygame.display.set_mode((W, H), pygame.FULLSCREEN | pygame.SCALED)
clock = pygame.time.Clock()
font = pygame.font.Font(None, 34)
bigfont = pygame.font.Font(None, 64)

HOR = int(H * 0.42)      # ufuq
F = H * 0.9              # kamera fokusu
CAMH = 1.15
RW = 1.6                 # yolun yari eni
DRAW = 52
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
        pygame.draw.line(s, mix((45, 120, 215), (190, 225, 250), min(1, y / HOR)), (0, y), (W, y))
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
            pygame.draw.polygon(s, (240, 245, 250), [(x, y), (x - 18, y + 20), (x - 5, y + 15), (x + 4, y + 24), (x + 18, y + 19)])
    return s


def make_tree():  # sam agaci
    s = pygame.Surface((200, 320), pygame.SRCALPHA)
    pygame.draw.ellipse(s, (20, 30, 10, 110), (35, 292, 150, 26))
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


def make_leaf_tree():  # enliyarpaq agac
    s = pygame.Surface((240, 300), pygame.SRCALPHA)
    pygame.draw.ellipse(s, (20, 30, 10, 110), (50, 272, 170, 26))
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
    pygame.draw.ellipse(s, (40, 26, 16, 150), (0, 45, 100, 25))
    pygame.draw.polygon(s, (105, 100, 94), [(8, 58), (18, 24), (46, 6), (78, 18), (94, 56), (55, 66)])
    pygame.draw.polygon(s, (160, 155, 145), [(18, 24), (46, 6), (78, 18), (50, 30)])
    return s


def make_car():
    s = pygame.Surface((300, 230), pygame.SRCALPHA)
    R = pygame.draw.rect
    pygame.draw.ellipse(s, (0, 0, 0, 90), (15, 190, 270, 38))
    for x in (22, 218):  # tekerler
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
    pygame.draw.circle(s, (25, 25, 25), (150, 122), 40)  # ehtiyat teker
    pygame.draw.circle(s, (170, 175, 180), (150, 122), 18)
    pygame.draw.circle(s, (80, 85, 90), (150, 122), 7)
    R(s, (45, 45, 48), (50, 172, 200, 14), border_radius=6)
    R(s, (30, 30, 30), (80, 20, 140, 8))
    for x in (90, 130, 170, 210):
        pygame.draw.circle(s, (255, 235, 140), (x, 17), 8)
    for _ in range(260):  # palciq lekeleri
        x, y = random.randint(30, 270), random.randint(140, 200)
        if s.get_at((x, y)).a > 200:
            pygame.draw.circle(s, random.choice([(105, 72, 42), (80, 54, 32)]), (x, y), random.randint(1, 4))
    return s


sky, cloud = make_sky(), make_cloud()
far_m = make_mountains(100, 55, (112, 145, 180), True)
near_m = make_mountains(55, 25, (62, 115, 82), False)
tree, leaf, rockimg = make_tree().convert_alpha(), make_leaf_tree().convert_alpha(), make_rock().convert_alpha()
car = make_car()
car = pygame.transform.smoothscale(car, (270, 207)).convert_alpha()
cars = {d: pygame.transform.rotate(car, -d * 4) for d in (-1, 0, 1)}
sky = sky.convert()
cloud = cloud.convert_alpha()


def fast(img):
    out = pygame.Surface(img.get_size()).convert()
    out.fill((255, 0, 255))
    out.blit(img, (0, 0))
    out.set_colorkey((255, 0, 255), pygame.RLEACCEL)
    return out


far_m, near_m = fast(far_m), fast(near_m)

cache, cache_px = OrderedDict(), 0


def sprite(img, width, fog):
    global cache_px
    width = int(1.12 ** round(math.log(width, 1.12)))
    level = int(fog * 6)
    key = (id(img), width, level)
    pic = cache.get(key)
    if pic is not None:
        cache.move_to_end(key)
        return pic
    pic = pygame.transform.scale(img, (width, max(1, width * img.get_height() // img.get_width())))
    if level:
        f = level / 8
        k = int(255 * (1 - f))
        pic.fill((k, k, k), special_flags=pygame.BLEND_RGB_MULT)
        pic.fill(tuple(int(c * f) for c in HAZE), special_flags=pygame.BLEND_RGB_ADD)
    cache[key] = pic
    cache_px += pic.get_width() * pic.get_height()
    while cache_px > 9000000 and len(cache) > 1:
        old = cache.popitem(last=False)[1]
        cache_px -= old.get_width() * old.get_height()
    return pic


@lru_cache(maxsize=512)
def trees(i):
    out = []
    if i % 3 == 0:
        for side in (-1, 1):
            r = random.Random(i * 31 + side)
            out.append((r.choice((0, 1)), side * r.uniform(1.35, 4.2), r.uniform(1.7, 2.8)))
    return tuple(out)

@lru_cache(maxsize=512)
def decor(i):
    r = random.Random(i)
    return tuple(r.uniform(-1.7, 1.7) for _ in range(5))


def palette(n, band):
    fog = (n / DRAW) ** 1.6
    base_colors = ((78, 138, 46) if band else (90, 152, 52), (112, 76, 45) if band else (103, 69, 40),
                   (138, 108, 66), (70, 45, 27), (92, 64, 42), (140, 100, 62), (150, 185, 70),
                   (66, 46, 30), (108, 128, 140), (168, 200, 222))
    return fog, tuple(mix(c, HAZE, fog) for c in base_colors)


PAL = [(palette(n, 0), palette(n, 1)) for n in range(DRAW)]


@lru_cache(maxsize=256)
def text(f, value, color, back=None):
    args = (value, True, color) if back is None else (value, True, color, back)
    return f.render(*args).convert_alpha()


dial = pygame.Surface((122, 122), pygame.SRCALPHA)
pygame.draw.circle(dial, (18, 20, 25), (61, 61), 60)
pygame.draw.circle(dial, (220, 225, 230), (61, 61), 60, 4)
for k in range(11):
    a = math.radians(150 + k * 24)
    pygame.draw.line(dial, (255, 255, 255), (61 + 45 * math.cos(a), 61 + 45 * math.sin(a)), (61 + 54 * math.cos(a), 61 + 54 * math.sin(a)), 2)
dial = dial.convert_alpha()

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
    for rect, name, text in ((brake_btn, "brake", "TORMOZ"), (gas_btn, "gas", "QAZ")):
        down = name in keys
        r = rect.move(0, 7 if down else 0)
        pygame.draw.rect(ui, (0, 0, 0, 110), r.move(6, 8), border_radius=18)
        pygame.draw.rect(ui, (120, 125, 132, 235) if down else (178, 184, 192, 235), r, border_radius=18)
        pygame.draw.rect(ui, (235, 238, 242), r, 4, border_radius=18)
        for y in range(r.top + 16, r.bottom - 30, 20):
            pygame.draw.rect(ui, (45, 47, 52), (r.left + 14, y, r.width - 28, 10), border_radius=5)
        t = font.render(text, True, (60, 220, 90) if name == "gas" else (255, 80, 70), (25, 25, 28))
        ui.blit(t, t.get_rect(center=(r.centerx, r.bottom - 17)))
    return ui


ui_cache = {}


def draw_buttons(keys):
    areas = (left_btn.inflate(8, 8), right_btn.inflate(8, 8), brake_btn.inflate(16, 24), gas_btn.inflate(16, 24))
    for name, area in zip(("left", "right", "brake", "gas"), areas):
        key = (name, name in keys)
        if key not in ui_cache:
            ui_cache[key] = make_ui({name} if name in keys else set()).subsurface(area.clip(screen.get_rect())).copy()
        screen.blit(ui_cache[key], area.clip(screen.get_rect()))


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


# Duymelerin butun hallari ve tez-tez lazim olan agaclar evvelceden hazirlanir
for down in (set(), {"left", "right", "gas", "brake"}):
    draw_buttons(down)

screen.fill((20, 30, 25))
screen.blit(bigfont.render("Yüklənir...", True, (255, 255, 255)), (W // 2 - 90, H // 2 - 20))
pygame.display.flip()
for n in range(DRAW - 1, -1, -1):
    pygame.event.pump()
    for img, wide in ((tree, 1.8), (tree, 2.6), (leaf, 1.8), (leaf, 2.6), (rockimg, 0.6)):
        ow = int(wide * F / (n + 0.5))
        if 5 < ow < 320:
            sprite(img, ow, (n / DRAW) ** 1.6)

# ---------- Icerden gorunus (bir defe cekilir) ----------
cam_btn = pygame.Rect(W - 160, 12, 145, 50)
CX, CY, WR = W // 2, H - 38, 132  # sukanin merkezi ve radiusu


def make_cabin():
    s = pygame.Surface((W, H), pygame.SRCALPHA)
    D, P, L = pygame.draw, pygame.draw.polygon, pygame.draw.line
    top = H - 150
    # kapot: parlaq boya
    hood = [(W * .24, top + 4), (W * .37, top - 42), (W * .63, top - 42), (W * .76, top + 4)]
    P(s, (150, 24, 20), hood)
    P(s, (196, 40, 30), [(W * .33, top + 4), (W * .42, top - 42), (W * .58, top - 42), (W * .67, top + 4)])
    L(s, (255, 130, 110), (W * .40, top - 34), (W * .34, top - 4), 4)
    L(s, (100, 14, 12), (W * .5, top - 42), (W * .5, top), 3)
    # panel: yumsaq kolgeli deri
    for y in range(top, H):
        k = (y - top) / (H - top)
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
    # havalandirma
    for vx in (int(W * .17), int(W * .83)):
        D.circle(s, (150, 154, 162), (vx, top + 50), 30)
        D.circle(s, (12, 12, 14), (vx, top + 50), 25)
        for k in (-12, 0, 12):
            L(s, (80, 82, 90), (vx - 20, top + 50 + k), (vx + 20, top + 50 + k), 4)
    # cihaz bloku
    D.ellipse(s, (8, 8, 10), (CX - 120, top + 8, 240, 135))
    D.circle(s, (170, 175, 184), (CX, H - 92), 50, 3)
    D.circle(s, (14, 16, 22), (CX, H - 92), 47)
    for k in range(11):
        a = math.radians(150 + k * 24)
        L(s, (235, 240, 245), (CX + 36 * math.cos(a), H - 92 + 36 * math.sin(a)), (CX + 44 * math.cos(a), H - 92 + 44 * math.sin(a)), 2)
    # dam ve yan direkler
    P(s, (22, 22, 25), [(0, 0), (W, 0), (W - 100, 14), (100, 14)])
    for flip in (False, True):
        X = (lambda x: W - x) if flip else (lambda x: x)
        P(s, (20, 20, 23), [(X(0), 0), (X(105), 0), (X(38), top + 2), (X(0), top + 2)])
        P(s, (44, 45, 50), [(X(82), 0), (X(105), 0), (X(38), top + 2), (X(24), top + 2)])
        L(s, (120, 124, 134), (X(105), 0), (X(38), top), 2)
    # arxa guzgu
    D.rect(s, (16, 16, 18), (CX - 82, 6, 164, 48), border_radius=14)
    D.rect(s, (120, 170, 215), (CX - 74, 12, 148, 36), border_radius=10)
    P(s, (72, 122, 62), [(CX - 72, 34), (CX - 20, 27), (CX + 30, 33), (CX + 72, 28), (CX + 72, 46), (CX - 72, 46)])
    P(s, (112, 80, 50), [(CX - 4, 30), (CX + 4, 30), (CX + 24, 46), (CX - 24, 46)])
    return s.convert_alpha()


def make_wheel_art():
    n = (WR + 20) * 4  # 2 qat boyuk cekilir, kicildilende kenarlar hamar olur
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
    for k in range(72):  # tikis
        a = k * math.tau / 72
        pygame.draw.line(s, (170, 130, 84), (c[0] + (r - 15) * math.cos(a), c[1] + (r - 15) * math.sin(a)),
                         (c[0] + (r - 15) * math.cos(a + .045), c[1] + (r - 15) * math.sin(a + .045)), 3)
    pygame.draw.line(s, (220, 40, 30), (c[0], c[1] - r - 16), (c[0], c[1] - r + 16), 12)  # ust nisan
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
    for k in range(4):  # sukani tutan barmaqlar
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
    a = math.radians(150 + min(speed / 26, 1) * 240)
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
        ex, ey = (hx + sx) / 2 + side * 38, (hy + sy) / 2 + 22  # dirsek
        mx, my = (hx + ex) / 2, (hy + ey) / 2
        for p0, p1, w0, w1, col in (((sx, sy), (ex, ey), 38, 29, (38, 58, 88)), ((ex, ey), (mx, my), 29, 21, (46, 70, 104)),
                                    ((mx, my), (hx, hy), 18, 12, (206, 148, 110))):
            vx, vy = p1[0] - p0[0], p1[1] - p0[1]
            ln = math.hypot(vx, vy) or 1
            nx, ny = -vy / ln, vx / ln
            pygame.draw.polygon(screen, col, [(p0[0] + nx * w0, p0[1] + ny * w0), (p1[0] + nx * w1, p1[1] + ny * w1),
                                              (p1[0] - nx * w1, p1[1] - ny * w1), (p0[0] - nx * w0, p0[1] - ny * w0)])
            pygame.draw.circle(screen, col, (int(p1[0]), int(p1[1])), w1)
        h = rotated(side, hands[side], deg, 1)
        screen.blit(h, h.get_rect(center=(hx, hy)))


for deg in range(-90, 91, 3):  # donus sekilleri evvelceden hazirlanir
    rotated(0, wheel_art, deg, .5)
    rotated(-1, hands[-1], deg, 1)
    rotated(1, hands[1], deg, 1)

# ---------- Oyun ----------
pos, speed, px, bg, shake, t = 0.0, 0.0, 0.0, 0.0, 0.0, 0.0
fingers, mud, hit = {}, [], set()
view, angle, drops = 0, 0.0, []  # 0 arxadan, 1 icerden
water, wet_time = [], {-1: 0.0, 1: 0.0}  # su damcilari, her teker ayrica
running = True
last_seg, crash = 0, 0.0
gc.collect()
gc.disable()  # gozlenilmez fasilelerin qarsisini alir

while running:
    dt = min(clock.tick(45) / 1000, 0.05)
    t += dt
    for e in pygame.event.get():
        if e.type == pygame.QUIT or (e.type == pygame.KEYDOWN and e.key in (pygame.K_ESCAPE, pygame.K_AC_BACK)):
            running = False
        elif e.type in (pygame.FINGERDOWN, pygame.FINGERMOTION):
            fingers[e.finger_id] = (e.x * W, e.y * H)
            if e.type == pygame.FINGERDOWN and cam_btn.collidepoint(fingers[e.finger_id]):
                view = 1 - view
        elif e.type == pygame.FINGERUP:
            fingers.pop(e.finger_id, None)
        elif e.type == pygame.MOUSEBUTTONDOWN and not getattr(e, "touch", False):
            fingers["m"] = e.pos
            if cam_btn.collidepoint(e.pos):
                view = 1 - view
        elif e.type == pygame.MOUSEBUTTONUP:
            fingers.pop("m", None)
    keys = pressed(fingers)

    base = int(pos)
    frac = pos - base
    if "gas" in keys:
        speed += 9 * dt * (1 - speed / 26)
    else:
        speed -= 3 * dt
    if "brake" in keys:
        speed -= 18 * dt
    if abs(px) > 1:  # yoldan kenar
        speed -= speed * 0.9 * dt
        shake = max(shake, speed * 0.25)
    steer = ("right" in keys) - ("left" in keys)
    grip = min(1, speed / 6)
    angle += (steer * 88 - angle) * min(1, dt * (3 + speed * 0.25))
    px += steer * 1.5 * grip * dt
    px -= curve(base + 2) * speed * speed * 0.12 * dt
    px = max(-2.4, min(2.4, px))

    car_seg = base + 2
    p = puddle(car_seg)
    if p is not None and abs(px - p) < 0.35 and speed > 2:
        speed -= speed * 1.4 * dt
    for side in (-1, 1):  # hansi teker suya girib
        wet_time[side] -= dt
        if p is not None and speed > 2 and abs(px + side * 0.27 - p) < 0.32:
            wet_time[side] = 0.22
    r = rock(car_seg)
    if r is not None and car_seg not in hit and abs(px - r) < 0.3:
        hit.add(car_seg)
        speed *= 0.35
        shake = 14
    speed = max(0, speed)
    pos += speed * dt
    seg = int(pos + 0.9)  # masinin oldugu yer
    for i in range(last_seg + 1, seg + 1):
        for _, u, wide in trees(i):
            if abs(px - u) < 0.36:
                speed, shake, crash = 0, 18, 1.3
                px = u - math.copysign(0.55, u)
    last_seg = max(last_seg, seg)
    crash -= dt
    bg += curve(base) * speed * dt * 900
    shake = max(0, shake - 30 * dt)

    screen.set_clip((0, 0, W, H - 138) if view == 1 else None)

    # Sema ve daglar
    screen.blit(sky, (0, 0))
    for k in range(4):
        screen.blit(cloud, ((k * W / 3 + t * (6 + k * 2) - bg * 0.1) % (W + 240) - 220, 20 + (k % 3) * 40))
    for img, factor, y in ((far_m, 0.3, HOR - 165), (near_m, 0.6, HOR - 140)):
        ox = int(bg * factor) % (W * 2)
        screen.blit(img, (-ox, y))
        screen.blit(img, (W * 2 - ox, y))

    # Yol noqteleri
    camy = hill(base) + (hill(base + 1) - hill(base)) * frac
    pts = []
    x, dx = 0.0, -curve(base) * frac
    for n in range(DRAW):
        z = max(0.6, n + 1 - frac)
        sc = F / z
        sx = W / 2 + sc * (x - px * RW)
        sy = HOR + sc * (CAMH + camy - hill(base + n + 1))
        pts.append((sx, sy, sc))
        x += dx
        dx += curve(base + n)
    pts.insert(0, (W / 2 - px * RW * F / 0.4, H + 250, F / 0.4))

    gap = int(pts[-1][1]) - (HOR + 58)
    if gap >= 0:
        screen.fill((112, 148, 105), (0, HOR + 58, W, gap + 1))

    # Uzaqdan yaxina ciz
    for n in range(DRAW - 1, -1, -1):
        x1, y1, s1 = pts[n]
        x2, y2, s2 = pts[n + 1]
        i = base + n
        fog, (grass, dirt, edge, rut, rut2, clod, blade, p_dark, p_water, p_light) = PAL[n][(i // 2) % 2]
        top, bot = int(min(y1, y2)), int(max(y1, y2)) + 1
        pygame.draw.rect(screen, grass, (0, top, W, bot - top))

        def quad(a, b, color):
            pygame.draw.polygon(screen, color, [(x1 + a * RW * s1, y1), (x1 + b * RW * s1, y1), (x2 + b * RW * s2, y2), (x2 + a * RW * s2, y2)])

        quad(-1.18, 1.18, edge)
        quad(-1, 1, dirt)
        wob = 0.03 * math.sin(i * 0.7)
        for side in (-0.42, 0.42):  # teker izleri
            quad(side - 0.14 + wob, side + 0.14 + wob, rut)
            if n < 40:
                quad(side - 0.03 + wob, side + 0.03 + wob, rut2)
        if n < 30:
            size = max(1, int(s2 * 0.025))
            for u in decor(i):  # palciq topalari ve ot
                cx = x2 + u * RW * s2
                if -20 < cx < W + 20:
                    if abs(u) < 1:
                        pygame.draw.circle(screen, clod, (int(cx), int(y2)), size)
                    else:
                        pygame.draw.line(screen, blade, (cx, y2), (cx + size, y2 - size * 4), max(1, size // 2))
        p = puddle(i)
        if p is not None:
            pw, ph = 0.6 * RW * s2, max(2, (y1 - y2) * 1.3)
            rc = pygame.Rect(x2 + p * RW * s2 - pw / 2, y2, pw, ph)
            pygame.draw.ellipse(screen, p_dark, rc.inflate(pw * 0.15, ph * 0.3))
            pygame.draw.ellipse(screen, p_water, rc)
            pygame.draw.ellipse(screen, p_light, rc.inflate(-pw * 0.45, -ph * 0.6))

        objs = [(leaf if kind else tree, u, wide) for kind, u, wide in trees(i)]
        if rock(i) is not None:
            objs.append((rockimg, rock(i), 0.6))
        for img, u, wide in objs:
            ow = int(wide * s2)
            cx = x2 + u * RW * s2
            if 5 < ow < W and cx + ow / 2 > 0 and cx - ow / 2 < W:
                pic = sprite(img, ow, fog)
                screen.blit(pic, (cx - pic.get_width() / 2, y2 - pic.get_height() * 0.95))

    # Masin
    bounce = math.sin(t * 28) * speed * 0.12 + random.uniform(-shake, shake)
    body = cars[steer if grip > 0.5 else 0]
    center = (W / 2 + steer * 14 * grip, H - 125 + bounce)
    if view == 0:
        screen.blit(body, body.get_rect(center=center))
        if speed > 1:
            for side in (-1, 1):
                wx = center[0] + side * 100
                for k in range(5):  # fırlanan protektor
                    y = center[1] + 20 + (k * 18 + pos * 70) % 80
                    pygame.draw.line(screen, (70, 55, 42), (wx - 24, y), (wx + 24, y - side * 6), 5)
                if random.random() < speed / 20:
                    mud.append([wx, center[1] + 85, side * random.uniform(20, 190), random.uniform(-260, -60), 0.6, (92, 62, 36)])

    for m in mud:
        m[0] += m[2] * dt
        m[1] += m[3] * dt
        m[3] += 750 * dt
        m[4] -= dt
        pygame.draw.circle(screen, m[5], (int(m[0]), int(m[1])), max(1, int(m[4] * 9)))
    mud = [m for m in mud if m[4] > 0][-90:]

    # Su sicramasi: tekerin yanindan yelpik kimi
    power = min(1, speed / 18)
    for side in (-1, 1):
        if wet_time[side] > 0:
            wx, wy = (center[0] + side * 108, center[1] + 82) if view == 0 else (W / 2 + side * W * 0.27, H - 160)
            if view == 1 and random.random() < 0.3:  # sudaki damcilar susede
                drops.append([W / 2 + side * random.uniform(60, W * 0.38), random.uniform(90, H - 200), 1.4, random.randint(2, 6)])
            for _ in range(2 + int(power * 4)):
                water.append([wx + random.uniform(-8, 8), wy + random.uniform(-8, 6),
                              side * random.uniform(40, 130 + 130 * power), -random.uniform(60, 130 + 200 * power),
                              random.uniform(0.25, 0.55), random.choice(((196, 214, 222), (160, 182, 190), (225, 238, 244), (150, 146, 128))),
                              random.randint(1, 3)])
            if view == 0:
                pygame.draw.ellipse(screen, (175, 195, 200), (wx - 30, wy - 3, 60, 12), 2)  # sudaki kopuk
    for d in water:
        d[0] += d[2] * dt
        d[1] += d[3] * dt
        d[3] += 800 * dt
        d[4] -= dt
        pygame.draw.line(screen, d[5], (d[0], d[1]), (d[0] - d[2] * 0.03, d[1] - d[3] * 0.03), d[6])
    water = [d for d in water if d[4] > 0][-120:]

    if view == 1:
        for d in drops:
            d[2] -= dt
            d[1] += 25 * dt
            pos2 = (int(d[0]), int(d[1]))
            pygame.draw.circle(screen, (150, 180, 195), pos2, d[3], 1)
            pygame.draw.circle(screen, (235, 245, 250), (pos2[0] - 1, pos2[1] - 1), max(1, d[3] // 3))
        drops = [d for d in drops if d[2] > 0][-40:]
        screen.set_clip(None)
        draw_cockpit(angle, speed, bounce)

    if view == 0:
        # Spidometr
        cx, cy = W // 2, 70
        screen.blit(dial, (cx - 61, cy - 61))
        a = math.radians(150 + min(speed / 26, 1) * 240)
        pygame.draw.line(screen, (255, 70, 50), (cx, cy), (cx + 46 * math.cos(a), cy + 46 * math.sin(a)), 4)
        label = text(font, "%d km/s" % int(speed * 4), (255, 255, 255))
        screen.blit(label, label.get_rect(center=(cx, cy + 30)))
    screen.blit(text(bigfont, "%d m" % int(pos * 3), (255, 255, 255), (30, 34, 40)), (20, 18))

    if crash > 0:
        msg = text(bigfont, "TOQQUŞMA!", (255, 80, 60), (25, 25, 28))
        screen.blit(msg, msg.get_rect(center=(W // 2, 175)))
    screen.blit(text(font, "FPS %d" % clock.get_fps(), (255, 255, 255)), (20, 70))
    draw_buttons(keys)
    pygame.draw.rect(screen, (22, 26, 34), cam_btn, border_radius=14)
    pygame.draw.rect(screen, (230, 232, 236), cam_btn, 3, border_radius=14)
    label = text(font, "KAMERA", (255, 255, 255))
    screen.blit(label, label.get_rect(center=cam_btn.center))
    pygame.display.flip()

pygame.quit()
