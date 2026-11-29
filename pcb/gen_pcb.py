# -*- coding: utf-8 -*-
"""
Mini TiagDash - carte mere 12V / CAN / ecran / bandeau LED / bouton
pour ESP32-C3 SuperMini soude directement dessus.

Ce script fait tout : placement, routage automatique (2 couches, plan de masse
en dessous), verification des regles (DRC), puis sortie Gerber + percage +
BOM + CPL (format JLCPCB) + apercu SVG.

    python gen_pcb.py          -> ecrit tout dans out/

Coordonnees en mm, origine en bas a gauche, vue de dessus (cote composants).
"""
import math, heapq, os, sys, csv, zipfile, time

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")
NAME = "Mini_TiagDash"

# ============================ REGLES =====================================
W, H = 36.0, 34.0          # taille de la carte
CORNER_R = 1.0
CLR = 0.2                  # isolement cuivre-cuivre
EDGE = 0.4                 # cuivre -> bord de carte
PLANE_CLR = 0.3            # isolement du plan de masse
VIA_D, VIA_DRILL = 0.6, 0.3
G = 0.1                    # pas de la grille de routage
HOLE_D = 2.2               # trous de fixation M2 (vis auto-taraudeuse M2 dans le PLA)
HOLE_KO = 2.2              # pas de cuivre dans ce rayon (tete de vis 3.8 mm)
BOTTOM_COST = 2.5          # le routage evite la couche du dessous (plan de masse)
VIA_COST = 25.0
HOLE_GAP = 0.35            # bord de trou a bord de trou (JLC : 0.254 mini)

# largeur de piste par equipotentielle
WIDTH = {"VIN_RAW": 0.6, "VIN_F": 0.6, "VIN": 0.6, "SW": 0.6, "+5V": 0.6,
         "5V_MOD": 0.3,  # passe entre 2 pastilles de la SuperMini, ~0.8 A admissible
 "GND": 0.4, "+3V3": 0.4}
DEFAULT_W = 0.25

# ============================ EMPREINTES =================================
# pad = (nom, x, y, w, h, forme R/C/O, percage ou None)
def two(p, w, h):
    return [("1", -p / 2, 0, w, h, "R", None), ("2", p / 2, 0, w, h, "R", None)]

def jst(n):
    pads = []
    for i in range(n):
        pads.append((str(i + 1), i * 2.0, 0, 1.2, 1.75, "R" if i == 0 else "O", 0.75))
    x0, x1 = -1.95, (n - 1) * 2.0 + 1.95
    return dict(pads=pads, body=(x0, -1.7, x1, 2.8), tht=True)

def c3():
    pads = []
    for i in range(8):
        x = -8.89 + 2.54 * i
        # vue de dessus, composants vers le haut, USB-C a gauche :
        # rangee A (5V G 3V3 4 3 2 1 0) en HAUT, rangee B (5 6 7 8 9 10 20 21) en BAS
        pads.append(("A%d" % (i + 1), x, 7.62, 1.7, 1.7, "R" if i == 0 else "C", 1.0))
        pads.append(("B%d" % (i + 1), x, -7.62, 1.7, 1.7, "C", 1.0))
    return dict(pads=pads, body=(-10.49, -9.0, 12.03, 9.0), tht=True)

FP = {
    "R0603":   dict(pads=two(1.65, 0.8, 0.95), body=(-0.8, -0.4, 0.8, 0.4)),
    "C0603":   dict(pads=two(1.65, 0.8, 0.95), body=(-0.8, -0.4, 0.8, 0.4)),
    "C0805":   dict(pads=two(1.9, 1.0, 1.45), body=(-1.0, -0.625, 1.0, 0.625)),
    "C1206":   dict(pads=two(2.95, 1.05, 1.75), body=(-1.6, -0.8, 1.6, 0.8)),
    "SMA":     dict(pads=two(4.0, 2.5, 1.7), body=(-2.15, -1.3, 2.15, 1.3), polar=True),
    "SOD123":  dict(pads=two(3.3, 0.9, 1.2), body=(-1.35, -0.8, 1.35, 0.8), polar=True),
    "IND4030": dict(pads=two(3.0, 1.4, 3.6), body=(-2.0, -2.0, 2.0, 2.0)),
    "SJ":      dict(pads=two(1.2, 0.9, 1.2), body=None, nopaste=True),
    "TSOT26":  dict(pads=[("1", -0.95, -1.3, 0.6, 1.1, "R", None), ("2", 0, -1.3, 0.6, 1.1, "R", None),
                          ("3", 0.95, -1.3, 0.6, 1.1, "R", None), ("4", 0.95, 1.3, 0.6, 1.1, "R", None),
                          ("5", 0, 1.3, 0.6, 1.1, "R", None), ("6", -0.95, 1.3, 0.6, 1.1, "R", None)],
                    body=(-1.45, -0.8, 1.45, 0.8), pin1=True),
    "SOT235":  dict(pads=[("1", -0.95, -1.3, 0.6, 1.1, "R", None), ("2", 0, -1.3, 0.6, 1.1, "R", None),
                          ("3", 0.95, -1.3, 0.6, 1.1, "R", None), ("4", 0.95, 1.3, 0.6, 1.1, "R", None),
                          ("5", -0.95, 1.3, 0.6, 1.1, "R", None)],
                    body=(-1.45, -0.8, 1.45, 0.8), pin1=True),
    "SOT23":   dict(pads=[("1", -0.95, -1.1, 0.8, 1.0, "R", None), ("2", 0.95, -1.1, 0.8, 1.0, "R", None),
                          ("3", 0, 1.1, 0.8, 1.0, "R", None)],
                    body=(-1.45, -0.65, 1.45, 0.65), pin1=True),
    "SOIC8":   dict(pads=[("%d" % (i + 1), -1.905 + 1.27 * i, -2.7, 0.6, 1.55, "R", None) for i in range(4)] +
                         [("%d" % (i + 5), 1.905 - 1.27 * i, 2.7, 0.6, 1.55, "R", None) for i in range(4)],
                    body=(-2.45, -1.95, 2.45, 1.95), pin1=True),
    "JST2": jst(2), "JST3": jst(3), "JST4": jst(4),
    "C3SM": c3(),
}

# ============================ COMPOSANTS =================================
# ref, empreinte, x, y, rotation, valeur, reference fabricant, LCSC, {pad: net}
# (codes LCSC a confirmer au moment de commander, la reference fabricant fait foi)
PARTS = [
    ("U1", "C3SM", 10.49, 24.5, 0, "ESP32-C3 SuperMini", "ESP32-C3 SuperMini", "",
     {"A1": "5V_MOD", "A2": "GND", "A3": "+3V3", "A4": "SDA", "A5": "BTN_IO", "A7": "CAN_TX",
      "A8": "CAN_RX", "B1": "SCL", "B6": "LED_IO"}),
    # ---- entree 12 V : fusible rearmable, TVS, diode anti-inversion
    ("J1", "JST4", 23.5, 2.3, 0, "12V-GND-CANL-CANH", "B4B-PH-K-S", "",
     {"1": "VIN_RAW", "2": "GND", "3": "CANL", "4": "CANH"}),
    ("F1", "C1206", 19.2, 3.0, 0, "PTC 0.5A 16V+", "BSMD1206-050-16V (PTC 1206, 0.5A, 16V mini)", "", {"1": "VIN_F", "2": "VIN_RAW"}),
    # TVS apres la diode : une inversion de polarite est bloquee par D1, rien ne grille
    ("D2", "SMA", 13.6, 3.0, 180, "SMAJ18A", "SMAJ18A", "", {"1": "VIN", "2": "GND"}),
    ("D1", "SMA", 17.6, 7.2, 0, "SS34", "SS34", "C8678", {"1": "VIN", "2": "VIN_F"}),
    ("C1", "C1206", 13.0, 8.0, 90, "10uF 50V", "CL31A106KBHNNNE", "C13585", {"1": "VIN", "2": "GND"}),
    ("C2", "C1206", 15.2, 10.9, 90, "10uF 50V", "CL31A106KBHNNNE", "C13585", {"1": "VIN", "2": "GND"}),
    ("C3", "C0603", 11.1, 8.0, 90, "100nF 50V", "CC0603KRX7R9BB104", "C14663", {"1": "VIN", "2": "GND"}),
    # ---- regulateur 5 V 2 A
    ("U2", "TSOT26", 9.0, 8.0, 0, "AP63205WU-7", "AP63205WU-7", "C2071056",
     {"1": "+5V", "2": "VIN", "3": "VIN", "4": "GND", "5": "SW", "6": "BST"}),
    ("C4", "C0603", 8.525, 10.65, 0, "100nF", "CC0603KRX7R9BB104", "C14663", {"1": "BST", "2": "SW"}),
    ("L1", "IND4030", 8.5, 13.3, 0, "4.7uH 2A", "SWPA4030S4R7MT", "", {"1": "+5V", "2": "SW"}),
    ("C5", "C0805", 4.8, 13.4, 90, "22uF 10V", "CL21A226MAQNNNE", "C45783", {"1": "+5V", "2": "GND"}),
    ("C6", "C0805", 3.15, 13.4, 90, "22uF 10V", "CL21A226MAQNNNE", "C45783", {"1": "+5V", "2": "GND"}),
    ("D3", "SOD123", 1.4, 12.5, 270, "B5819W", "B5819W SL", "C8598", {"1": "5V_MOD", "2": "+5V"}),
    # ---- CAN
    ("U3", "SOIC8", 25.0, 9.8, 270, "SN65HVD230DR", "SN65HVD230DR", "C12084",
     {"1": "CAN_TX", "2": "GND", "3": "+3V3", "4": "CAN_RX", "6": "CANL", "7": "CANH", "8": "GND"}),
    ("C8", "C0603", 20.6, 10.4, 90, "100nF", "CC0603KRX7R9BB104", "C14663", {"1": "+3V3", "2": "GND"}),
    ("U5", "SOT23", 31.2, 9.8, 270, "PESD1CAN", "PESD1CAN,215", "", {"1": "CANH", "2": "CANL", "3": "GND"}),
    ("R5", "R0603", 33.8, 11.5, 90, "120R", "0603WAF1200T5E", "C22787", {"1": "CAN_T", "2": "CANH"}),
    ("SJ1", "SJ", 33.8, 7.6, 90, "TERM 120R", "", "", {"1": "CANL", "2": "CAN_T"}),
    # ---- ecran I2C
    ("J2", "JST4", 33.5, 17.0, 90, "GND-3V3-SCL-SDA", "B4B-PH-K-S", "",
     {"1": "GND", "2": "+3V3", "3": "SCL", "4": "SDA"}),
    ("R1", "R0603", 28.8, 20.0, 90, "4.7k", "0603WAF4701T5E", "C23162", {"1": "SDA", "2": "+3V3"}),
    ("R2", "R0603", 27.2, 20.0, 90, "4.7k", "0603WAF4701T5E", "C23162", {"1": "SCL", "2": "+3V3"}),
    # ---- bandeau LED WS2812 (adaptateur de niveau 3.3 V -> 5 V)
    ("J3", "JST3", 27.0, 26.5, 90, "5V-DIN-GND", "B3B-PH-K-S", "C131339",
     {"1": "+5V", "2": "LED_DIN", "3": "GND"}),
    ("U4", "SOT235", 31.5, 27.0, 0, "74AHCT1G125", "74AHCT1G125GV,125", "C12494",
     {"1": "GND", "2": "LED_IO", "3": "GND", "4": "LED_5V", "5": "+5V"}),
    ("C9", "C0603", 29.4, 26.0, 90, "100nF", "CC0603KRX7R9BB104", "C14663", {"1": "GND", "2": "+5V"}),
    ("R4", "R0603", 29.75, 30.3, 0, "330R", "0603WAF3300T5E", "C23138", {"1": "LED_DIN", "2": "LED_5V"}),
    # ---- bouton
    ("J4", "JST2", 6.5, 2.3, 0, "BTN-GND", "B2B-PH-K-S", "C131337", {"1": "BTN", "2": "GND"}),
    ("R3", "R0603", 3.6, 7.2, 90, "1k", "0603WAF1001T5E", "C21190", {"1": "BTN", "2": "BTN_IO"}),
]
HOLES = [(2.2, 2.2), (W - 2.2, 2.2), (W - 2.2, H - 2.2)]
# zone de l'antenne de la SuperMini : aucun cuivre, sur les 2 couches
KEEPOUT = [(20.5, 15.4, 24.5, H)]
# rien de haut sous la SuperMini (posee a plat)
MODULE_AREA = (0.0, 15.5, 22.52, 33.5)

