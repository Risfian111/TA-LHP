"""Gambar 3D V3 beresolusi 3840 x 2160 dari medan suhu FEM Python V3 M03 (terminal ikut dihitung) dan CAD detail.

  python figures/GAMBAR_3D.py [K01 K02 ...]      (Python dengan pyvista dan cadquery-ocp-novtk)
  python figures/GAMBAR_3D.py DAFTAR             gabungkan daftar gambar setelah beberapa proses berjalan serentak
Kontur hanya digambar pada benda yang benar-benar dihitung. Bagian CAD yang tidak ada di model termal digambar polos tanpa kontur.
Skala warna tidak memakai merah karena seluruh kenaikan suhu di bawah 0,8 K."""
import csv, os, sys
import numpy as np, pyvista as pv
from PIL import Image, ImageDraw, ImageFont
from matplotlib.colors import LinearSegmentedColormap
HERE = os.path.dirname(os.path.abspath(__file__)); V3 = os.path.dirname(HERE); sys.path[:0] = [os.path.join(V3, "config"), os.path.join(V3, "mechanical")]; import model_v3 as m3; mv = m3.mv; V2 = m3.V2; sys.path.insert(0, os.path.join(V2, "geometry"))
OUT = os.path.join(HERE, "kontur"); os.makedirs(OUT, exist_ok=True); pv.global_theme.font.family = "arial"
CM = LinearSegmentedColormap.from_list("termal", ["#fff6ea", "#fde0b5", "#fbbf7c", "#f3984a", "#d96f1e", "#8f4310"]); CQ = LinearSegmentedColormap.from_list("fluks", ["#f3f7fd", "#bcd6f7", "#6aa5ec", "#257de0", "#144f96", "#0a2a52"]); CK = LinearSegmentedColormap.from_list("mutu", ["#0a2a52", "#257de0", "#bcd6f7", "#f3f7fd"])
INK, ABU = "#191919", "#666666"; W, HH = 3840, 2160; T0 = 20.71; GAMBAR = {}; DAFTAR = []
fo = lambda s, b=False: ImageFont.truetype("C:/Windows/Fonts/arial%s.ttf" % ("bd" if b else ""), s); idn = lambda v, n: (("%." + str(n) + "f") % v).replace(".", ","); rib = lambda v: "{:,.0f}".format(v).replace(",", ".")


class Medan:
    """Medan suhu FEM per benda. Simpul ganda di muka kontak dipertahankan, jadi lompatan suhu kontak terlihat."""
    def __init__(self, tag="M03", frame="puncak"):
        d = np.load(os.path.join(V3, "results", "S01_A", "FEM", tag, "_medan.npz")); self.d = d; self.X = d["X"] * 1e3; Q = d["Q"]; n2 = len(d["P"]); N0 = len(d["d1"]); D = [np.arange(N0), d["d1"], d["d2"]]; kel = np.zeros(mv.NB, int); kel[mv.SEL + [mv.GAP, mv.SIDE, mv.ENDL, mv.ENDR, mv.HEAD, mv.SLOT, mv.TERM]] = 1; kel[mv.LID] = 2; self.B = B = d["benda"]; self.h = {}; self.p = {}
        for b in np.unique(B): l, q = np.nonzero(B == b); e = D[kel[b]]; h = np.c_[e[l[:, None] * n2 + Q[q]], e[(l[:, None] + 1) * n2 + Q[q]]]; u, i = np.unique(h, return_inverse=True); self.p[b] = u; self.h[b] = i.reshape(h.shape)
        self.t = d["t"]; self.elemen = B.size; self.atur(frame)

    def atur(self, frame): self.u = self.d[frame].astype(float) + T0; self.frame = frame; self.g = {}; return self

    def benda(self, b):
        if b not in self.g: g = pv.UnstructuredGrid({pv.CellType.HEXAHEDRON: self.h[b]}, self.X[self.p[b]].astype(float)); g["T"] = self.u[self.p[b]]; self.g[b] = g
        return self.g[b]

    def gab(self, L): return pv.merge([self.benda(b) for b in L if b in self.p], merge_points=False)

    def rentang(self, L): v = np.concatenate([self.u[self.p[b]] for b in L if b in self.p]); return float(v.min()), float(v.max())

    def fluks(self, b, K):
        g = self.benda(b).copy(); r = g.compute_derivative(scalars="T", gradient="g"); q = -np.asarray(r["g"]) * 1e3 * K[:, b]; r["q"] = q; r["Q"] = np.linalg.norm(q, axis=1); return r


