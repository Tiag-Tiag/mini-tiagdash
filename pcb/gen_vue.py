# -*- coding: utf-8 -*-
"""
Vue eclatee 3D de la carte Mini TiagDash (OpenSCAD).
    python gen_vue.py            -> out/vue_eclatee.scad (+ vue_montee.scad)
Les PNG sont rendus ensuite avec OpenSCAD (voir LISEZMOI).
"""
import os, math
import gen_pcb as P

T = 1.6  # epaisseur carte

# hauteur et couleur de chaque type de boitier
STYLE = {
    "R0603": (0.5, [0.08, 0.08, 0.08]), "C0603": (0.8, [0.72, 0.58, 0.40]),
    "C0805": (1.25, [0.72, 0.58, 0.40]), "C1206": (1.6, [0.72, 0.58, 0.40]),
    "SMA": (2.3, [0.10, 0.10, 0.10]), "SOD123": (1.1, [0.10, 0.10, 0.10]),
    "IND4030": (3.0, [0.35, 0.35, 0.37]), "TSOT26": (1.0, [0.15, 0.15, 0.15]),
    "SOT235": (1.1, [0.15, 0.15, 0.15]), "SOT23": (1.1, [0.15, 0.15, 0.15]),
    "SOIC8": (1.75, [0.15, 0.15, 0.15]),
    "JST2": (6.0, [0.95, 0.93, 0.86]), "JST3": (6.0, [0.95, 0.93, 0.86]), "JST4": (6.0, [0.95, 0.93, 0.86]),
}
# ecartement vertical en vue eclatee
LIFT = {"U1": 16.0, "JST": 11.0, "SMD": 0.0, "VIS": 26.0}

def body_box(fp, px, py, r):
    b = P.FP[fp]["body"]
    pts = [P.rot(b[0], b[1], r), P.rot(b[2], b[3], r)]
    return (px + min(p[0] for p in pts), py + min(p[1] for p in pts),
            px + max(p[0] for p in pts), py + max(p[1] for p in pts))