# ============================ GEOMETRIE ==================================
def rot(x, y, r):
    r %= 360
    if r == 0: return x, y
    if r == 90: return -y, x
    if r == 180: return -x, -y
    return y, -x

class Pad:
    __slots__ = ("ref", "name", "x", "y", "w", "h", "shape", "drill", "net", "layers")

def build_pads():
    pads = []
    for ref, fp, px, py, r, *_rest, nets in PARTS:
        for (n, x, y, w, h, shape, drill) in FP[fp]["pads"]:
            p = Pad()
            dx, dy = rot(x, y, r)
            p.ref, p.name = ref, n
            p.x, p.y = round(px + dx, 4), round(py + dy, 4)
            p.w, p.h = (h, w) if r % 180 == 90 else (w, h)
            p.shape, p.drill = shape, drill
            p.net = nets.get(n)
            p.layers = ("T", "B") if drill else ("T",)
            pads.append(p)
    return pads

# formes cuivre : ("box", x0, y0, x1, y1, r) ou ("seg", ax, ay, bx, by, r)
def pad_shape(p, grow=0.0):
    if p.shape == "C":
        return ("seg", p.x, p.y, p.x, p.y, p.w / 2 + grow)
    if p.shape == "O":
        if p.w >= p.h:
            d = (p.w - p.h) / 2
            return ("seg", p.x - d, p.y, p.x + d, p.y, p.h / 2 + grow)
        d = (p.h - p.w) / 2
        return ("seg", p.x, p.y - d, p.x, p.y + d, p.w / 2 + grow)
    return ("box", p.x - p.w / 2 - grow, p.y - p.h / 2 - grow, p.x + p.w / 2 + grow, p.y + p.h / 2 + grow, 0.0)

def bbox(s):
    if s[0] == "box":
        return s[1] - s[5], s[2] - s[5], s[3] + s[5], s[4] + s[5]
    return min(s[1], s[3]) - s[5], min(s[2], s[4]) - s[5], max(s[1], s[3]) + s[5], max(s[2], s[4]) + s[5]

def pt_seg(px, py, ax, ay, bx, by):
    dx, dy = bx - ax, by - ay
    L = dx * dx + dy * dy
    t = 0.0 if L == 0 else max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / L))
    return math.hypot(px - ax - t * dx, py - ay - t * dy)

def pt_box(px, py, x0, y0, x1, y1):
    dx = max(x0 - px, 0.0, px - x1)
    dy = max(y0 - py, 0.0, py - y1)
    return math.hypot(dx, dy)

def segs_cross(a, b, c, d):
    def o(p, q, r):
        v = (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])
        return 0 if abs(v) < 1e-12 else (1 if v > 0 else -1)
    o1, o2, o3, o4 = o(a, b, c), o(a, b, d), o(c, d, a), o(c, d, b)
    return o1 != o2 and o3 != o4 and o1 != 0 and o2 != 0 and o3 != 0 and o4 != 0

def seg_seg(a, b, c, d):
    if segs_cross(a, b, c, d):
        return 0.0
    return min(pt_seg(a[0], a[1], c[0], c[1], d[0], d[1]), pt_seg(b[0], b[1], c[0], c[1], d[0], d[1]),
               pt_seg(c[0], c[1], a[0], a[1], b[0], b[1]), pt_seg(d[0], d[1], a[0], a[1], b[0], b[1]))

def core_dist(s, t):
    if s[0] == "box" and t[0] == "box":
        dx = max(0.0, s[1] - t[3], t[1] - s[3])
        dy = max(0.0, s[2] - t[4], t[2] - s[4])
        return math.hypot(dx, dy)
    if s[0] == "box":
        s, t = t, s
    if t[0] == "box":
        a, b = (s[1], s[2]), (s[3], s[4])
        x0, y0, x1, y1 = t[1], t[2], t[3], t[4]
        if pt_box(a[0], a[1], x0, y0, x1, y1) == 0 or pt_box(b[0], b[1], x0, y0, x1, y1) == 0:
            return 0.0
        e = [((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))]
        return min(seg_seg(a, b, p, q) for p, q in e)
    return seg_seg((s[1], s[2]), (s[3], s[4]), (t[1], t[2]), (t[3], t[4]))

def dist(s, t):
    return core_dist(s, t) - s[5] - t[5]

def pt_shape(px, py, s):
    if s[0] == "box":
        return pt_box(px, py, s[1], s[2], s[3], s[4]) - s[5]
    return pt_seg(px, py, s[1], s[2], s[3], s[4]) - s[5]

# ============================ ROUTEUR ====================================
NX, NY = int(round(W / G)) + 1, int(round(H / G)) + 1

class Board:
    def __init__(self):
        self.pads = build_pads()
        self.tracks = []   # (layer, ax, ay, bx, by, w, net)
        self.vias = []     # (x, y, net)
        self.gnd_via = {}
        # pistes posees a la main avant le routage automatique
        # U3 : GND broche 2 -> GND broche 8 sous le boitier (la masse du cote gauche reste reliee)
        self.tracks += [("T", 22.3, 10.435, 25.0, 10.435, 0.4, "GND"),
                        ("T", 25.0, 10.435, 25.0, 11.705, 0.4, "GND"),
                        ("T", 25.0, 11.705, 27.7, 11.705, 0.4, "GND")]
        self.pourT = []
        self.pourB = []

    def copper(self, layer):
        """toutes les formes cuivre d'une couche : (forme, net)"""
        out = []
        for p in self.pads:
            if layer in p.layers:
                out.append((pad_shape(p), p.net))
        for (l, ax, ay, bx, by, w, net) in self.tracks:
            if l == layer:
                out.append((("seg", ax, ay, bx, by, w / 2), net))
        for (x, y, net) in self.vias:
            out.append((("seg", x, y, x, y, VIA_D / 2), net))
        return out

def cell_xy(i, j):
    return i * G, j * G