def adegan(kamera, pusat, jarak=None, paralel=None, ukuran=(3300, 1770)):
    p = pv.Plotter(off_screen=True, window_size=ukuran, lighting="none"); p.set_background("white")
    for a, i in ((( .6, .9, 1.0), .5), ((-.9, .6, .5), .32), ((.2, -.6, .8), .12)): p.add_light(pv.Light(position=[x * 2000 for x in a], light_type="camera light", intensity=i))
    k = np.array(kamera, float); k /= np.linalg.norm(k); c = np.array(pusat, float); p.camera.position = c + k * (jarak or 1100); p.camera.focal_point = c; p.camera.up = (0, 1, 0) if abs(k[1]) < .95 else (0, 0, -1)
    if paralel: p.camera.parallel_projection = True; p.camera.parallel_scale = paralel
    else: p.camera.view_angle = 28
    p.enable_anti_aliasing("ssaa"); return p


def kontur(p, m, clim, cm=CM, s="T", garis=False, tepi=True, op=1.0, ka=.9):
    q = m if isinstance(m, pv.PolyData) else m.extract_surface(algorithm="dataset_surface"); p.add_mesh(q, scalars=s, cmap=cm, clim=clim, show_scalar_bar=False, ambient=ka, diffuse=0 if ka >= 1 else .16, specular=0, opacity=op, show_edges=garis, edge_color="#5a5a5a", line_width=1.0, n_colors=256, interpolate_before_map=True)
    if tepi: e = q.extract_feature_edges(30, boundary_edges=True, non_manifold_edges=False, manifold_edges=False); e.n_points and p.add_mesh(e, color=INK, line_width=3 if not garis else 2)


def polos(p, q, warna, op=1.0, tepi=True, sp=.25): p.add_mesh(q, color=warna, opacity=op, ambient=.5, diffuse=.62, specular=sp, specular_power=18, smooth_shading=False); tepi and (lambda e: e.n_points and p.add_mesh(e, color="#2b2b2b", line_width=2, opacity=min(1, op + .35)))(q.extract_feature_edges(35, boundary_edges=False, non_manifold_edges=False, manifold_edges=False))


def simpan(p, nama, judul, sub, skala=None, catatan=None, isi="", label=()):
    """Susun gambar, judul, bilah warna, dan catatan sumber pada kanvas 3840 x 2160."""
    p.renderer.ResetCameraClippingRange(); p.render(); a = p.screenshot(None, return_img=True); titik = []
    for (x, y, z), s, (dx, dy) in label: r = p.renderer; r.SetWorldPoint(x, y, z, 1); r.WorldToDisplay(); u = r.GetDisplayPoint(); titik.append((u[0], a.shape[0] - u[1], s, dx, dy))
    p.close(); K = Image.new("RGB", (W, HH), "white"); K.paste(Image.fromarray(a), (0, 290)); g = ImageDraw.Draw(K); g.text((90, 60), judul, font=fo(74, True), fill=INK); g.text((90, 162), sub, font=fo(50), fill=ABU)
    for u, v, s, dx, dy in titik: v += 290; g.line((u, v, u + dx, v + dy), fill=INK, width=4); g.ellipse((u - 9, v - 9, u + 9, v + 9), fill=INK); w = g.textlength(s, font=fo(46)); X = u + dx + (14 if dx >= 0 else -14 - w); g.rectangle((X - 10, v + dy - 32, X + w + 10, v + dy + 32), fill="white"); g.text((X, v + dy - 28), s, font=fo(46), fill=INK)
    if skala:
        cm, (lo, hi), n, satuan, (mn, mx) = skala; x0, y0, w, h = 3390, 520, 70, 1150; b = (cm(np.linspace(1, 0, h))[:, :3] * 255).astype(np.uint8); K.paste(Image.fromarray(np.repeat(b[:, None], w, 1)), (x0, y0)); g.rectangle((x0, y0, x0 + w, y0 + h), outline="#9a9a9a", width=2); g.text((x0, y0 - 80), satuan, font=fo(50, True), fill=INK)
        for f in np.linspace(0, 1, 6): y = y0 + h * (1 - f); g.line((x0 + w, y, x0 + w + 16, y), fill="#9a9a9a", width=3); g.text((x0 + w + 30, y - 26), idn(lo + f * (hi - lo), n), font=fo(46), fill=INK)
        g.text((x0, y0 + h + 40), "Maks  %s" % idn(mx, n), font=fo(46, True), fill=INK); g.text((x0, y0 + h + 100), "Min    %s" % idn(mn, n), font=fo(46, True), fill=INK)
    g.text((90, HH - 80), catatan or "FEM Python V3, mesh M03 (%s elemen heksahedral). Bukan keluaran ANSYS." % rib(953160), font=fo(40), fill=ABU); K.save(os.path.join(OUT, nama + ".png"), dpi=(300, 300), optimize=True); DAFTAR.append([nama, judul, isi]); print(nama, flush=True)


