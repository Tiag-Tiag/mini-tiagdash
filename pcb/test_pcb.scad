// =====================================================================
//  Mini TiagDash - carte 36 x 34 : piece de TEST des fixations (5 min)
//  Une plaque fine + les 3 colonnes de vissage, exactement comme dans
//  un futur boitier. Sert a valider : entraxe des trous, vis M2 auto-
//  taraudeuses dans le PLA, hauteur sous la carte (soudures du dessous).
//  F6 puis F7 -> test_pcb.stl
// =====================================================================
W = 36;  H = 34;  r = 1.0;           // carte (coins arrondis 1 mm)
holes = [[2.2, 2.2], [W - 2.2, 2.2], [W - 2.2, H - 2.2]];
boss_d  = 5.4;     // colonne
pilot_d = 1.6;     // avant-trou pour vis M2 auto-taraudeuse (M2 x 6)
boss_h  = 3.0;     // espace sous la carte (pattes traversantes coupees a 1.5 mm)
plate_t = 1.0;
clr     = 0.3;     // jeu autour de la carte
$fn = 48;

module rrect(w, h, rr, t) {
    hull() for (x = [rr, w - rr], y = [rr, h - rr]) translate([x, y, 0]) cylinder(r = rr, h = t);
}

difference() {
    union() {
        // plaque ajouree + cadre qui montre le contour de la carte
        difference() {
            translate([-clr - 1.2, -clr - 1.2, 0]) rrect(W + 2 * clr + 2.4, H + 2 * clr + 2.4, r + 1.2, plate_t);
            translate([4, 4, -1]) rrect(W - 8, H - 8, 1, plate_t + 2);
        }
        difference() {   // petit rebord : la carte se pose dedans
            translate([-clr - 1.2, -clr - 1.2, 0]) rrect(W + 2 * clr + 2.4, H + 2 * clr + 2.4, r + 1.2, plate_t + boss_h + 1.0);
            translate([-clr, -clr, plate_t]) rrect(W + 2 * clr, H + 2 * clr, r + clr, 20);
        }
        for (p = holes) translate([p[0], p[1], 0]) cylinder(d = boss_d, h = plate_t + boss_h);
        // repere de la prise USB-C (cote gauche, en haut)
        translate([-clr - 1.6, 24.5 - 6.5, 0]) cube([1.0, 13.0, plate_t + boss_h + 1.6]);
    }
    for (p = holes) translate([p[0], p[1], 0.6]) cylinder(d = pilot_d, h = 20);
    // fenetre pour le cable USB-C, centree sur la SuperMini (y = 24.5)
    translate([-clr - 2, 24.5 - 4.8, plate_t + boss_h - 0.5]) cube([4, 9.6, 10]);
}