def blocked_grid(board, layer, net, hw, extra=0.0):
    """grille des points interdits pour l'axe d'une piste (demi-largeur hw)"""
    blk = bytearray(NX * NY)
    lim = EDGE + hw
    for i in range(NX):
        x = i * G
        for j in range(NY):
            y = j * G
            if x < lim or y < lim or x > W - lim or y > H - lim:
                blk[i * NY + j] = 1
    shapes = [s for s, n in board.copper(layer) if n != net or n is None]
    # cuivre sans equipotentielle (broches libres de la SuperMini) : obstacle aussi
    shapes += [("seg", hx, hy, hx, hy, HOLE_KO) for hx, hy in HOLES]
    shapes += [("box", k[0], k[1], k[2], k[3], 0.0) for k in KEEPOUT]
    for s in shapes:
        is_obst = s[0] == "box" and s[5] == 0.0 and s in [("box", k[0], k[1], k[2], k[3], 0.0) for k in KEEPOUT]
        infl = (hw + 0.02) if is_obst else (CLR + hw + extra)
        if s[0] == "seg" and s[5] == HOLE_KO:
            infl = hw
        x0, y0, x1, y1 = bbox(s)
        i0, i1 = max(0, int((x0 - infl) / G) - 1), min(NX - 1, int((x1 + infl) / G) + 1)
        j0, j1 = max(0, int((y0 - infl) / G) - 1), min(NY - 1, int((y1 + infl) / G) + 1)
        for i in range(i0, i1 + 1):
            x = i * G
            base = i * NY
            for j in range(j0, j1 + 1):
                if not blk[base + j] and pt_shape(x, j * G, s) < infl:
                    blk[base + j] = 1
    return blk

def pad_cells(p, hw):
    """points de la grille a l'interieur d'une pastille"""
    cells = []
    sh = pad_shape(p)
    x0, y0, x1, y1 = bbox(sh)
    for i in range(max(0, int(x0 / G)), min(NX - 1, int(x1 / G) + 1) + 1):
        for j in range(max(0, int(y0 / G)), min(NY - 1, int(y1 / G) + 1) + 1):
            if pt_shape(i * G, j * G, sh) <= -0.02:
                cells.append((i, j))
    if not cells:
        cells.append((int(round(p.x / G)), int(round(p.y / G))))
    return cells

SMD_KEEP = 0.15

def via_ok_grid(board, net, blkT_via, blkB_via):
    ok = bytearray(NX * NY)
    smd = [pad_shape(p) for p in board.pads if not p.drill]
    for k in range(NX * NY):
        ok[k] = 0 if (blkT_via[k] or blkB_via[k]) else 1
    # trous de via ecartes des autres trous (vias et pastilles traversantes), meme equipotentielle
    holes = [(x, y, VIA_DRILL) for x, y, n in board.vias] + [(p.x, p.y, p.drill) for p in board.pads if p.drill]
    for hx, hy, hd in holes:
        lim = hd / 2 + VIA_DRILL / 2 + HOLE_GAP + (VIA_D / 2 if hd == VIA_DRILL else 0)
        for i in range(max(0, int((hx - lim) / G) - 1), min(NX - 1, int((hx + lim) / G) + 1) + 1):
            for j in range(max(0, int((hy - lim) / G) - 1), min(NY - 1, int((hy + lim) / G) + 1) + 1):
                if math.hypot(i * G - hx, j * G - hy) < lim:
                    ok[i * NY + j] = 0
    # pas de via dans les pastilles CMS (meme de la meme equipotentielle)
    for s in smd:
        infl = VIA_D / 2 + SMD_KEEP
        x0, y0, x1, y1 = bbox(s)
        for i in range(max(0, int((x0 - infl) / G) - 1), min(NX - 1, int((x1 + infl) / G) + 1) + 1):
            for j in range(max(0, int((y0 - infl) / G) - 1), min(NY - 1, int((y1 + infl) / G) + 1) + 1):
                if pt_shape(i * G, j * G, s) < infl:
                    ok[i * NY + j] = 0
    # pas de via sous le corps des composants
    for ref, fp, px, py, r, *_ in PARTS:
        b = FP[fp].get("body")
        if b is None or ref == "U1":
            continue
        pts = [rot(b[0], b[1], r), rot(b[2], b[3], r)]
        x0 = px + min(p[0] for p in pts) - 0.25
        x1 = px + max(p[0] for p in pts) + 0.25
        y0 = py + min(p[1] for p in pts) - 0.25
        y1 = py + max(p[1] for p in pts) + 0.25
        for i in range(max(0, int(x0 / G)), min(NX - 1, int(x1 / G) + 1) + 1):
            for j in range(max(0, int(y0 / G)), min(NY - 1, int(y1 / G) + 1) + 1):
                if x0 <= i * G <= x1 and y0 <= j * G <= y1:
                    ok[i * NY + j] = 0
    # pas de via sous la SuperMini (elle est posee a plat)
    for i in range(NX):
        for j in range(NY):
            x, y = i * G, j * G
            if MODULE_AREA[0] - 0.5 < x < MODULE_AREA[2] + 0.5 and MODULE_AREA[1] - 0.5 < y < MODULE_AREA[3] + 0.5:
                ok[i * NY + j] = 0
    return ok

NB8 = [(1, 0, 1.0), (-1, 0, 1.0), (0, 1, 1.0), (0, -1, 1.0),
       (1, 1, 1.4142), (1, -1, 1.4142), (-1, 1, 1.4142), (-1, -1, 1.4142)]

def dijkstra(sources, targets, blk, viaok, layers_allowed=(0, 1), target_is_via=False):
    """sources : {(l,i,j)}, targets : set((l,i,j)) ; renvoie le chemin"""
    INF = float("inf")
    dist_ = {}
    prev = {}
    pq = []
    for s in sources:
        dist_[s] = 0.0
        heapq.heappush(pq, (0.0, s))
    while pq:
        d, u = heapq.heappop(pq)
        if d > dist_.get(u, INF):
            continue
        l, i, j = u
        if (u in targets and u not in sources) or (target_is_via and viaok[i * NY + j] and l == 0 and u not in sources):
            path = [u]
            while path[-1] in prev:
                path.append(prev[path[-1]])
            return path[::-1]
        f = BOTTOM_COST if l == 1 else 1.0
        for di, dj, c in NB8:
            ni, nj = i + di, j + dj
            if ni < 0 or nj < 0 or ni >= NX or nj >= NY:
                continue
            if blk[l][ni * NY + nj]:
                continue
            if di and dj and (blk[l][ni * NY + j] or blk[l][i * NY + nj]):
                continue
            v = (l, ni, nj)
            nd = d + c * f
            if nd < dist_.get(v, INF):
                dist_[v] = nd
                prev[v] = u
                heapq.heappush(pq, (nd, v))
        if not target_is_via and viaok[i * NY + j] and len(layers_allowed) == 2:
            v = (1 - l, i, j)
            nd = d + VIA_COST
            if not blk[1 - l][i * NY + j] and nd < dist_.get(v, INF):
                dist_[v] = nd
                prev[v] = u
                heapq.heappush(pq, (nd, v))
    return None

def path_to_geom(path, w, net):
    tracks, vias = [], []
    run = [path[0]]
    def flush(run):
        if len(run) < 2:
            return
        pts = [cell_xy(c[1], c[2]) for c in run]
        # simplification des points alignes
        simp = [pts[0]]
        for k in range(1, len(pts) - 1):
            ax, ay = simp[-1]
            bx, by = pts[k]
            cx, cy = pts[k + 1]
            if abs((bx - ax) * (cy - by) - (by - ay) * (cx - bx)) > 1e-9:
                simp.append(pts[k])
        simp.append(pts[-1])
        for a, b in zip(simp, simp[1:]):
            tracks.append(("T" if run[0][0] == 0 else "B", round(a[0], 4), round(a[1], 4),
                           round(b[0], 4), round(b[1], 4), w, net))
    for c in path[1:]:
        if c[0] != run[-1][0]:
            flush(run)
            x, y = cell_xy(c[1], c[2])
            vias.append((round(x, 4), round(y, 4), net))
            run = [c]
        else:
            run.append(c)
    flush(run)
    return tracks, vias

def nets_of(board):
    d = {}
    for p in board.pads:
        if p.net:
            d.setdefault(p.net, []).append(p)
    return d

ORDER = ["VIN_RAW", "VIN_F", "VIN", "SW", "BST", "+5V", "5V_MOD", "+3V3",
         "CAN_TX", "CAN_RX", "CANH", "CANL", "CAN_T", "SDA", "SCL",
         "LED_IO", "LED_5V", "LED_DIN", "BTN_IO", "BTN"]

def route_net(board, net, pads):
    w = WIDTH.get(net, DEFAULT_W)
    hw = w / 2
    blk = [blocked_grid(board, "T", net, hw), blocked_grid(board, "B", net, hw)]
    blkv = [blocked_grid(board, "T", net, VIA_D / 2), blocked_grid(board, "B", net, VIA_D / 2)]
    vok = via_ok_grid(board, net, blkv[0], blkv[1])
    # point de depart : la pastille la plus "centrale"
    cx = sum(p.x for p in pads) / len(pads)
    cy = sum(p.y for p in pads) / len(pads)
    pads = sorted(pads, key=lambda p: (p.x - cx) ** 2 + (p.y - cy) ** 2)
    def cells_of(p):
        out = set()
        for (i, j) in pad_cells(p, hw):
            for l, name in ((0, "T"), (1, "B")):
                if name in p.layers:
                    out.add((l, i, j))
        return out
    tree = cells_of(pads[0])
    remaining = pads[1:]
    new_t, new_v = [], []
    while remaining:
        tg = {}
        for p in remaining:
            for c in cells_of(p):
                tg[c] = p
        # les pastilles restent accessibles meme si la grille les bloque
        for c in list(tg) + list(tree):
            blk[c[0]][c[1] * NY + c[2]] = 0
        path = dijkstra(tree, set(tg), blk, vok)
        if path is None:
            return False, net
        t, v = path_to_geom(path, w, net)
        new_t += t
        new_v += v
        board.tracks += t
        board.vias += v
        hit = tg[path[-1]]
        remaining.remove(hit)
        tree |= set(path) | cells_of(hit)
    return True, None