_c = {}
def med(frame="puncak"):
    if "m" not in _c: _c["m"] = Medan()
    m = _c["m"]; return m if m.frame == frame else m.atur(frame)
def cad():
    """CAD detail sebagai segitiga: {nama: PolyData}."""
    if "cad" not in _c:
        from cad_io import baca_step; from OCP.BRepMesh import BRepMesh_IncrementalMesh; from OCP.TopExp import TopExp_Explorer; from OCP.TopAbs import TopAbs_FACE; from OCP.TopoDS import TopoDS; from OCP.BRep import BRep_Tool; from OCP.TopLoc import TopLoc_Location; r = {}
        for n, s in baca_step(os.path.join(V2, "geometry", "detailed", "BTMS_LHP_High_Fidelity_Geometry_V2.step")):
            BRepMesh_IncrementalMesh(s, .15, False, .2, True); e = TopExp_Explorer(s, TopAbs_FACE); P, F, k = [], [], 0
            while e.More():
                f = TopoDS.Face_s(e.Current()); l = TopLoc_Location(); t = BRep_Tool.Triangulation_s(f, l); tr = l.Transformation()
                if t is not None:
                    for i in range(1, t.NbNodes() + 1): q = t.Node(i).Transformed(tr); P.append((q.X(), q.Y(), q.Z()))
                    for i in range(1, t.NbTriangles() + 1): F.append([3] + [k + v - 1 for v in t.Triangle(i).Get()])
                    k += t.NbNodes()
                e.Next()
            r[n] = pv.PolyData(np.array(P), np.array(F).ravel()).clean()
        _c["cad"] = r
    return _c["cad"]
WC = lambda n: "#c9cdd3" if "Terminal" in n else "#3f5f86" if "Battery" in n else "#c77b45" if "BOX" in n else "#1f1f1f" if "karet" in n else "#d9d9d6" if "PVC" in n or "Dop" in n else "#2c2c2c"
TK = lambda m: "S01-A, t = %s s (suhu puncak)" % idn(1167.9, 0); ISO = (.62, .52, .8); CU = mv.CU; SEL = mv.SEL; UD = mv.UDARA; TR = mv.TERM; ISI = SEL + [TR]; WM = lambda b: "#c77b45" if b in CU or b == TR else "#7f9fc7" if b in SEL else "#eef2f6"
def g(f): GAMBAR[f.__name__.upper()] = f; return f
def geser(q, dy): q = q.copy(); q.points = q.points + np.array([0, dy, 0]); return q


@g
def k01():
    p = adegan(ISO, (0, 82, 0), 880)
    for n, q in cad().items(): polos(p, q, WC(n))
    simpan(p, "K01_rakitan_penuh_CAD", "Rakitan pack dan evaporator", "Geometri CAD: pelat tembaga, ruang baterai, tutup terpisah, soket PVC", None, "Sumber: subrakitan SolidWorks, STEP detail V2. Tanpa kontur suhu.", "Geometri presentasi")


@g
def k02():
    p = adegan(ISO, (0, 82, 0), 880); C = cad()
    for n, q in C.items():
        if "BOX_BATERAI_01" in n:
            V = q.points[q.faces.reshape(-1, 4)[:, 1:]]; lo, hi = V.min(1), V.max(1); pipa = (np.hypot(V[..., 1] - 90, V[..., 2] - 74.796) < 15.3).all(1) & (hi[:, 0] < 87.5); bening = ~pipa & ((lo[:, 2] > 102.3) | ((lo[:, 2] > 52.3) & (hi[:, 2] < 54.7)) | (lo[:, 1] > 193.9))
            polos(p, q.extract_cells(np.flatnonzero(~bening)).extract_surface(algorithm="dataset_surface"), WC(n)); polos(p, q.extract_cells(np.flatnonzero(bening)).extract_surface(algorithm="dataset_surface"), WC(n), .10)
        elif "Boss" in n: polos(p, q, WC(n), .18)
        else: polos(p, q, WC(n))
    simpan(p, "K02_isi_pack_CAD", "Isi pack: enam sel, terminal, kabel, dan pipa sumbu", "Dinding depan dan tutup dibuat tembus pandang. Jalur kabel AWG 10 skematik", None, "Sumber: subrakitan SolidWorks, STEP detail V2. Tanpa kontur suhu.", "Geometri presentasi", [((-111, 146, 20), "Sel 1", (-420, -330)), ((-20, 76, 80), "Pipa sumbu", (-560, 470)), ((88.3, 40, 102), "Sekat", (-330, 330)), ((130, 30, 90), "Ruang kompensasi", (420, 230))])