def scad(board, silk, exploded):
    L = ["// genere par gen_vue.py", "$fn = 20;",
         "module seg(a, b, w, h) { hull() { translate([a[0], a[1], 0]) cylinder(d = w, h = h);"
         " translate([b[0], b[1], 0]) cylinder(d = w, h = h); } }"]
    # --- carte : verre-epoxy vert, pistes cuivre sous vernis, pastilles dorees, serigraphie
    pts = P.outline_pts()
    poly = ", ".join("[%.3f, %.3f]" % p for p in pts)
    L.append("color([0.05, 0.35, 0.18]) difference() { linear_extrude(%.2f) polygon([%s]);" % (T, poly))
    for p in board.pads:
        if p.drill:
            L.append("  translate([%.3f, %.3f, -1]) cylinder(d = %.2f, h = 4);" % (p.x, p.y, p.drill))
    for x, y in P.HOLES:
        L.append("  translate([%.3f, %.3f, -1]) cylinder(d = %.2f, h = 4);" % (x, y, P.HOLE_D))
    L.append("}")
    L.append("color([0.12, 0.55, 0.30]) union() {")
    for (l, ax, ay, bx, by, w, net) in board.tracks:
        if l == "T":
            L.append("  translate([0, 0, %.2f]) seg([%.3f, %.3f], [%.3f, %.3f], %.3f, 0.04);" % (T, ax, ay, bx, by, w))
    L.append("}")
    L.append("color([0.85, 0.68, 0.25]) union() {")
    for p in board.pads:
        if "T" in p.layers:
            if p.shape == "C":
                L.append("  translate([%.3f, %.3f, %.2f]) difference() { cylinder(d = %.3f, h = 0.06);"
                         " translate([0, 0, -1]) cylinder(d = %.3f, h = 3); }" % (p.x, p.y, T, p.w, p.drill or 0.01))
            else:
                L.append("  translate([%.3f, %.3f, %.2f]) difference() { cube([%.3f, %.3f, 0.06]);"
                         " translate([%.3f, %.3f, -1]) cylinder(d = %.3f, h = 3); }" %
                         (p.x - p.w / 2, p.y - p.h / 2, T, p.w, p.h, p.w / 2, p.h / 2, p.drill or 0.01))
    for (x, y, n) in board.vias:
        L.append("  translate([%.3f, %.3f, %.2f]) difference() { cylinder(d = %.2f, h = 0.05);"
                 " translate([0, 0, -1]) cylinder(d = %.2f, h = 3); }" % (x, y, T, P.VIA_D, P.VIA_DRILL))
    L.append("}")
    L.append("color([0.97, 0.97, 0.97]) union() {")
    for a, b in silk:
        L.append("  translate([0, 0, %.2f]) seg([%.3f, %.3f], [%.3f, %.3f], 0.15, 0.07);" % (T, a[0], a[1], b[0], b[1]))
    L.append("}")

    # --- composants CMS (soudes sur la carte)
    for ref, fp, px, py, r, val, *_ in P.PARTS:
        if ref == "U1" or fp not in STYLE:
            continue
        h, col = STYLE[fp]
        x0, y0, x1, y1 = body_box(fp, px, py, r)
        jst = fp.startswith("JST")
        z = T + (LIFT["JST"] if jst else LIFT["SMD"]) * exploded
        L.append("color(%s) translate([%.3f, %.3f, %.3f]) cube([%.3f, %.3f, %.3f]);" %
                 (col, x0, y0, z, x1 - x0, y1 - y0, h))
        if fp.startswith("C") and fp != "C3SM" or fp == "R0603":
            # extremites metalliques des passifs
            w = (x1 - x0) if r % 180 == 0 else (y1 - y0)
            e = min(0.35, w * 0.22)
            for s in (-1, 1):
                if r % 180 == 0:
                    ex = (x0 if s < 0 else x1 - e)
                    L.append("color([0.80, 0.80, 0.82]) translate([%.3f, %.3f, %.3f]) cube([%.3f, %.3f, %.3f]);" %
                             (ex, y0, z, e, y1 - y0, h + 0.01))
                else:
                    ey = (y0 if s < 0 else y1 - e)
                    L.append("color([0.80, 0.80, 0.82]) translate([%.3f, %.3f, %.3f]) cube([%.3f, %.3f, %.3f]);" %
                             (x0, ey, z, x1 - x0, e, h + 0.01))
        if jst:
            # ouverture + broches
            n = int(fp[3])
            for p in board.pads:
                if p.ref == ref:
                    L.append("color([0.85, 0.75, 0.35]) translate([%.3f, %.3f, %.3f]) cube([0.5, 0.5, %.3f]);" %
                             (p.x - 0.25, p.y - 0.25, z - 3.2, h + 3.0))
            L.append("color([0.35, 0.33, 0.30]) translate([%.3f, %.3f, %.3f]) cube([%.3f, %.3f, 0.6]);" %
                     (x0 + 0.5, y0 + 0.5, z + h - 0.5, x1 - x0 - 1.0, y1 - y0 - 1.0))
        if fp in ("SOIC8", "TSOT26", "SOT235", "SOT23"):
            # pattes
            for p in board.pads:
                if p.ref == ref:
                    L.append("color([0.80, 0.80, 0.82]) translate([%.3f, %.3f, %.3f]) cube([%.3f, %.3f, 0.25]);" %
                             (p.x - min(p.w, p.h) * 0.3, p.y - min(p.w, p.h) * 0.3, z, min(p.w, p.h) * 0.6, min(p.w, p.h) * 0.6))
        # repere
        L.append("color([1, 0.85, 0.2]) translate([%.3f, %.3f, %.3f]) linear_extrude(0.05) "
                 "text(\"%s\", size = 0.9, halign = \"center\", valign = \"center\", font = \"Liberation Sans:style=Bold\");" %
                 ((x0 + x1) / 2, (y0 + y1) / 2, z + h + 0.02, ref))

    # --- SuperMini : PCB bleu, puce, USB-C, antenne, boutons, 16 picots
    u = [x for x in P.PARTS if x[0] == "U1"][0]
    ux, uy = u[2], u[3]
    b = P.FP["C3SM"]["body"]
    z = T + 0.0 + LIFT["U1"] * exploded
    x0, y0, x1, y1 = ux + b[0], uy + b[1], ux + b[2], uy + b[3]
    L.append("color([0.10, 0.20, 0.55]) difference() { translate([%.3f, %.3f, %.3f]) cube([%.3f, %.3f, 1.0]);" %
             (x0, y0, z, x1 - x0, y1 - y0))
    for p in board.pads:
        if p.ref == "U1":
            L.append("  translate([%.3f, %.3f, %.3f]) cylinder(d = 1.0, h = 3);" % (p.x, p.y, z - 1))
    L.append("}")
    L.append("color([0.12, 0.12, 0.12]) translate([%.3f, %.3f, %.3f]) cube([5, 5, 0.9]);" % (ux - 1.5, uy - 2.5, z + 1.0))
    L.append("color([0.78, 0.78, 0.80]) translate([%.3f, %.3f, %.3f]) cube([7.4, 9.0, 3.2]);" % (x0 - 0.6, uy - 4.5, z + 1.0))
    L.append("color([0.95, 0.95, 0.95]) translate([%.3f, %.3f, %.3f]) cube([3.0, 1.6, 1.0]);" % (x1 - 4.0, uy - 0.8, z + 1.0))
    for dy in (-6.0, 4.0):
        L.append("color([0.85, 0.85, 0.85]) translate([%.3f, %.3f, %.3f]) cube([3.0, 2.0, 1.5]);" % (x0 + 8.0, uy + dy, z + 1.0))
    L.append("color([1, 1, 1]) translate([%.3f, %.3f, %.3f]) linear_extrude(0.05) "
             "text(\"ESP32-C3 SuperMini\", size = 1.2, halign = \"center\", font = \"Liberation Sans:style=Bold\");" %
             (ux - 1.0, uy + 5.6, z + 1.02))
    for p in board.pads:
        if p.ref == "U1":
            L.append("color([0.85, 0.75, 0.35]) translate([%.3f, %.3f, %.3f]) cube([0.64, 0.64, %.3f]);" %
                     (p.x - 0.32, p.y - 0.32, T - 1.6 + (0 if not exploded else 3.0), (z + 1.0) - (T - 1.6) - (0 if not exploded else 3.0)))

    # --- vis M2 x 6
    for x, y in P.HOLES:
        z = T + LIFT["VIS"] * exploded
        L.append("color([0.70, 0.70, 0.72]) translate([%.3f, %.3f, %.3f]) union() { cylinder(d = 3.8, h = 1.3);"
                 " translate([0, 0, -6]) cylinder(d = 2.0, h = 6); }" % (x, y, z))
    return "\n".join(L) + "\n"

def main():
    board = P.route_all()
    P.make_planes(board)
    silk = P.clip_silk(P.silk_top(board), board.pads, "T")
    for name, ex in (("vue_eclatee", 1), ("vue_montee", 0)):
        with open(os.path.join(P.OUT, name + ".scad"), "w", encoding="utf-8") as f:
            f.write(scad(board, silk, ex))
    print("ok")

if __name__ == "__main__":
    main()