def route_gnd(board):
    """chaque pastille GND CMS -> courte piste + via vers le plan du dessous"""
    w = WIDTH["GND"]
    hw = w / 2
    gpads = [p for p in board.pads if p.net == "GND" and not p.drill]
    for p in gpads:
        blkT = blocked_grid(board, "T", "GND", hw)
        blkvT = blocked_grid(board, "T", "GND", VIA_D / 2)
        blkvB = blocked_grid(board, "B", "GND", VIA_D / 2 + PLANE_CLR - CLR)
        vok = via_ok_grid(board, "GND", blkvT, blkvB)
        src = set((0, i, j) for i, j in pad_cells(p, hw))
        for c in src:
            blkT[c[1] * NY + c[2]] = 0
        path = dijkstra(src, set(), [blkT, bytearray(NX * NY)], vok, layers_allowed=(0,), target_is_via=True)
        if path is None:
            return False, "GND " + p.ref + "." + p.name
        t, _ = path_to_geom(path, w, "GND")
        x, y = cell_xy(path[-1][1], path[-1][2])
        board.tracks += t
        board.vias.append((round(x, 4), round(y, 4), "GND"))
        board.gnd_via[(p.ref, p.name)] = (round(x, 4), round(y, 4))
    return True, None

def route_all():
    order = list(ORDER)
    for attempt in range(12):
        board = Board()
        nets = nets_of(board)
        ok, fail = route_gnd(board)
        if ok:
            for net in order:
                ok, fail = route_net(board, net, nets[net])
                if not ok:
                    break
        if ok:
            print("routage OK (essai %d)" % (attempt + 1))
            return board
        print("essai %d : echec sur %s" % (attempt + 1, fail))
        if fail in order:
            order.remove(fail)
            order.insert(0, fail)
        else:
            raise SystemExit("impossible de relier " + fail)
    raise SystemExit("routage impossible")

# ============================ PLAN DE MASSE ==============================
PG = 0.05
PNX, PNY = int(round(W / PG)), int(round(H / PG))

def in_outline(x, y, m):
    if x < m or y < m or x > W - m or y > H - m:
        return False
    r = CORNER_R
    for cx, cy in ((r, r), (W - r, r), (r, H - r), (W - r, H - r)):
        if (x < r and y < r and cx == r and cy == r) or (x > W - r and y < r and cx == W - r and cy == r) or \
           (x < r and y > H - r and cx == r and cy == H - r) or (x > W - r and y > H - r and cx == W - r and cy == H - r):
            if math.hypot(x - cx, y - cy) > r - m:
                return False
    return True

def make_pour(board, layer):
    """remplissage de masse d'une couche, avec isolement, rayons thermiques et sans ilots"""
    half = PG * 0.7072
    g = bytearray(PNX * PNY)
    for i in range(PNX):
        x = (i + 0.5) * PG
        for j in range(PNY):
            if in_outline(x, (j + 0.5) * PG, EDGE + half):
                g[i * PNY + j] = 1
    def clear(s, infl):
        x0, y0, x1, y1 = bbox(s)
        for i in range(max(0, int((x0 - infl) / PG) - 1), min(PNX - 1, int((x1 + infl) / PG) + 1) + 1):
            x = (i + 0.5) * PG
            for j in range(max(0, int((y0 - infl) / PG) - 1), min(PNY - 1, int((y1 + infl) / PG) + 1) + 1):
                if g[i * PNY + j] and pt_shape(x, (j + 0.5) * PG, s) < infl:
                    g[i * PNY + j] = 0
    others = [s for s, n in board.copper(layer) if n != "GND"]
    for s in others:
        clear(s, PLANE_CLR + half)
    for hx, hy in HOLES:
        clear(("seg", hx, hy, hx, hy, HOLE_KO), half)
    for k in KEEPOUT:
        clear(("box", k[0], k[1], k[2], k[3], 0.0), half)
    # pastilles GND : anneau + 4 rayons (soudure facile, pas d'effet "tombstone")
    for p in board.pads:
        if p.net == "GND" and layer in p.layers:
            clear(pad_shape(p), PLANE_CLR + half)
    for p in board.pads:
        if p.net == "GND" and layer in p.layers:
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                L = (p.w if dx else p.h) / 2 + PLANE_CLR + 0.4
                spoke = ("seg", p.x, p.y, p.x + dx * L, p.y + dy * L, 0.25)
                x0, y0, x1, y1 = bbox(spoke)
                for i in range(max(0, int(x0 / PG) - 1), min(PNX - 1, int(x1 / PG) + 1) + 1):
                    x = (i + 0.5) * PG
                    for j in range(max(0, int(y0 / PG) - 1), min(PNY - 1, int(y1 / PG) + 1) + 1):
                        y = (j + 0.5) * PG
                        if pt_shape(x, y, spoke) < -half and in_outline(x, y, EDGE + half) and \
                           all(pt_shape(x, y, o) >= PLANE_CLR + half for o in others) and \
                           all(pt_box(x, y, k[0], k[1], k[2], k[3]) > half for k in KEEPOUT) and \
                           all(math.hypot(x - hx, y - hy) > HOLE_KO + half for hx, hy in HOLES):
                            g[i * PNY + j] = 1
    # etiquetage des zones
    lab = [0] * (PNX * PNY)
    comp = 0
    for k0 in range(PNX * PNY):
        if g[k0] and not lab[k0]:
            comp += 1
            lab[k0] = comp
            st = [k0]
            while st:
                k = st.pop()
                i, j = divmod(k, PNY)
                for ni, nj in ((i + 1, j), (i - 1, j), (i, j + 1), (i, j - 1)):
                    if 0 <= ni < PNX and 0 <= nj < PNY:
                        kk = ni * PNY + nj
                        if g[kk] and not lab[kk]:
                            lab[kk] = comp
                            st.append(kk)
    # on garde les zones qui touchent du cuivre GND de cette couche
    keep = set()
    for s, n in board.copper(layer):
        if n != "GND":
            continue
        x0, y0, x1, y1 = bbox(s)
        for i in range(max(0, int(x0 / PG) - 2), min(PNX - 1, int(x1 / PG) + 2) + 1):
            x = (i + 0.5) * PG
            for j in range(max(0, int(y0 / PG) - 2), min(PNY - 1, int(y1 / PG) + 2) + 1):
                k = i * PNY + j
                if g[k] and lab[k] not in keep and pt_shape(x, (j + 0.5) * PG, s) <= half:
                    keep.add(lab[k])
    for k in range(PNX * PNY):
        if g[k] and lab[k] not in keep:
            g[k] = 0
    return g, lab

def grid_rects(g):
    rects = []
    open_ = {}
    for i in range(PNX):
        runs = []
        j = 0
        while j < PNY:
            if g[i * PNY + j]:
                j0 = j
                while j < PNY and g[i * PNY + j]:
                    j += 1
                runs.append((j0, j))
            else:
                j += 1
        nxt = {}
        for r in runs:
            nxt[r] = open_.pop(r) if r in open_ else i
        for r, i0 in open_.items():
            rects.append((i0 * PG, r[0] * PG, i * PG, r[1] * PG))
        open_ = nxt
    for r, i0 in open_.items():
        rects.append((i0 * PG, r[0] * PG, PNX * PG, r[1] * PG))
    return rects

def courtyards():
    out = []
    for ref, fp, px, py, r, *_ in PARTS:
        b = FP[fp].get("body")
        if b is None:
            b = (-1.0, -0.8, 1.0, 0.8)
        pts = [rot(b[0], b[1], r), rot(b[2], b[3], r)]
        out.append((px + min(p[0] for p in pts) - 0.3, py + min(p[1] for p in pts) - 0.3,
                    px + max(p[0] for p in pts) + 0.3, py + max(p[1] for p in pts) + 0.3))
    return out

def add_stitching(board, gT, gB, step=1.6):
    """vias de couture entre les deux plans de masse"""
    cy = courtyards()
    cuT = [s for s, n in board.copper("T") if n != "GND"]
    cuB = [s for s, n in board.copper("B") if n != "GND"]
    gnd_pads = [pad_shape(p) for p in board.pads if p.net == "GND"]
    vr = VIA_D / 2
    added = 0
    y = 1.0
    while y < H - 1.0:
        x = 1.0
        while x < W - 1.0:
            ok = in_outline(x, y, EDGE + vr + 0.3)
            if ok:
                m = MODULE_AREA
                ok = not (m[0] - 0.5 < x < m[2] + 0.5 and m[1] - 0.5 < y < m[3] + 0.5)
            if ok:
                ok = all(pt_box(x, y, *c) > vr for c in cy) and \
                     all(pt_box(x, y, k[0], k[1], k[2], k[3]) > vr + 0.5 for k in KEEPOUT) and \
                     all(math.hypot(x - hx, y - hy) > HOLE_KO + vr for hx, hy in HOLES)
            if ok:
                ok = all(pt_shape(x, y, s) >= PLANE_CLR + vr + 0.05 for s in cuT) and \
                     all(pt_shape(x, y, s) >= PLANE_CLR + vr + 0.05 for s in cuB) and \
                     all(pt_shape(x, y, s) >= vr + 0.3 for s in gnd_pads) and \
                     all(math.hypot(x - vx, y - vy) >= 1.2 for vx, vy, n in board.vias)
            if ok:
                # la via doit tomber en plein dans les deux plans
                i, j = int(x / PG), int(y / PG)
                rr = int((vr + 0.15) / PG) + 1
                ok = all(0 <= i + di < PNX and 0 <= j + dj < PNY and gT[(i + di) * PNY + j + dj] and
                         gB[(i + di) * PNY + j + dj] for di in (-rr, 0, rr) for dj in (-rr, 0, rr))
            if ok:
                board.vias.append((round(x, 3), round(y, 3), "GND"))
                added += 1
            x += step
        y += step
    return added