@g
def k03():
    m = med(); c = m.rentang(SEL + CU); p = adegan(ISO, (0, 82, 0), 880); kontur(p, m.gab(CU), c); simpan(p, "K03_rakitan_penuh_suhu", "Suhu permukaan luar rakitan, skala global", TK(m), (CM, c, 2, "Suhu (°C)", m.rentang(CU)), isi="Rakitan penuh, tampak isometrik")


@g
def k04():
    m = med(); c = m.rentang(SEL + CU); p = adegan(ISO, (0, 73, 0), 600); kontur(p, m.gab(ISI), c); simpan(p, "K04_pack_tanpa_evaporator", "Enam sel dan terminal tanpa evaporator, skala global", TK(m), (CM, c, 2, "Suhu (°C)", m.rentang(SEL)), isi="Pack tanpa evaporator", label=[((-111, 146, 0), "Sel 1", (-200, -190)), ((94, 146, 0), "Sel 6", (260, -170))])


@g
def k05():
    m = med(); c = m.rentang(SEL + CU); p = adegan((.62, .42, .8), (0, 255, 0), 1330); kotak = [b for b in CU if b != mv.LID]; kontur(p, m.gab(kotak), c)
    for b, d in [(b, 215) for b in ISI] + [(mv.LID, 330)]: kontur(p, geser(m.benda(b).extract_surface(algorithm="dataset_surface"), d), c)
    simpan(p, "K05_tampak_urai", "Tampak urai, skala global", TK(m), (CM, c, 2, "Suhu (°C)", c), isi="Exploded view", label=[((150, 526, 0), "Tutup", (330, -60)), ((94, 300, 32), "Sel 1 sampai 6", (420, 60)), ((172, 120, 60), "Evaporator", (300, 60))])


@g
def k06():
    m = med(); c = m.rentang(SEL + CU); p = adegan((.5, .42, .85), (0, 88, 0), 760); L = [b for b in m.p if b not in UD]
    for b in L: r = m.benda(b).clip("z", origin=(0, 0, 0), invert=True); r.n_cells and kontur(p, r, c)
    simpan(p, "K06_potongan_isometrik", "Potongan memanjang z = 0, skala global", TK(m) + ". Udara tidak digambar", (CM, c, 2, "Suhu (°C)", c), isi="Cutaway isometrik")


def arah(nama, judul, k, paralel, isi, up=None):
    m = med(); c = m.rentang(SEL); p = adegan(k, (0, 73, 0), 1200, paralel); kontur(p, m.gab(ISI), c); simpan(p, nama, judul, TK(m) + ". Skala lokal sel", (CM, c, 2, "Suhu (°C)", m.rentang(ISI)), isi=isi)
@g
def k07(): arah("K07_tampak_depan", "Tampak depan (arah z), enam sel", (0, 0, 1), 112, "Tampak depan")
@g
def k08(): arah("K08_tampak_atas", "Tampak atas (arah y), enam sel", (0, 1, 0), 112, "Tampak atas")
@g
def k09(): arah("K09_tampak_samping", "Tampak samping (arah x), sel 6", (1, 0, 0), 92, "Tampak samping")


def potong(m, sumbu, asal, c, p, L=None, s="T", cm=CM, iso=True):
    for b in (L or m.p): r = m.benda(b).slice(normal=sumbu, origin=asal); r.n_cells and kontur(p, r, c, cm, s, ka=1.0)
    if iso:
        for v in np.linspace(*c, 11)[1:-1]:
            for b in (L or m.p):
                r = m.benda(b).slice(normal=sumbu, origin=asal)
                if r.n_cells: q = r.contour([v], scalars="T"); q.n_cells and p.add_mesh(q, color="#6b6b6b", line_width=1.5)
