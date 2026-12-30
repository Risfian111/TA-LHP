"""Definisi tunggal model termal V2: konfigurasi, benda, material, kontak, syarat batas, sumber panas.
Dipakai oleh FVM dan FEM. Kedua solver berbagi definisi ini saja; mesh, diskretisasi, dan penyelesai linearnya terpisah.
Koordinat subrakitan CAD dalam mm: x sepanjang deret sel, y ke atas, z melintang."""
import copy, json, os
import numpy as np

V2 = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); BASE = os.path.dirname(V2)
FLOOR, WOUT, WIN, PART, RING, LID, PIPE, GAP, SIDE, ENDL, ENDR, HEAD, SLOT, JEV, JEVE, JCC, JCCE, APIPE, TERM, CABLE, LIQ = range(7, 28)
NB = 28; SIGMA = 5.670374e-8
NAMA = {**{i: "Battery_Cell_%02d" % i for i in range(1, 7)}, FLOOR: "Cu_Lantai", WOUT: "Cu_Dinding_Luar", WIN: "Cu_Dinding_Dalam", PART: "Cu_Sekat", RING: "Cu_Cincin_Atas", LID: "Cu_Tutup",
        PIPE: "Cu_Pipa_Sumbu", GAP: "Udara_Antarsel", SIDE: "Udara_Samping_Sel", ENDL: "Udara_Ujung_Kiri", ENDR: "Udara_Ujung_Kanan", HEAD: "Udara_Atas_Sel", SLOT: "Udara_Celah_Tutup",
        JEV: "Udara_Jaket_Evaporator", JEVE: "Udara_Jaket_Evaporator_Ujung", JCC: "Udara_Kompensasi", JCCE: "Udara_Kompensasi_Ujung", APIPE: "Udara_Dalam_Pipa", TERM: "Terminal", CABLE: "Kabel_AWG10", LIQ: "Cairan_Jaket"}
SEL = list(range(1, 7)); CU = [FLOOR, WOUT, WIN, PART, RING, LID, PIPE]; UDARA = [GAP, SIDE, ENDL, ENDR, HEAD, SLOT, JEV, JEVE, JCC, JCCE, APIPE]; RUANG = [GAP, SIDE, ENDL, ENDR]


def konfigurasi(ubah=None):
    """Baca konfigurasi pusat, lalu terapkan perubahan {'geometri.celah': 16.0}."""
    c = json.load(open(os.path.join(V2, "config", "thermal_v2.json"), encoding="utf-8")); c = copy.deepcopy(c)
    for k, v in (ubah or {}).items():
        d = c; q = k.split(".")
        for a in q[:-1]: d = d.setdefault(a, {})
        d[q[-1]] = v
    return c


class Geo:
    """Besaran turunan geometri (mm)."""

    def __init__(self, c):
        g = c["geometri"]; self.g = g; self.t = t = g["tebal"]; self.X, self.Z = g["luar_x"] / 2, g["luar_z"] / 2; self.cx, self.cz = g["ruang_x"] / 2, g["ruang_z"] / 2
        self.x0 = [g["sel_x0"] + (g["sel_x"] + g["celah"]) * i for i in range(6)]; self.x1 = [x + g["sel_x"] for x in self.x0]; self.s0 = g["sekat_x0"]; self.s1 = self.s0 + t
        self.ytop = g["ruang_y"] + t; self.H = g["ruang_y"]; self.hs = g["sel_y"]; self.zs = g["sel_z"] / 2; wz = self.cz + t
        self.pipa = [(y, s * (wz + g["pipa_jarak_dinding_dalam"])) for y, s in g.get("pipa_y_sisi", [])]; self.ro, self.ri = g["pipa_r_luar"], g["pipa_r_dalam"]
        self.lubang = (g["lubang_y"], g["lubang_sisi"] * (wz + g["lubang_jarak_dinding_dalam"])) if g.get("lubang_r") and self.pipa else None; self.rl = g.get("lubang_r") or 0.0
        if self.x1[-1] > self.cx or self.x0[0] < -self.cx: raise ValueError("Sel keluar dari ruang baterai")
        self.L = dict(antarsel=g["celah"], samping=self.cz - self.zs, ujung_kiri=self.x0[0] + self.cx, ujung_kanan=self.cx - self.x1[-1], atas=self.H - self.hs, jaket=self.Z - t - wz, jaket_ujung=self.X - t - self.cx - t, pipa=2 * self.ri)
        a = np.pi * (self.ro ** 2 - self.ri ** 2); w = self.ro - self.ri; self.so = a / (4 * w) + w; self.si = self.so - 2 * w; self.sl = np.sqrt(np.pi) * self.rl   # pipa persegi setara: luas tembaga dan tebal dinding sama
        self.v_sel = g["sel_x"] * g["sel_y"] * g["sel_z"] * 1e-9
        self.px = sorted({-self.X, -self.X + t, -self.cx - t, -self.cx, self.cx, self.cx + t, self.X - t, self.X, self.s0, self.s1, *self.x0, *self.x1} | ({g["pipa_x0"]} if self.pipa else set()))
        self.py = [-t, 0.0, self.hs, self.H, self.ytop]; self.pz = sorted({-self.Z, -self.Z + t, -wz, -self.cz, -self.zs, self.zs, self.cz, wz, self.Z - t, self.Z, g["tutup_z0"], g["tutup_z1"]})