def make_planes(board):
    gT, _ = make_pour(board, "T")
    gB, _ = make_pour(board, "B")
    n = add_stitching(board, gT, gB)
    gT, _ = make_pour(board, "T")
    gB, _ = make_pour(board, "B")
    board.pourT, board.pourB = grid_rects(gT), grid_rects(gB)
    return n

# ============================ DRC ========================================
def drc(board, plane):
    errs = []
    for layer in ("T", "B"):
        cu = board.copper(layer)
        for a in range(len(cu)):
            sa, na = cu[a]
            ba = bbox(sa)
            for b in range(a + 1, len(cu)):
                sb, nb = cu[b]
                if na == nb and na is not None:
                    continue
                bb = bbox(sb)
                if ba[0] - CLR > bb[2] or bb[0] - CLR > ba[2] or ba[1] - CLR > bb[3] or bb[1] - CLR > ba[3]:
                    continue
                d = dist(sa, sb)
                if d < CLR - 1e-3:
                    errs.append("%s: isolement %.3f mm entre %s et %s" % (layer, d, na, nb))
        for s, n in cu:
            x0, y0, x1, y1 = bbox(s)
            if x0 < EDGE - 1e-3 or y0 < EDGE - 1e-3 or x1 > W - EDGE + 1e-3 or y1 > H - EDGE + 1e-3:
                errs.append("%s: cuivre trop pres du bord (%s)" % (layer, n))
            for hx, hy in HOLES:
                if pt_shape(hx, hy, s) < HOLE_KO - 1e-3:
                    errs.append("%s: cuivre dans la zone de vis (%s)" % (layer, n))
            for k in KEEPOUT:
                if dist(s, ("box", k[0], k[1], k[2], k[3], 0.0)) < -1e-3:
                    errs.append("%s: cuivre sous l'antenne (%s)" % (layer, n))
    # trou a trou, toutes equipotentielles confondues
    drills = [(x, y, VIA_DRILL) for x, y, n in board.vias] + [(p.x, p.y, p.drill) for p in board.pads if p.drill] + \
             [(x, y, HOLE_D) for x, y in HOLES]
    for a in range(len(drills)):
        for b in range(a + 1, len(drills)):
            (xa, ya, da), (xb, yb, db) = drills[a], drills[b]
            gap = math.hypot(xa - xb, ya - yb) - da / 2 - db / 2
            if gap < 0.3:
                errs.append("trous trop proches (%.2f mm) en (%.2f, %.2f) et (%.2f, %.2f)" % (gap, xa, ya, xb, yb))
    # plans de masse contre le reste du cuivre
    pours = {"T": board.pourT, "B": board.pourB}
    for layer, rects in pours.items():
        others = [s for s, n in board.copper(layer) if n != "GND"]
        for r in rects:
            bs = ("box", r[0], r[1], r[2], r[3], 0.0)
            for s in others:
                bb = bbox(s)
                if r[0] - 1 > bb[2] or bb[0] - 1 > r[2] or r[1] - 1 > bb[3] or bb[1] - 1 > r[3]:
                    continue
                if dist(bs, s) < PLANE_CLR - 0.06:
                    errs.append("%s: plan de masse a %.3f mm d'une piste" % (layer, dist(bs, s)))
                    break
            for k in KEEPOUT:
                if dist(bs, ("box", k[0], k[1], k[2], k[3], 0.0)) < -1e-3:
                    errs.append("%s: plan de masse sous l'antenne" % layer)
    # continuite : chaque equipotentielle doit etre d'un seul tenant
    items = []
    for layer in ("T", "B"):
        for s, n in board.copper(layer):
            if n:
                items.append((layer, s, n))
    for layer, rects in pours.items():
        for r in rects:
            items.append((layer, ("box", r[0], r[1], r[2], r[3], 0.0), "GND"))
    parent = list(range(len(items)))
    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a
    by_net = {}
    for k, it in enumerate(items):
        by_net.setdefault(it[2], []).append(k)
    for net, ks in by_net.items():
        for a in range(len(ks)):
            la, sa, _ = items[ks[a]]
            ba = bbox(sa)
            for b in range(a + 1, len(ks)):
                lb, sb, _ = items[ks[b]]
                if la != lb:
                    continue
                bb = bbox(sb)
                if ba[0] > bb[2] + 0.01 or bb[0] > ba[2] + 0.01 or ba[1] > bb[3] + 0.01 or bb[1] > ba[3] + 0.01:
                    continue
                if dist(sa, sb) <= 0.01:
                    ra, rb = find(ks[a]), find(ks[b])
                    if ra != rb:
                        parent[ra] = rb
        # vias et pastilles traversantes relient les 2 couches
    pos = {}
    for k, (l, s, n) in enumerate(items):
        if s[0] == "seg" and s[1] == s[3] and s[2] == s[4]:
            pos.setdefault((round(s[1], 3), round(s[2], 3), n), []).append(k)
    for p in board.pads:
        if p.drill and p.net:
            ks = [k for k, (l, s, n) in enumerate(items) if n == p.net and s == pad_shape(p)]
            for a in ks[1:]:
                ra, rb = find(ks[0]), find(a)
                if ra != rb:
                    parent[ra] = rb
    for key, ks in pos.items():
        for a in ks[1:]:
            ra, rb = find(ks[0]), find(a)
            if ra != rb:
                parent[ra] = rb
    for net in sorted(by_net):
        pads_k = [k for k in by_net[net] if any(items[k][1] == pad_shape(p) and p.net == net for p in board.pads)]
        roots = set(find(k) for k in pads_k)
        if len(roots) > 1:
            grp = {}
            for k in pads_k:
                for p in board.pads:
                    if p.net == net and items[k][1] == pad_shape(p):
                        grp.setdefault(find(k), set()).add(p.ref + "." + p.name)
            small = sorted(grp.values(), key=len)[:-1]
            errs.append("equipotentielle %s coupee en %d morceaux, isole : %s" %
                        (net, len(roots), " | ".join(",".join(sorted(g)) for g in small)))
    return errs

# ============================ SERIGRAPHIE ================================
FONT = {
    "A": [[(0, 0), (0, 4), (2, 6), (4, 4), (4, 0)], [(0, 3), (4, 3)]],
    "B": [[(0, 0), (0, 6), (3, 6), (4, 5), (4, 4), (3, 3), (0, 3)], [(3, 3), (4, 2), (4, 1), (3, 0), (0, 0)]],
    "C": [[(4, 1), (3, 0), (1, 0), (0, 1), (0, 5), (1, 6), (3, 6), (4, 5)]],
    "D": [[(0, 0), (0, 6), (2.5, 6), (4, 4.5), (4, 1.5), (2.5, 0), (0, 0)]],
    "E": [[(4, 0), (0, 0), (0, 6), (4, 6)], [(0, 3), (3, 3)]],
    "F": [[(0, 0), (0, 6), (4, 6)], [(0, 3), (3, 3)]],
    "G": [[(4, 5), (3, 6), (1, 6), (0, 5), (0, 1), (1, 0), (3, 0), (4, 1), (4, 3), (2, 3)]],
    "H": [[(0, 0), (0, 6)], [(4, 0), (4, 6)], [(0, 3), (4, 3)]],
    "I": [[(1, 0), (3, 0)], [(2, 0), (2, 6)], [(1, 6), (3, 6)]],
    "J": [[(0, 1), (1, 0), (2, 0), (3, 1), (3, 6)]],
    "K": [[(0, 0), (0, 6)], [(4, 6), (0, 2)], [(1.3, 3.3), (4, 0)]],
    "L": [[(0, 6), (0, 0), (4, 0)]],
    "M": [[(0, 0), (0, 6), (2, 3), (4, 6), (4, 0)]],
    "N": [[(0, 0), (0, 6), (4, 0), (4, 6)]],
    "O": [[(1, 0), (0, 1), (0, 5), (1, 6), (3, 6), (4, 5), (4, 1), (3, 0), (1, 0)]],
    "P": [[(0, 0), (0, 6), (3, 6), (4, 5), (4, 4), (3, 3), (0, 3)]],
    "R": [[(0, 0), (0, 6), (3, 6), (4, 5), (4, 4), (3, 3), (0, 3)], [(2, 3), (4, 0)]],
    "S": [[(4, 5), (3, 6), (1, 6), (0, 5), (0, 4), (1, 3), (3, 3), (4, 2), (4, 1), (3, 0), (1, 0), (0, 1)]],
    "T": [[(0, 6), (4, 6)], [(2, 6), (2, 0)]],
    "U": [[(0, 6), (0, 1), (1, 0), (3, 0), (4, 1), (4, 6)]],
    "V": [[(0, 6), (2, 0), (4, 6)]],
    "W": [[(0, 6), (1, 0), (2, 3), (3, 0), (4, 6)]],
    "X": [[(0, 0), (4, 6)], [(0, 6), (4, 0)]],
    "Y": [[(0, 6), (2, 3), (4, 6)], [(2, 3), (2, 0)]],
    "Z": [[(0, 6), (4, 6), (0, 0), (4, 0)]],
    "0": [[(1, 0), (0, 1), (0, 5), (1, 6), (3, 6), (4, 5), (4, 1), (3, 0), (1, 0)], [(0.5, 1), (3.5, 5)]],
    "1": [[(1, 5), (2, 6), (2, 0)], [(1, 0), (3, 0)]],
    "2": [[(0, 5), (1, 6), (3, 6), (4, 5), (4, 4), (0, 0), (4, 0)]],
    "3": [[(0, 5), (1, 6), (3, 6), (4, 5), (4, 4), (3, 3), (1.5, 3)], [(3, 3), (4, 2), (4, 1), (3, 0), (1, 0), (0, 1)]],
    "4": [[(3, 0), (3, 6), (0, 2), (4, 2)]],
    "5": [[(4, 6), (0, 6), (0, 3), (3, 3), (4, 2), (4, 1), (3, 0), (1, 0), (0, 1)]],
    "6": [[(4, 5), (3, 6), (1, 6), (0, 5), (0, 1), (1, 0), (3, 0), (4, 1), (4, 2), (3, 3), (0, 3)]],
    "7": [[(0, 6), (4, 6), (1.5, 0)]],
    "8": [[(1, 3), (0, 4), (0, 5), (1, 6), (3, 6), (4, 5), (4, 4), (3, 3), (1, 3), (0, 2), (0, 1), (1, 0), (3, 0), (4, 1), (4, 2), (3, 3)]],
    "9": [[(0, 1), (1, 0), (3, 0), (4, 1), (4, 5), (3, 6), (1, 6), (0, 5), (0, 4), (1, 3), (4, 3)]],
    "+": [[(2, 1), (2, 5)], [(0, 3), (4, 3)]],
    "-": [[(0.5, 3), (3.5, 3)]],
    ".": [[(2, 0), (2, 0.5)]],
    "/": [[(0, 0), (4, 6)]],
    "=": [[(0.5, 2), (3.5, 2)], [(0.5, 4), (3.5, 4)]],
    ":": [[(2, 1), (2, 1.5)], [(2, 4.5), (2, 5)]],
}