@g
def k10():
    m = med(); c = m.rentang(list(m.p)); p = adegan((0, 0, 1), (0, 97, 0), 1200, 118); potong(m, "z", (0, 0, .3), c, p); simpan(p, "K10_potongan_memanjang", "Potongan memanjang z = 0, skala global", TK(m) + ". Udara ikut digambar. Garis abu-abu: isoterm", (CM, c, 2, "Suhu (°C)", c), isi="Potongan memanjang", label=[((-29, 60, 0), "Sel 3", (-10, 0)), ((-154, 60, 0), "Udara jaket", (-110, 260))])
@g
def k11():
    m = med(); c = m.rentang(list(m.p)); p = adegan((1, 0, 0), (0, 97, 0), 1200, 118); potong(m, "x", (-29.3, 0, 0), c, p); simpan(p, "K11_potongan_melintang", "Potongan melintang di tengah sel 3 (x = −29 mm), skala global", TK(m) + ". Pipa sumbu dan jaket terlihat. Garis abu-abu: isoterm", (CM, c, 2, "Suhu (°C)", c), isi="Potongan melintang", label=[((-29, 90, -75), "Pipa sumbu", (420, 330)), ((-29, 30, 74), "Tanpa pipa", (-560, 130))])
@g
def k12():
    m = med(); c = m.rentang(SEL); p = adegan(ISO, (0, 73, 0), 600); kontur(p, m.gab(ISI), c); simpan(p, "K12_enam_sel_skala_lokal", "Enam sel dan terminal, skala lokal", TK(m) + ". Rentang warna hanya %s K" % idn(c[1] - c[0], 2), (CM, c, 2, "Suhu (°C)", c), isi="Enam baterai", label=[((-111, 146, 0), "Sel 1", (-200, -190)), ((94, 146, 0), "Sel 6", (260, -170))])
@g
def k13():
    m = med(); c = m.rentang(SEL); p = adegan(ISO, (0, 73, 0), 600); kontur(p, m.gab(ISI), c, garis=True); simpan(p, "K13_enam_sel_dengan_mesh", "Enam sel dan terminal dengan garis mesh, skala lokal", TK(m), (CM, c, 2, "Suhu (°C)", c), isi="Enam baterai dengan mesh")


@g
def k14():
    """Tiap sel dipotong di z = 0 dan diberi rentang suhunya sendiri."""
    m = med(); c = m.rentang(SEL); K = Image.new("RGB", (W, HH), "white"); d = ImageDraw.Draw(K); d.text((90, 60), "Bagian dalam tiap sel, potongan z = 0", font=fo(74, True), fill=INK); d.text((90, 162), TK(m) + ". Skala sama untuk enam sel", font=fo(50), fill=ABU)
    for i, b in enumerate(SEL):
        x = -111 + 41 * i; p = adegan((0, 0, 1), (x, 73, 0), 900, 80, (430, 1500)); r = m.benda(b).slice(normal="z", origin=(0, 0, .3)); kontur(p, r, c, ka=1.0)
        for v in np.linspace(*c, 11)[1:-1]: q = r.contour([v], scalars="T"); q.n_cells and p.add_mesh(q, color="#6b6b6b", line_width=2)
        p.renderer.ResetCameraClippingRange(); p.render(); a = p.screenshot(None, return_img=True); p.close(); X = 110 + 530 * i; K.paste(Image.fromarray(a), (X, 330)); u = m.u[m.p[b]]; d.text((X + 215, 300), "Sel %d" % b, font=fo(54, True), fill=INK, anchor="mm"); [d.text((X + 215, 1865 + 58 * k), s, font=fo(44), fill=INK, anchor="mm") for k, s in enumerate(("Maks %s" % idn(u.max(), 3), "Min %s" % idn(u.min(), 3)))]
    x0, y0, w, h = 3390, 520, 70, 1150; K.paste(Image.fromarray(np.repeat((CM(np.linspace(1, 0, h))[:, :3] * 255).astype(np.uint8)[:, None], w, 1)), (x0, y0)); d.text((x0, y0 - 80), "Suhu (°C)", font=fo(50, True), fill=INK)
    for f in np.linspace(0, 1, 6): y = y0 + h * (1 - f); d.line((x0 + w, y, x0 + w + 16, y), fill="#9a9a9a", width=3); d.text((x0 + w + 30, y - 26), idn(c[0] + f * (c[1] - c[0]), 2), font=fo(46), fill=INK)
    d.text((90, HH - 80), "FEM Python V3, mesh M03 (%s elemen heksahedral). Bukan keluaran ANSYS." % rib(953160), font=fo(40), fill=ABU); K.save(os.path.join(OUT, "K14_tiap_sel.png"), dpi=(300, 300), optimize=True); DAFTAR.append(["K14_tiap_sel", "Bagian dalam tiap sel, potongan z = 0", "Masing-masing baterai"]); print("K14_tiap_sel", flush=True)