def tanda_pipa(G, y, z):
    """Untuk grid Cartesian: 0 bukan pipa, 1 dinding pipa, 2 rongga pipa, 3 lubang sekat tanpa pipa."""
    q = np.zeros(np.broadcast(y, z).shape, np.int8)
    for a, b in G.pipa: d = np.maximum(abs(y - a), abs(z - b)); q[d < G.so / 2] = 1; q[d < G.si / 2] = 2
    if G.lubang: d = np.maximum(abs(y - G.lubang[0]), abs(z - G.lubang[1])); q[d < G.sl / 2] = 3
    return q


def benda(G, x, y, z, q, detail=False, cair=None):
    """Nomor benda pada titik (x, y, z). q = tanda pipa pada bidang y-z."""
    g, t = G.g, G.t; x, y, z, q = np.broadcast_arrays(x, y, z, q); ax, az = abs(x), abs(z); ev = x < G.s0; b = np.where(ev, JEV, JCC).astype(np.int8)
    b[(ax > G.cx + t) & (az < G.cz + t)] += 1                                          # JEVE / JCCE
    if cair: b[np.isin(b, (JEV, JEVE)) & (y < cair)] = LIQ
    p = ev & (x > g["pipa_x0"]); b[p & (q == 1)] = PIPE; b[p & (q == 2)] = LIQ if cair and cair > 90 else APIPE
    s = (x > G.s0) & (x < G.s1) & (az > G.cz + t); b[s] = PART; b[s & (q >= 2)] = APIPE
    b[(ax < G.cx + t) & (az < G.cz + t)] = WIN
    r = (ax < G.cx) & (az < G.cz) & (y > 0) & (y < G.H); b[r] = GAP; b[r & (x < G.x0[0])] = ENDL; b[r & (x > G.x1[-1])] = ENDR; b[r & (az > G.zs)] = SIDE; b[r & (y > G.hs)] = HEAD
    k = r & (az < G.zs) & (y < G.hs)
    for i in range(6): b[k & (x > G.x0[i]) & (x < G.x1[i])] = i + 1
    b[(ax > G.X - t) | (az > G.Z - t)] = WOUT; b[y < 0] = FLOOR; a = y > G.H; b[a] = RING
    o = a & (ax < G.cx) & (az < G.cz); b[o] = SLOT; b[o & (z > g["tutup_z0"]) & (z < g["tutup_z1"])] = LID
    if detail:
        for x0, x1, y0, y1, z0, z1, i in detail_kotak(G): b[(x > x0) & (x < x1) & (y > y0) & (y < y1) & (z > z0) & (z < z1)] = i
    return b


def detail_kotak(G):
    """Terminal (balok setara dari CAD) dan kabel AWG 10 antarsel (penampang tembaga 5,26 mm2, jalur skematik)."""
    out = []; a = 3.7587 / 2; b = np.sqrt(np.pi) / 2 * 3.7587 / 2; w = np.sqrt(5.26) / 2
    for i in range(6):
        c = (G.x0[i] + G.x1[i]) / 2
        for s in (-1, 1): zs = sorted((s * 6.7337, s * 25.7663)); out.append((c - a, c + a, G.hs, G.hs + 1.5, *zs, TERM)); zc = s * 16.395; out.append((c - b, c + b, G.hs + 1.5, G.hs + 3.5, zc - b, zc + b, TERM))
    for i in range(5):
        c, d = (G.x0[i] + G.x1[i]) / 2, (G.x0[i + 1] + G.x1[i + 1]) / 2; zc = (1 if i % 2 == 0 else -1) * 16.395; out.append((c - w, d + w, G.hs + 3.5, G.hs + 3.5 + 2 * w, zc - w, zc + w, CABLE))
    return out