def text(s, x, y, h=1.0, r=0, anchor="l", mirror=False):
    """renvoie des segments ((ax,ay),(bx,by)) ; x,y = coin bas gauche (ou centre)"""
    u = h / 6.0
    adv = 5.5 * u
    total = len(s) * adv - 1.5 * u
    ox = -total / 2 if anchor == "c" else (-total if anchor == "r" else 0)
    segs = []
    for k, ch in enumerate(s.upper()):
        for poly in FONT.get(ch, []):
            pts = []
            for (gx, gy) in poly:
                lx = ox + k * adv + gx * u
                ly = gy * u - (h / 2 if anchor == "c" else 0)
                if mirror:
                    lx = -lx
                dx, dy = rot(lx, ly, r)
                pts.append((x + dx, y + dy))
            for a, b in zip(pts, pts[1:]):
                segs.append((a, b))
    return segs

def rect_segs(x0, y0, x1, y1):
    return [((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))]

def silk_top(board):
    s = []
    for ref, fp, px, py, r, *_ in PARTS:
        f = FP[fp]
        b = f.get("body")
        if b is None:
            continue
        pts = [rot(b[0], b[1], r), rot(b[2], b[1], r), rot(b[2], b[3], r), rot(b[0], b[3], r)]
        xs = [px + p[0] for p in pts]
        ys = [py + p[1] for p in pts]
        x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
        if fp in ("JST2", "JST3", "JST4", "C3SM", "SOIC8", "IND4030", "SMA"):
            s += rect_segs(x0, y0, x1, y1)
        if f.get("polar"):
            # barre de cathode (pastille 1)
            cx, cy = rot(b[0] + 0.35, 0, r)
            ax, ay = rot(b[0] + 0.35, b[1], r)
            bx, by = rot(b[0] + 0.35, b[3], r)
            s.append(((px + ax, py + ay), (px + bx, py + by)))
        if f.get("pin1"):
            p1 = [p for p in board.pads if p.ref == ref and p.name == "1"][0]
            dx, dy = p1.x - px, p1.y - py
            n = math.hypot(dx, dy)
            mx, my = p1.x + dx / n * 0.9, p1.y + dy / n * 0.9
            s += [((mx - 0.2, my), (mx + 0.2, my)), ((mx, my - 0.2), (mx, my + 0.2))]
    # SuperMini : contour, USB, etiquettes
    s += text("USB", 1.0, 24.5, 1.0, 90, "c")
    s += text("ESP32-C3 SUPERMINI", 11.0, 24.5, 1.0, 0, "c")
    s += text("5 6 7 8 9 10 20 21", 10.5, 18.6, 0.8, 0, "c")
    s += text("5V G 3V3 4 3 2 1 0", 10.5, 30.0, 0.8, 0, "c")
    # connecteurs (brochage complet au dos)
    for k, lab in enumerate("+GLH"):
        s += text(lab, 23.5 + 2 * k, 5.9, 1.0, 0, "c")
    s += text("12V CAN", 26.5, 5.9 + 1.4, 0.0, 0, "c") if False else []
    s += text("BTN", 7.5, 5.9, 1.0, 0, "c")
    s += text("OLED", 33.0, 14.0, 1.0, 0, "c")
    s += text("LED", 27.0, 33.0, 1.0, 0, "c")
    s += text("TERM", 33.8, 5.0, 0.9, 0, "c")
    return s

def silk_bottom(board):
    # vue de dessous : texte en miroir
    s = []
    def T(st, x, y, h=1.0, anchor="c"):
        return text(st, x, y, h, 0, anchor, mirror=True)
    s += T("MINI TIAGDASH", 15.5, 28.4, 1.5)
    s += T("CAN 12V  V1.0", 15.5, 25.8, 1.0)
    s += T("J1 1=+12V 2=GND 3=CAN-L 4=CAN-H", 18.0, 22.6, 0.9)
    s += T("J2 OLED 1=GND 2=3V3 3=SCL 4=SDA", 18.0, 20.4, 0.9)
    s += T("J3 LED 1=5V 2=DIN 3=GND", 18.0, 13.6, 0.9)
    s += T("J4 BOUTON 1=BTN 2=GND", 18.0, 11.6, 0.9)
    s += T("TERM: SOUDER SJ1 = 120R", 18.0, 9.6, 0.9)
    return s