@g
def k15():
    m = med("akhir"); L = [b for b in CU if b != mv.LID]; c = m.rentang(L); p = adegan((.5, .75, .85), (0, 78, 0), 880); kontur(p, m.gab(L), c); simpan(p, "K15_evaporator", "Evaporator tanpa tutup, skala lokal", "S01-A, t = %s s (akhir). Rentang warna hanya %s K" % ("1243", idn(c[1] - c[0], 3)), (CM, c, 3, "Suhu (°C)", c), isi="Evaporator")
@g
def k16():
    m = med("akhir"); L = [b for b in CU if b not in (mv.LID, mv.RING)]; c = m.rentang(L); p = adegan((.45, .55, .9), (0, 88, 0), 760)
    for b in L: l = m.benda(b); r = l.extract_cells(np.flatnonzero(l.cell_centers().points[:, 2] < 102.4)); kontur(p, r, c)
    simpan(p, "K16_dalam_evaporator", "Bagian dalam evaporator, dinding depan dilepas, skala lokal", "S01-A, t = %s s (akhir). Pipa sumbu dan sekat ruang kompensasi" % "1243", (CM, c, 3, "Suhu (°C)", c), isi="Bagian dalam evaporator")


@g
def k17():
    m = med(); c_ = mv.konfigurasi(); K, _ = mv.material(c_, mv.Geo(c_)); p = adegan((0, 0, 1), (0, 97, 0), 1200, 118); R = {b: m.fluks(b, K).slice(normal="z", origin=(0, 0, .3)) for b in SEL + [mv.FLOOR]}; hi = 100.0; mx = max(float(R[b]["Q"].max()) for b in SEL); mn = min(float(R[b]["Q"].min()) for b in SEL)
    for b in SEL: kontur(p, R[b], (0, hi), CQ, "Q", ka=1.0)
    for b in SEL: r = R[b]; P = np.array([[-122 + 41 * (b - 1) + x, y, .3] for x in (5.5, 16.5) for y in range(12, 146, 19)]); s = pv.PolyData(P).sample(m.fluks(b, K)); v = np.asarray(s["q"]); s["v"] = v; a = s.glyph(orient="v", scale=False, factor=11, geom=pv.Arrow(tip_length=.4, tip_radius=.16, shaft_radius=.05)); p.add_mesh(a, color=INK, ambient=1, diffuse=0)
    for b in CU: r = m.benda(b).slice(normal="z", origin=(0, 0, .3)); r.n_cells and p.add_mesh(r, color="#c77b45", ambient=1, diffuse=0)
    simpan(p, "K17_fluks_panas", "Fluks panas di dalam sel, potongan z = 0", TK(m) + ". Panah: arah aliran panas. Skala dibatasi 100 W/m², nilai lebih tinggi hanya di sudut dasar", (CQ, (0, hi), 0, "Fluks (W/m²)", (mn, mx)), isi="Heat flux")


@g
def k18():
    m = med(); c = m.rentang([3]); u = m.u[m.p[3]]; P = m.X[m.p[3]]; k = int(u.argmax()); x, y, z = P[k]; p = adegan((.75, .45, .85), (-29, 76, 0), 420); r = m.benda(3).clip("z", origin=(0, 0, .3), invert=True); kontur(p, r, c); s = m.benda(3).slice(normal="z", origin=(0, 0, .3)); s.points[:, 2] += .15
    for v in np.linspace(*c, 11)[1:-1]: q = s.contour([v], scalars="T"); q.n_cells and p.add_mesh(q, color="#6b6b6b", line_width=2)
    simpan(p, "K18_titik_terpanas", "Titik terpanas: sel 3, %s mm di atas dasar" % idn(y, 0), TK(m) + ". Sel dipotong di z = 0, skala lokal", (CM, c, 2, "Suhu (°C)", c), isi="Hotspot", label=[((x, y, .5), "%s °C" % idn(u[k], 3), (360, -160))])