def k_udara(c, G):
    """Konduktivitas efektif celah: k = Nu k_udara + h_radiasi L, h_radiasi = 4 sigma T^3 / (1/e1 + 1/e2 - 1)."""
    u = c["udara"]; h4 = 4 * SIGMA * u["T_acuan_K"] ** 3; es, et = u["emisivitas_sel"], u["emisivitas_tembaga"]; hr = lambda a, b: h4 / (1 / a + 1 / b - 1); L = G.L; k0 = u["k_molekuler"]
    f = lambda Nu, a, b, l: Nu * k0 + hr(a, b) * l * 1e-3
    d = {GAP: f(u["Nu_celah"], es, es, L["antarsel"]), SIDE: f(u["Nu_celah"], es, et, L["samping"]), ENDL: f(u["Nu_celah"], es, et, L["ujung_kiri"]), ENDR: f(u["Nu_celah"], es, et, L["ujung_kanan"]), HEAD: f(u["Nu_atas_sel"], es, et, L["atas"]),
         JEV: f(u["Nu_jaket"], et, et, L["jaket"]), JEVE: f(1.0, et, et, L["jaket_ujung"]), JCC: f(u["Nu_jaket"], et, et, L["jaket"]), JCCE: f(1.0, et, et, L["jaket_ujung"]), APIPE: f(1.0, et, et, L["pipa"])}; d[SLOT] = d[HEAD]
    if "k_tetap" in u: d.update({**{i: u["k_tetap"]["ruang"] for i in RUANG}, HEAD: u["k_tetap"]["atas"], SLOT: u["k_tetap"]["atas"], **{i: u["k_tetap"]["jaket"] for i in (JEV, JEVE, JCC, JCCE, APIPE)}})
    s = u.get("skala_k", 1.0); return {i: v * s for i, v in d.items()}


def material(c, G):
    """-> K (3, NB) W/mK dan RC (NB) J/m3K."""
    K = np.ones((3, NB)); RC = np.ones(NB); m = c["material"]; u = c["udara"]
    for i in SEL: K[:, i] = m["LFP_Cell_Effective"]["k"]; RC[i] = m["LFP_Cell_Effective"]["rho"] * m["LFP_Cell_Effective"]["cp"]
    for i in CU + [TERM, CABLE]: K[:, i] = m["Copper_Evaporator"]["k"]; RC[i] = m["Copper_Evaporator"]["rho"] * m["Copper_Evaporator"]["cp"]
    for i, v in k_udara(c, G).items(): K[:, i] = v; RC[i] = u["rho"] * u["cp"]
    q = c.get("cairan", {"rho": 784.0, "cp": 2160.0, "k": 3.0}); K[:, LIQ] = q["k"]; RC[LIQ] = q["rho"] * q["cp"]
    return K, RC


def kontak(c):
    """Resistansi kontak per luas (m2K/W) untuk setiap pasangan benda yang bersentuhan. 0 = menyatu."""
    R = np.zeros((NB, NB)); k = c["kontak"]
    for i in SEL: R[FLOOR, i] = R[i, FLOOR] = 1 / k["sel_lantai_W_m2K"]
    for i in RUANG: R[FLOOR, i] = R[i, FLOOR] = 1 / k["udara_lantai_W_m2K"]
    R[LID, RING] = R[RING, LID] = 1 / k["tutup_cincin_W_m2K"]; return R


def sumber(c, berkas):
    """t (s), I (A), P (W) per sel dari CSV masukan termal V2."""
    d = np.genfromtxt(os.path.join(V2, "thermal_inputs", berkas), delimiter=",", names=True, encoding="utf-8-sig"); t, I = d["Time_s"], d["Current_A"]
    if t[0] != 0 or (np.diff(t) <= 0).any() or not np.isfinite(I).all(): raise ValueError("Waktu atau arus tidak sah: " + berkas)
    I = I * c["listrik"].get("skala_arus", 1.0); return t, I, I ** 2 * c["listrik"]["R_sel_ohm"]


def bidang(planes, h, awal, tumbuh=0.35, n_min=lambda w: 1):
    """Grid bergradasi yang memuat semua bidang CAD. awal: {bidang: (ukuran sebelum, ukuran sesudah)}; h: ukuran maksimum;
    n_min(lebar): jumlah pembagian paling sedikit untuk ruas selebar itu."""
    out = [planes[0]]
    for a, b in zip(planes[:-1], planes[1:]):
        sa = awal.get(round(a, 4), (h, h))[1]; sb = awal.get(round(b, 4), (h, h))[0]; u = np.linspace(a, b, 2001); s = np.minimum(h, np.minimum(sa + tumbuh * (u - a), sb + tumbuh * (b - u)))
        F = np.r_[0, np.cumsum(np.diff(u) * .5 * (1 / s[1:] + 1 / s[:-1]))]; n = max(n_min(b - a), int(np.ceil(F[-1] - 1e-6))); out += list(np.interp(np.arange(1, n) * F[-1] / n, F, u)) + [b]
    return np.array(out)


def ukuran_awal(G, lv):
    """Ukuran elemen pertama di tiap bidang CAD untuk sumbu x, y, z menurut level mesh."""
    r = lambda v: round(v, 4); s, w = lv["sel"], lv["udara_dinding"]; ax = {r(v): (w, w) for v in G.px}; ax.update({r(v): (s, s) for v in G.x0 + G.x1})
    ay = {0.0: (w, s), r(G.hs): (lv["atas"], lv["atas"]), r(G.H): (w, w)}; az = {r(v): (w, w) for v in G.pz}; az.update({r(-G.zs): (s, s), r(G.zs): (s, s)}); return ax, ay, az