def clip_silk(segs, pads, layer):
    """enleve la serigraphie qui tombe sur les pastilles"""
    out = []
    mask = [pad_shape(p, 0.15) for p in pads if layer in p.layers]
    mask += [("seg", x, y, x, y, HOLE_D / 2 + 0.3) for x, y in HOLES]
    for (a, b) in segs:
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        n = max(1, int(L / 0.1))
        cur = None
        for k in range(n + 1):
            t = k / n
            p = (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
            bad = any(pt_shape(p[0], p[1], m) < 0.08 for m in mask) or not in_outline(p[0], p[1], 0.25)
            if not bad:
                if cur is None:
                    cur = [p, p]
                else:
                    cur[1] = p
            else:
                if cur and cur[0] != cur[1]:
                    out.append(tuple(cur))
                cur = None
        if cur and cur[0] != cur[1]:
            out.append(tuple(cur))
    return out

# ============================ GERBER =====================================
class Gerber:
    def __init__(self, func, polarity="Positive"):
        self.ap = {}
        self.body = []
        self.func = func
    def aperture(self, kind, a, b=None):
        key = (kind, round(a, 4), round(b, 4) if b is not None else None)
        if key not in self.ap:
            self.ap[key] = 10 + len(self.ap)
        return self.ap[key]
    @staticmethod
    def c(v):
        return "%d" % int(round(v * 1e6))
    def flash_pad(self, p, grow=0.0):
        w, h = p.w + 2 * grow, p.h + 2 * grow
        if p.shape == "C":
            d = self.aperture("C", w)
        elif p.shape == "O":
            d = self.aperture("O", w, h)
        else:
            d = self.aperture("R", w, h)
        self.body.append("D%d*" % d)
        self.body.append("X%sY%sD03*" % (self.c(p.x), self.c(p.y)))
    def flash_circle(self, x, y, dia):
        d = self.aperture("C", dia)
        self.body.append("D%d*" % d)
        self.body.append("X%sY%sD03*" % (self.c(x), self.c(y)))
    def line(self, ax, ay, bx, by, w):
        d = self.aperture("C", w)
        self.body.append("D%d*" % d)
        self.body.append("X%sY%sD02*" % (self.c(ax), self.c(ay)))
        self.body.append("X%sY%sD01*" % (self.c(bx), self.c(by)))
    def region(self, pts):
        self.body.append("G36*")
        self.body.append("X%sY%sD02*" % (self.c(pts[0][0]), self.c(pts[0][1])))
        for x, y in pts[1:] + [pts[0]]:
            self.body.append("X%sY%sD01*" % (self.c(x), self.c(y)))
        self.body.append("G37*")
    def write(self, path):
        lines = ["G04 %s - genere par gen_pcb.py*" % NAME,
                 "%%TF.FileFunction,%s*%%" % self.func,
                 "%FSLAX46Y46*%", "%MOMM*%", "%LPD*%", "G01*"]
        for (kind, a, b), d in sorted(self.ap.items(), key=lambda kv: kv[1]):
            if kind == "C":
                lines.append("%%ADD%dC,%.4f*%%" % (d, a))
            elif kind == "R":
                lines.append("%%ADD%dR,%.4fX%.4f*%%" % (d, a, b))
            else:
                lines.append("%%ADD%dO,%.4fX%.4f*%%" % (d, a, b))
        lines += self.body
        lines.append("M02*")
        with open(path, "w", newline="\n") as f:
            f.write("\n".join(lines) + "\n")

def outline_pts(n=8):
    r = CORNER_R
    pts = []
    for cx, cy, a0 in ((W - r, r, -90), (W - r, H - r, 0), (r, H - r, 90), (r, r, 180)):
        for k in range(n + 1):
            a = math.radians(a0 + 90 * k / n)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts

def write_outputs(board, plane, silkT, silkB):
    os.makedirs(OUT, exist_ok=True)
    files = []
    def path(suffix):
        p = os.path.join(OUT, NAME + suffix)
        files.append(p)
        return p
    for layer, func, suf in (("T", "Copper,L1,Top", "-F_Cu.gtl"), ("B", "Copper,L2,Bot", "-B_Cu.gbl")):
        g = Gerber(func)
        for r in (board.pourT if layer == "T" else board.pourB):
                g.region([(r[0], r[1]), (r[2], r[1]), (r[2], r[3]), (r[0], r[3])])
        for p in board.pads:
            if layer in p.layers:
                g.flash_pad(p)
        for (l, ax, ay, bx, by, w, net) in board.tracks:
            if l == layer:
                g.line(ax, ay, bx, by, w)
        for (x, y, net) in board.vias:
            g.flash_circle(x, y, VIA_D)
        g.write(path(suf))
    for layer, func, suf in (("T", "Soldermask,Top", "-F_Mask.gts"), ("B", "Soldermask,Bot", "-B_Mask.gbs")):
        g = Gerber(func)
        for p in board.pads:
            if layer in p.layers:
                g.flash_pad(p, 0.05)
        g.write(path(suf))
    g = Gerber("Paste,Top")
    for p in board.pads:
        fp = FP[[x for x in PARTS if x[0] == p.ref][0][1]]
        if not p.drill and not fp.get("nopaste"):
            g.flash_pad(p)
    g.write(path("-F_Paste.gtp"))
    for segs, func, suf in ((silkT, "Legend,Top", "-F_Silkscreen.gto"), (silkB, "Legend,Bot", "-B_Silkscreen.gbo")):
        g = Gerber(func)
        for a, b in segs:
            g.line(a[0], a[1], b[0], b[1], 0.15)
        g.write(path(suf))
    g = Gerber("Profile,NP")
    pts = outline_pts()
    for a, b in zip(pts, pts[1:] + [pts[0]]):
        g.line(a[0], a[1], b[0], b[1], 0.1)
    g.write(path("-Edge_Cuts.gm1"))
    # percages
    pth = {}
    for p in board.pads:
        if p.drill:
            pth.setdefault(p.drill, []).append((p.x, p.y))
    for (x, y, n) in board.vias:
        pth.setdefault(VIA_DRILL, []).append((x, y))
    for holes, suf, plated in ((pth, "-PTH.drl", True), ({HOLE_D: HOLES}, "-NPTH.drl", False)):
        lines = ["M48", "; %s %s" % (NAME, "PTH" if plated else "NPTH"),
                 "; #@! TF.FileFunction,%s,1,2,%s" % ("Plated" if plated else "NonPlated", "PTH" if plated else "NPTH"),
                 "FMAT,2", "METRIC"]
        tools = sorted(holes)
        for k, d in enumerate(tools):
            lines.append("T%dC%.3f" % (k + 1, d))
        lines += ["%", "G90", "G05"]
        for k, d in enumerate(tools):
            lines.append("T%d" % (k + 1))
            for x, y in holes[d]:
                lines.append("X%.3fY%.3f" % (x, y))
        lines.append("M30")
        with open(path(suf), "w", newline="\n") as f:
            f.write("\n".join(lines) + "\n")
    zp = os.path.join(OUT, NAME + "_GERBER_JLCPCB.zip")
    with zipfile.ZipFile(zp, "w", zipfile.ZIP_DEFLATED) as z:
        for fpath in files:
            z.write(fpath, os.path.basename(fpath))
    # BOM + CPL (format JLCPCB). La SuperMini et le cavalier ne sont pas dans la pose.
    groups = {}
    for ref, fp, px, py, r, val, mpn, lcsc, nets in PARTS:
        if ref == "U1" or fp == "SJ":
            continue
        groups.setdefault((val, fp, mpn, lcsc), []).append(ref)
    with open(os.path.join(OUT, NAME + "_BOM_JLCPCB.csv"), "w", newline="", encoding="utf-8") as f:
        wr = csv.writer(f)
        wr.writerow(["Comment", "Designator", "Footprint", "LCSC Part #", "Manufacturer Part"])
        for (val, fp, mpn, lcsc), refs in sorted(groups.items(), key=lambda kv: kv[1][0]):
            wr.writerow([val, ",".join(refs), fp, lcsc, mpn])
    with open(os.path.join(OUT, NAME + "_CPL_JLCPCB.csv"), "w", newline="", encoding="utf-8") as f:
        wr = csv.writer(f)
        wr.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
        for ref, fp, px, py, r, val, mpn, lcsc, nets in PARTS:
            if ref == "U1" or fp == "SJ":
                continue
            if fp.startswith("JST"):
                # centre du corps du connecteur
                b = FP[fp]["body"]
                cx, cy = rot((b[0] + b[2]) / 2, (b[1] + b[3]) / 2, r)
                wr.writerow([ref, "%.3fmm" % (px + cx), "%.3fmm" % (py + cy), "Top", r])
            else:
                wr.writerow([ref, "%.3fmm" % px, "%.3fmm" % py, "Top", r])
    return zp

# ============================ EXPORT KICAD (import EasyEDA Pro) ==========
def write_kicad(board, silkT, silkB):
    nets = sorted(set(p.net for p in board.pads if p.net))
    nid = {n: k + 1 for k, n in enumerate(nets)}
    def ky(y): return round(H - y, 4)
    def netref(n): return '(net %d "%s")' % (nid[n], n) if n else ""
    L = ['(kicad_pcb (version 20211014) (generator gen_pcb)',
         '  (general (thickness 1.6))', '  (paper "A4")',
         '  (layers (0 "F.Cu" signal) (31 "B.Cu" signal) (32 "B.Adhes" user "B.Adhesive") (33 "F.Adhes" user "F.Adhesive")',
         '    (34 "B.Paste" user) (35 "F.Paste" user) (36 "B.SilkS" user "B.Silkscreen") (37 "F.SilkS" user "F.Silkscreen")',
         '    (38 "B.Mask" user) (39 "F.Mask" user) (44 "Edge.Cuts" user) (46 "B.CrtYd" user "B.Courtyard")',
         '    (47 "F.CrtYd" user "F.Courtyard") (48 "B.Fab" user) (49 "F.Fab" user))',
         '  (setup (pad_to_mask_clearance 0.05))',
         '  (net 0 "")']
    for n in nets:
        L.append('  (net %d "%s")' % (nid[n], n))
    for ref, fp, px, py, r, val, mpn, lcsc, pnets in PARTS:
        f = FP[fp]
        L.append('  (footprint "MiniTiagDash:%s" (layer "F.Cu") (at %.4f %.4f %d)' % (fp, px, ky(py), r))
        L.append('    (property "LCSC" "%s") (property "MPN" "%s")' % (lcsc, mpn))
        L.append('    (fp_text reference "%s" (at 0 0 %d) (layer "F.Fab") (effects (font (size 0.8 0.8) (thickness 0.12))))' % (ref, r))
        L.append('    (fp_text value "%s" (at 0 1.5 %d) (layer "F.Fab") (effects (font (size 0.6 0.6) (thickness 0.1))))' % (val, r))
        b = f.get("body")
        if b:
            L.append('    (fp_rect (start %.3f %.3f) (end %.3f %.3f) (layer "F.CrtYd") (width 0.05) (fill none))' %
                     (b[0] - 0.25, -b[3] - 0.25, b[2] + 0.25, -b[1] + 0.25))
        for (n, x, y, w, h, shape, drill) in f["pads"]:
            net = pnets.get(n)
            kshape = {"R": "rect", "C": "circle", "O": "oval"}[shape]
            if drill:
                L.append('    (pad "%s" thru_hole %s (at %.4f %.4f %d) (size %.3f %.3f) (drill %.3f) (layers *.Cu *.Mask) %s)' %
                         (n, kshape, x, -y, r, w, h, drill, netref(net)))
            else:
                lay = '"F.Cu" "F.Mask"' if f.get("nopaste") else '"F.Cu" "F.Paste" "F.Mask"'
                L.append('    (pad "%s" smd %s (at %.4f %.4f %d) (size %.3f %.3f) (layers %s) %s)' %
                         (n, kshape, x, -y, r, w, h, lay, netref(net)))
        L.append('  )')
    for k, (hx, hy) in enumerate(HOLES):
        L.append('  (footprint "MiniTiagDash:Trou_M2" (layer "F.Cu") (at %.4f %.4f)' % (hx, ky(hy)))
        L.append('    (fp_text reference "H%d" (at 0 2.5) (layer "F.Fab") (effects (font (size 0.8 0.8) (thickness 0.12))))' % (k + 1))
        L.append('    (fp_text value "M2" (at 0 -2.5) (layer "F.Fab") (effects (font (size 0.8 0.8) (thickness 0.12))))')
        L.append('    (pad "" np_thru_hole circle (at 0 0) (size %.2f %.2f) (drill %.2f) (layers *.Cu *.Mask))' % (HOLE_D, HOLE_D, HOLE_D))
        L.append('  )')
    pts = outline_pts()
    for a, b in zip(pts, pts[1:] + [pts[0]]):
        L.append('  (gr_line (start %.4f %.4f) (end %.4f %.4f) (layer "Edge.Cuts") (width 0.1))' % (a[0], ky(a[1]), b[0], ky(b[1])))
    for segs, lay in ((silkT, "F.SilkS"), (silkB, "B.SilkS")):
        for a, b in segs:
            L.append('  (gr_line (start %.4f %.4f) (end %.4f %.4f) (layer "%s") (width 0.15))' % (a[0], ky(a[1]), b[0], ky(b[1]), lay))
    for (l, ax, ay, bx, by, w, net) in board.tracks:
        L.append('  (segment (start %.4f %.4f) (end %.4f %.4f) (width %.3f) (layer "%s") (net %d))' %
                 (ax, ky(ay), bx, ky(by), w, "F.Cu" if l == "T" else "B.Cu", nid[net]))
    for (x, y, net) in board.vias:
        L.append('  (via (at %.4f %.4f) (size %.2f) (drill %.2f) (layers "F.Cu" "B.Cu") (net %d))' % (x, ky(y), VIA_D, VIA_DRILL, nid[net]))
    ins = [(x, y) for x, y in outline_pts()]
    poly = " ".join("(xy %.4f %.4f)" % (x, ky(y)) for x, y in ins)
    for lay in ("F.Cu", "B.Cu"):
        L.append('  (zone (net %d) (net_name "GND") (layer "%s") (hatch edge 0.508) (priority 0)' % (nid["GND"], lay))
        L.append('    (connect_pads (clearance %.2f)) (min_thickness 0.25)' % PLANE_CLR)
        L.append('    (fill yes (thermal_gap %.2f) (thermal_bridge_width 0.5)) (polygon (pts %s)))' % (PLANE_CLR, poly))
    for k in KEEPOUT:
        kp = " ".join("(xy %.4f %.4f)" % (x, ky(y)) for x, y in ((k[0], k[1]), (k[2], k[1]), (k[2], k[3]), (k[0], k[3])))
        L.append('  (zone (net 0) (net_name "") (layers "F&B.Cu") (name "ANTENNE") (hatch edge 0.508)')
        L.append('    (connect_pads (clearance 0)) (min_thickness 0.25)')
        L.append('    (keepout (tracks not_allowed) (vias not_allowed) (pads not_allowed) (copperpour not_allowed) (footprints allowed))')
        L.append('    (fill (thermal_gap 0.5) (thermal_bridge_width 0.5)) (polygon (pts %s)))' % kp)
    L.append(')')
    p = os.path.join(OUT, NAME + ".kicad_pcb")
    with open(p, "w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(L) + "\n")
    return p

# ============================ APERCU SVG =================================
def svg(board, plane, silkT, silkB, path, side="top"):
    S = 20.0
    def X(x): return (x if side == "top" else W - x) * S + 20
    def Y(y): return (H - y) * S + 20
    o = ['<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d">' %
         (W * S + 40, H * S + 40, W * S + 40, H * S + 40),
         '<rect width="100%" height="100%" fill="#1d1f24"/>']
    pts = outline_pts()
    o.append('<polygon points="%s" fill="#0d4f2c" stroke="#e8e8e8" stroke-width="2"/>' %
             " ".join("%.1f,%.1f" % (X(x), Y(y)) for x, y in pts))
    def layer_draw(layer, col, op):
        g = ['<g fill="%s" stroke="%s" opacity="%s">' % (col, col, op)]
        for r in (board.pourT if layer == "T" else board.pourB):
                g.append('<rect x="%.2f" y="%.2f" width="%.2f" height="%.2f" stroke="none" fill-opacity="0.45"/>' %
                         (min(X(r[0]), X(r[2])), Y(r[3]), abs(X(r[2]) - X(r[0])), Y(r[1]) - Y(r[3])))
        for (l, ax, ay, bx, by, w, net) in board.tracks:
            if l == layer:
                g.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke-width="%.1f" stroke-linecap="round"/>' %
                         (X(ax), Y(ay), X(bx), Y(by), w * S))
        for p in board.pads:
            if layer in p.layers:
                if p.shape == "C":
                    g.append('<circle cx="%.1f" cy="%.1f" r="%.1f" stroke="none"/>' % (X(p.x), Y(p.y), p.w / 2 * S))
                else:
                    rr = min(p.w, p.h) / 2 * S if p.shape == "O" else 0
                    g.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" rx="%.1f" stroke="none"/>' %
                             (X(p.x) - p.w / 2 * S, Y(p.y) - p.h / 2 * S, p.w * S, p.h * S, rr))
        for (x, y, n) in board.vias:
            g.append('<circle cx="%.1f" cy="%.1f" r="%.1f" stroke="none"/>' % (X(x), Y(y), VIA_D / 2 * S))
        g.append("</g>")
        return g
    if side == "top":
        o += layer_draw("B", "#3f7fd0", "0.45")
        o += layer_draw("T", "#d8463c", "0.95")
    else:
        o += layer_draw("T", "#d8463c", "0.25")
        o += layer_draw("B", "#3f7fd0", "0.95")
    for p in board.pads:
        if p.drill:
            o.append('<circle cx="%.1f" cy="%.1f" r="%.1f" fill="#1d1f24"/>' % (X(p.x), Y(p.y), p.drill / 2 * S))
    for (x, y, n) in board.vias:
        o.append('<circle cx="%.1f" cy="%.1f" r="%.1f" fill="#1d1f24"/>' % (X(x), Y(y), VIA_DRILL / 2 * S))
    for x, y in HOLES:
        o.append('<circle cx="%.1f" cy="%.1f" r="%.1f" fill="#1d1f24" stroke="#999" stroke-width="1"/>' %
                 (X(x), Y(y), HOLE_D / 2 * S))
    for a, b in (silkT if side == "top" else silkB):
        o.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="#f4f4f4" stroke-width="3" stroke-linecap="round"/>' %
                 (X(a[0]), Y(a[1]), X(b[0]), Y(b[1])))
    if side == "top":
        for ref, fp, px, py, r, *_ in PARTS:
            if fp in ("SJ",):
                continue
            o.append('<text x="%.1f" y="%.1f" font-family="Arial" font-size="13" fill="#ffd34d" text-anchor="middle" '
                     'dominant-baseline="middle" font-weight="bold">%s</text>' % (X(px), Y(py), ref))
    o.append("</svg>")
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(o))