@g
def k19():
    m = med(); p = adegan(ISO, (0, 88, 0), 760)
    for b in m.p:
        r = m.benda(b).clip("z", origin=(0, 0, 0), invert=True, crinkle=True)
        if r.n_cells: w = WM(b); q = r.extract_surface(algorithm="dataset_surface"); p.add_mesh(q, color=w, show_edges=True, edge_color="#3c3c3c", line_width=1, ambient=.8, diffuse=.25)
    simpan(p, "K19_mesh_potongan", "Mesh M03 dipotong di z = 0", "%s elemen heksahedral, 4 lapis melalui tebal pelat 2 mm" % rib(m.elemen), None, "Biru: sel. Cokelat: tembaga. Terang: udara ekuivalen. Mesh V3 dibuat di Python, bukan mesher ANSYS.", "Mesh")
@g
def k20():
    m = med(); p = adegan((1, 0, 0), (-29, 60, -58), 900, 32); L = [b for b in m.p]
    for b in L:
        l = m.benda(b); r = l.extract_cells(np.flatnonzero(abs(l.cell_centers().points[:, 0] + 29) < 3.2))
        if r.n_cells: w = WM(b); q = r.extract_surface(algorithm="dataset_surface"); p.add_mesh(q, color=w, show_edges=True, edge_color="#3c3c3c", line_width=2, ambient=.8, diffuse=.25)
    simpan(p, "K20_mesh_pipa_sumbu", "Mesh di sekitar pipa sumbu, tampak melintang", "Grid O mengikuti pipa 30/28 mm. Pelat 2 mm dibagi 4 lapis", None, "Cokelat: tembaga. Terang: udara. Mesh V3 dibuat di Python, bukan mesher ANSYS.", "Close-up mesh")
@g
def k21():
    m = med(); p = adegan(ISO, (0, 88, 0), 760); n = []
    for b in m.p:
        g_ = m.benda(b); q = g_.cell_quality("scaled_jacobian")["scaled_jacobian"]; g_["J"] = abs(np.asarray(q)); n.append(np.asarray(g_["J"])); r = g_.clip("z", origin=(0, 0, 0), invert=True, crinkle=True)
        if r.n_cells: p.add_mesh(r.extract_surface(algorithm="dataset_surface"), scalars="J", cmap=CK, clim=(.6, 1), show_scalar_bar=False, show_edges=True, edge_color="#8a8a8a", line_width=1, ambient=.8, diffuse=.3)
    n = np.concatenate(n); simpan(p, "K21_mutu_mesh", "Mutu elemen: Jacobian terskala", "Rata-rata %s. Nilai terendah hanya di grid O sekitar pipa" % idn(n.mean(), 3), (CK, (.6, 1), 2, "Jacobian", (n.min(), n.max())), "Mesh V3 M03, dibuat di Python, bukan mesher ANSYS.", "Kualitas mesh")



@g
def k22():
    m = med(); c = m.rentang(ISI); u = m.rentang([TR]); p = adegan((.55, .75, .8), (-29, 118, 0), 520); L = (3, 4, 2)
    for b in L: kontur(p, m.benda(b), c)
    t = m.benda(TR); t = t.extract_cells(np.flatnonzero(abs(t.cell_centers().points[:, 0] + 29) < 60)); kontur(p, t, c, garis=True)
    simpan(p, "K22_terminal", "Terminal sel 2 sampai 4, skala lokal", TK(m) + ". Terminal %s sampai %s °C" % (idn(u[0], 2), idn(u[1], 2)), (CM, c, 2, "Suhu (°C)", c), "FEM Python V3, mesh M03. Terminal dari CAD, tiang disetarakan jadi persegi. Kabel antarsel tidak dimodelkan: jalurnya tidak ada di CAD.", "Terminal/busbar")


# Tampilan presentasi: latar putih, permukaan licin, tanpa garis mesh
def panggung(kamera, pusat, jarak): p = adegan(kamera, pusat, jarak); p.enable_ssao(radius=25, kernel_size=64); return p


@g
def k23():
    m = med(); c = m.rentang(ISI); p = panggung((.55, .5, .8), (0, 82, 0), 880); kontur(p, m.gab(ISI), c)
    for b in CU:
        q = m.benda(b).extract_surface(algorithm="dataset_surface"); polos(p, q, "#c77b45", .9 if b == mv.FLOOR else .13 if b != mv.PIPE else .5, tepi=b != mv.FLOOR)
    simpan(p, "K23_presentasi_evaporator_transparan", "Suhu enam sel di dalam evaporator tembus pandang", TK(m) + ". Kontur hanya pada sel dan terminal, skala lokal", (CM, c, 2, "Suhu (°C)", c), isi="Presentation View, evaporator transparan")