# ============================ CONTROLES DE PLACEMENT =====================
def check_placement(board):
    errs = []
    # aucun composant sous la SuperMini
    for ref, fp, px, py, r, *_ in PARTS:
        if ref == "U1":
            continue
        b = FP[fp].get("body") or (-0.6, -0.6, 0.6, 0.6)
        pts = [rot(b[0], b[1], r), rot(b[2], b[3], r)]
        xs = [px + p[0] for p in pts]
        ys = [py + p[1] for p in pts]
        x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
        m = MODULE_AREA
        if x0 < m[2] and x1 > m[0] and y0 < m[3] and y1 > m[1]:
            errs.append("%s sous la SuperMini" % ref)
        if x0 < 0 or y0 < 0 or x1 > W or y1 > H:
            errs.append("%s deborde de la carte" % ref)
        for hx, hy in HOLES:
            if pt_box(hx, hy, x0, y0, x1, y1) < 1.9:
                errs.append("%s gene la vis en (%.1f, %.1f)" % (ref, hx, hy))
    # corps des composants qui se touchent
    boxes = []
    for ref, fp, px, py, r, *_ in PARTS:
        b = FP[fp].get("body")
        if ref == "U1" or b is None:
            continue
        pts = [rot(b[0], b[1], r), rot(b[2], b[3], r)]
        boxes.append((ref, px + min(p[0] for p in pts), py + min(p[1] for p in pts),
                      px + max(p[0] for p in pts), py + max(p[1] for p in pts)))
    for a in range(len(boxes)):
        for b in range(a + 1, len(boxes)):
            A, B = boxes[a], boxes[b]
            gx = max(A[1] - B[3], B[1] - A[3])
            gy = max(A[2] - B[4], B[2] - A[4])
            if max(gx, gy) < 0.2:
                errs.append("%s et %s trop proches (%.2f mm)" % (A[0], B[0], max(gx, gy)))
    return errs

def main():
    t0 = time.time()
    board0 = Board()
    pe = check_placement(board0)
    for e in pe:
        print("PLACEMENT:", e)
    board = route_all()
    nst = make_planes(board)
    plane = None
    silkT = clip_silk(silk_top(board), board.pads, "T")
    silkB = clip_silk(silk_bottom(board), board.pads, "B")
    errs = drc(board, plane)
    print("pistes %d, vias %d (dont %d de couture), plans %d+%d rectangles" %
          (len(board.tracks), len(board.vias), nst, len(board.pourT), len(board.pourB)))
    if errs:
        print("DRC : %d erreur(s)" % len(errs))
        for e in errs[:60]:
            print("  ", e)
    else:
        print("DRC : 0 erreur")
    os.makedirs(OUT, exist_ok=True)
    zp = write_outputs(board, plane, silkT, silkB)
    write_kicad(board, silkT, silkB)
    svg(board, plane, silkT, silkB, os.path.join(OUT, NAME + "_dessus.svg"), "top")
    svg(board, plane, silkT, silkB, os.path.join(OUT, NAME + "_dessous.svg"), "bottom")
    print("fichiers dans", OUT, "(%.1f s)" % (time.time() - t0))
    return 0 if not errs and not pe else 1

if __name__ == "__main__":
    sys.exit(main())