@g
def k24():
    p = panggung((.55, .5, .8), (0, 250, 0), 1420); C = cad()
    for n, q in C.items():
        d = 330 if "Boss" in n else 0 if "BOX" in n or "Dop" in n or "PVC" in n or "karet" in n else 215; polos(p, geser(q, d), WC(n))
    simpan(p, "K24_presentasi_urai_CAD", "Tampak urai rakitan CAD", "Tutup, enam sel dengan terminal dan kabel, serta kotak evaporator", None, "Sumber: subrakitan SolidWorks. Jalur kabel skematik. Tanpa kontur suhu.", "Presentation View, tampak urai CAD")


@g
def k25():
    """Penampang mesh M01 sampai M08 di sekitar pipa sumbu. Hanya mesh, bukan hasil solve."""
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt; from matplotlib.collections import PolyCollection; import TULIS_DAT_V3 as TD; plt.rcParams["font.family"] = "Arial"; f, ax = plt.subplots(2, 4, figsize=(38.4, 21.6), dpi=100); f.subplots_adjust(left=.02, right=.98, bottom=.055, top=.83, wspace=.05, hspace=.14)
    for a, l in zip(ax.ravel(), m3.LEVEL):
        lv = m3.level(l, "FEM"); G, x, P, Q, tag = TD.penampang(m3.konfigurasi(), lv); E = P[Q]; k = E.mean(1); b = mv.benda(G, np.full(len(Q), -29.0), k[:, 0], k[:, 1], tag); q = (abs(k[:, 0] - 30) < 31) & (abs(k[:, 1] + 74) < 31); a.add_collection(PolyCollection(E[q][:, :, ::-1], facecolors=[WM(v) for v in b[q]], edgecolors="#3c3c3c", linewidths=.9 if l < "M05" else .4)); a.set(xlim=(-104.5, -48), ylim=(-2, 54), aspect="equal"); a.axis("off"); a.set_title("%s   %s elemen, %d lapis pelat" % (l, rib(lv["elemen"]), lv["dinding"]), fontsize=31, color=INK, loc="left")
    f.text(.022, .945, "Mesh penampang di sekitar pipa sumbu, M01 sampai M08", fontsize=54, weight="bold", color=INK); f.text(.022, .9, "Potongan x = −29 mm. Mesh ini ditulis untuk ANSYS APDL dan dipakai FEM Python", fontsize=36, color=ABU); f.text(.022, .018, "Gambar mesh, bukan bukti solve. Level yang sudah dihitung tercantum di mesh_independence/studi_mesh.csv.", fontsize=29, color=ABU); f.savefig(os.path.join(OUT, "K25_mesh_M01_M08.png"), dpi=100); plt.close(f); DAFTAR.append(["K25_mesh_M01_M08", "Mesh penampang di sekitar pipa sumbu, M01 sampai M08", "Close-up mesh per level"]); print("K25", flush=True)


def daftar():
    """Gabungkan catatan tiap proses menjadi figures/DAFTAR_KONTUR.csv, urut nama."""
    import glob; F = glob.glob(os.path.join(OUT, "_daftar_*.csv")); D = {r[0]: r for f in sorted(F, key=os.path.getmtime) for r in csv.reader(open(f, encoding="utf-8"))}; q = os.path.join(HERE, "DAFTAR_KONTUR.csv")
    if os.path.exists(q): D = {**{r[0]: r for r in list(csv.reader(open(q, encoding="utf-8-sig")))[1:]}, **D}
    with open(q, "w", newline="", encoding="utf-8-sig") as f: w = csv.writer(f); w.writerow(["Berkas", "Judul", "Isi"]); w.writerows(D[k] for k in sorted(D))
    [os.remove(f) for f in F]; print("%d gambar tercatat" % len(D))


if __name__ == "__main__":
    m = [x.upper() for x in sys.argv[1:]]
    for k in m or list(GAMBAR):
        if k in GAMBAR: GAMBAR[k]()
    if DAFTAR:
        with open(os.path.join(OUT, "_daftar_%s.csv" % (m[0] if m else "semua")), "w", newline="", encoding="utf-8") as f: csv.writer(f).writerows(DAFTAR)
    if not m or "DAFTAR" in m: daftar()
