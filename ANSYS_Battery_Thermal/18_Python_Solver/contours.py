"""Kontur PNG dan animasi MP4 dari bidang suhu tersimpan (_cache/<ID>.npz). BUKAN ANSYS.
Pakai: python contours.py kontur|animasi ID [ID...]
Skala warna sama di dalam satu kelompok pembanding: {S01_A, S01_B}, {X05_A}, {T01..T03, A dan B}."""
import os, sys
import numpy as np
import cv2
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, Normalize
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
import pack
from fvm import _flux

R = pack.ROOT; CACHE = os.path.join(R, "18_Python_Solver", "_cache"); RES = os.path.join(R, "11_Simulation_Results", "Python_FVM")
SCALE = {"S01_A": ["S01_A", "S01_B"], "S01_B": ["S01_A", "S01_B"], "X05_A": ["X05_A"]}
TEO = ["T01_A", "T02_A", "T03_A", "T01_B", "T02_B", "T03_B"]
HEAT = LinearSegmentedColormap.from_list("panas", ["#fff4e6", "#fdc98a", "#f47230", "#b5301c", "#4a0d12"])
FLUX = LinearSegmentedColormap.from_list("fluks", ["#eef5fd", "#9dc8f7", "#338ced", "#1757ac", "#0a2547"])
plt.rcParams.update({"font.family": "Arial", "font.size": 8.5, "axes.edgecolor": "#c2c2c2", "axes.labelcolor": "#444444", "xtick.color": "#666666", "ytick.color": "#666666", "axes.titlesize": 9, "axes.titlelocation": "left"})
idn = lambda v, f="%.2f": (f % v).replace(".", ",").replace("-", "−")
FMT = plt.FuncFormatter(lambda v, p: ("%.4g" % v).replace(".", ","))


def load(s):
    z = np.load(os.path.join(CACHE, s + ".npz")); return {k: z[k] for k in z.files}


def case(s):
    d = pack.load_json("07_ANSYS_Mechanical", "scenarios.json"); c = next(x for g in d.values() for x in g if x["id"] == s); g, P = pack.defaults()
    return c, pack.build(g, P, 5.0, s[-1])


def limits(s, metric):
    values = [pack.load_json("11_Simulation_Results", "Python_FVM", i, "ringkasan.json")
              for i in SCALE.get(s, TEO)]
    low = min(v["T0_C"] for v in values) if metric == "Tmaks_sel_C" else 0.
    return Normalize(low, max(v[metric] for v in values))


def mask(m, F): return np.where(m.active, F, np.nan)


def cut(m, F, a, v):
    i = int(np.clip(np.searchsorted(m.f[a] * 1e3, v) - 1, 0, m.n[a] - 1)); return np.take(F, i, a)


VIEW = {"depan": (2, .1, "Potongan depan, z = 0", "x (mm)", "y (mm)"), "atas": (1, 73, "Potongan atas, y = 73 mm", "x (mm)", "z (mm)"), "samping": (0, -21, "Potongan samping, Sel 3 (x = −21 mm)", "z (mm)", "y (mm)")}


def panel(ax, m, F, view, cmap, norm):
    a, v, ttl, xl, yl = VIEW[view]; S = cut(m, F, a, v); x, y, z = (f * 1e3 for f in m.f)
    X, Y, D = (x, y, S.T) if a == 2 else (x, z, S.T) if a == 1 else (z, y, S)
    im = ax.pcolormesh(X, Y, D, cmap=cmap, norm=norm, shading="flat"); ax.set_aspect("equal"); ax.set_title(ttl); ax.set_xlabel(xl); ax.set_ylabel(yl)
    g = m.g; k = dict(fill=False, ec="#191919", lw=.6)
    if a == 0: ax.add_patch(plt.Rectangle((-g["cell_z"] / 2, 0), g["cell_z"], g["cell_y"], **k))
    else:
        for i, x0 in enumerate(m.xs):
            ax.add_patch(plt.Rectangle((x0, 0 if a == 2 else -g["cell_z"] / 2), g["cell_x"], g["cell_y"] if a == 2 else g["cell_z"], **k))
            ax.text(x0 + 11, 156 if a == 2 else 41, str(i + 1), ha="center", va="center", fontsize=8, color="#191919")
    return im


def iso(ax, m, F, cmap, norm):
    """Permukaan enam sel (sisi depan, kanan, atas) dan rangka boks."""
    f = [v * 1e3 for v in m.f]
    for b in m.box:
        for a in range(3):
            o = [k for k in range(3) if k != a]; e = b[a].stop
            # Rekonstruksi suhu di muka dari fluks dan hambatan setengah volume.
            left = list(b); left[a] = e - 1
            right = list(b); right[a] = e
            face = [slice(q.start + 1, q.stop + 1) for q in b]; face[a] = e + 1
            flujo = m.G[a][tuple(face)] * (F[tuple(left)] - F[tuple(right)]) / m.area[a][tuple(left)]
            S = F[tuple(left)] - flujo * m.half[a][tuple(left)]
            U, V = f[o[0]][b[o[0]].start:b[o[0]].stop + 1], f[o[1]][b[o[1]].start:b[o[1]].stop + 1]; poly, col = [], []
            for i in range(len(U) - 1):
                for j in range(len(V) - 1):
                    q = []
                    for u, v in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)):
                        p = [0] * 3; p[a] = f[a][e]; p[o[0]] = U[u]; p[o[1]] = V[v]; q.append((p[0], -p[2], p[1]))     # y model = tegak
                    poly.append(q); col.append(cmap(norm(S[i, j])))
            ax.add_collection3d(Poly3DCollection(poly, facecolors=col, edgecolors=col, linewidths=.2))
    X, Y, Z = m.g["outer_x"] / 2, (-m.g["wall"], m.g["chamber_y"] + m.g["wall"]), m.g["outer_z"] / 2
    c = lambda s, t, y: (s * X, t * Z, y)
    for y in Y:
        r = [c(-1, -1, y), c(1, -1, y), c(1, 1, y), c(-1, 1, y), c(-1, -1, y)]; ax.plot(*zip(*r), color="#8a8a8a", lw=.7)
    for s in (-1, 1):
        for t in (-1, 1): ax.plot(*zip(c(s, t, Y[0]), c(s, t, Y[1])), color="#8a8a8a", lw=.7)
    ax.set_box_aspect((344, 209, 198)); ax.view_init(24, -58); ax.set_axis_off(); ax.set_xlim(-172, 172); ax.set_ylim(-104.5, 104.5); ax.set_zlim(-2, 196)


def title(c, extra):
    source = "arus terukur" if c["id"][0] != "T" else "arus teoretis"
    bc = "pendinginan parametrik" if c["id"][-1] == "B" else "tanpa pendinginan aktif"
    return "%s · %s · %s\n%s" % (c["id"], source, bc, extra)


def bar(f, im, ax, lab):
    cb = f.colorbar(im, ax=ax, shrink=.85, pad=.02, format=FMT); cb.set_label(lab); cb.outline.set_visible(False)


def contact_plot(c, m, E, q, out, foot):
    """Sebaran di sisi tembaga y=0− dan perpindahan energi dari sel ke lantai."""
    s = c["id"]
    j = m.box[0][1].start
    Q = m.G[1][1:-1, j+1, 1:-1] * np.nan_to_num(E[:, j, :] - E[:, j-1, :])
    A = m.area[1][:, j-1, :]
    cu = E[:, j-1, :] + Q / A * m.half[1][:, j-1, :]
    cell = np.isin(m.body[:, j, :], range(1, 7))
    qf = np.where(cell, Q / A, np.nan)
    x, _, z = (v * 1e3 for v in m.f)
    f, ax = plt.subplots(2, 1, figsize=(6.8, 7.8), constrained_layout=True)
    t = limits(s, "Tmaks_sel_C")
    fh = limits(s, "fluks_maks_sel_Wm2")
    # Rentang simetris bersama agar perubahan arah terbaca pada antarmuka.
    lim = 2 * fh.vmax
    if np.nanmax(np.abs(qf)) > lim: raise ValueError("Fluks kontak melampaui legenda")
    for a, arr, cm, norm, ttl, lab in [
        (ax[0], cu, HEAT, t, "Permukaan lantai tembaga", "Suhu (°C)"),
        (ax[1], qf, "RdBu_r", Normalize(-lim, lim), "Kontak dasar sel · positif menuju tembaga", "Fluks normal (W/m²)")]:
        im = a.pcolormesh(x, z, arr.T, cmap=cm, norm=norm)
        a.set_aspect("equal"); a.set_xlabel("x (mm)"); a.set_ylabel("z (mm)"); a.set_title(ttl)
        for k, b in enumerate(m.box):
            a.add_patch(plt.Rectangle((m.xs[k], -m.g["cell_z"]/2), m.g["cell_x"], m.g["cell_z"], ec="#191919", fill=False, lw=.6))
            a.text(m.xs[k] + m.g["cell_x"]/2, 40, str(k+1), ha="center")
        bar(f, im, a, lab)
    f.suptitle(title(c, "Antarmuka sel dan evaporator, akhir rekaman") + "\n" + foot, fontsize=8.5)
    f.savefig(os.path.join(out, s+"_kontak_evaporator.png"), dpi=300); plt.close(f)
    # Vektor bertanda, satu baris per volume sel. Besaran normanya juga disimpan.
    idx = np.where((m.body >= 1) & (m.body <= 6))
    data = np.column_stack([m.body[idx], *[m.c[k][idx[k]] * 1e3 for k in range(3)], E[idx], *[v[idx] for v in q], np.sqrt(sum(v[idx]**2 for v in q))])
    np.savetxt(os.path.join(out, "..", "medan_sel_akhir.csv"), data, fmt="%.8g", delimiter=",",
               header="Sel,x_mm,y_mm,z_mm,T_C,qx_Wm2,qy_Wm2,qz_Wm2,q_total_Wm2", comments="")
    idx = np.where(cell)
    np.savetxt(os.path.join(out, "..", "kontak_akhir.csv"),
               np.column_stack([m.body[:, j, :][idx], m.c[0][idx[0]]*1e3, m.c[2][idx[1]]*1e3, A[idx], cu[idx], qf[idx], Q[idx]]),
               fmt="%.9g", delimiter=",", header="Sel,x_mm,z_mm,A_m2,T_Cu_C,q_ke_Cu_Wm2,Q_ke_Cu_W", comments="")


def contour(s):
    c, m = case(s); z = load(s); out = os.path.join(RES, s, "kontur"); os.makedirs(out, exist_ok=True); T0 = float(z["T0"]); norm = limits(s, "Tmaks_sel_C"); lab = "Suhu (°C)"
    n = z["langkah"][-1]
    foot = "Simulasi FVM Python · skala bersama " + ", ".join(SCALE.get(s, TEO))
    F = lambda i: mask(m, z["rise"][i].astype(float) + T0)
    def display(t):
        # Interpolasi hanya untuk gambar, bukan untuk mencari puncak atau integrasi energi.
        j = int(np.clip(np.searchsorted(z["t"], t), 1, len(z["t"]) - 1))
        w = np.clip((t - z["t"][j-1]) / (z["t"][j] - z["t"][j-1]), 0., 1.)
        return (1 - w) * F(j-1) + w * F(j)
    f, ax = plt.subplots(5, 1, figsize=(5.6, 14.2), constrained_layout=True)
    for a, q in zip(ax, (0, 25, 50, 75, 100)):
        t = z["t"][-1] * q / 100
        im = panel(a, m, display(t), "depan", HEAT, norm)
        a.set_title("%d%% durasi, t = %s menit" % (q, idn(t / 60, "%.1f")))
    bar(f, im, ax, lab); f.suptitle(title(c, "Potongan depan z = 0 · interpolasi waktu untuk tampilan") + "\n" + foot, fontsize=8.5); f.savefig(os.path.join(out, s + "_suhu_0-100persen.png"), dpi=300); plt.close(f)
    E = mask(m, z["akhir"].astype(float))
    for v in ("depan", "atas", "samping"):
        f, a = plt.subplots(figsize=(6.6, 4.3), constrained_layout=True); bar(f, panel(a, m, E, v, HEAT, norm), a, lab); f.suptitle(title(c, "Akhir discharge") + "\n" + foot, fontsize=8.5); f.savefig(os.path.join(out, "%s_akhir_%s.png" % (s, v)), dpi=300); plt.close(f)
    f = plt.figure(figsize=(6.8, 4.6)); a = f.add_axes([0, 0, .86, .9], projection="3d"); iso(a, m, E, HEAT, norm); cx = f.add_axes([.87, .2, .02, .55]); cb = f.colorbar(plt.cm.ScalarMappable(norm, HEAT), cax=cx, format=FMT); cb.set_label(lab); cb.outline.set_visible(False)
    f.suptitle(title(c, "Permukaan sel, akhir discharge") + "\n" + foot, fontsize=8.5); f.savefig(os.path.join(out, s + "_akhir_isometrik.png"), dpi=300); plt.close(f)
    r = E[tuple(m.box[2])]; b = m.box[2]; f, ax = plt.subplots(1, 2, figsize=(6.6, 4.4), constrained_layout=True); nn = norm; i = r.shape[0] // 2; k = r.shape[2] // 2
    e = [m.f[q][b[q].start:b[q].stop + 1] * 1e3 for q in range(3)]
    ax[0].pcolormesh(e[2], e[1], r[i], cmap=HEAT, norm=nn); ax[1].pcolormesh(e[0], e[1], r[:, :, k].T, cmap=HEAT, norm=nn); im = plt.cm.ScalarMappable(nn, HEAT)
    for a, x, t in zip(ax, ("z (mm)", "x (mm), arah tebal"), ("Bidang tengah tebal sel", "Bidang z = 0")): a.set_aspect("equal"); a.set_xlabel(x); a.set_ylabel("y (mm)"); a.set_title(t)
    bar(f, im, ax, lab); f.suptitle(title(c, "Bagian dalam Sel 3, akhir rekaman") + "\n" + foot, fontsize=8.5); f.savefig(os.path.join(out, s + "_dalam_sel3.png"), dpi=300); plt.close(f)
    # Fluks panas pada akhir rekaman dari bidang float32.
    x = np.zeros(m.G[0].shape); x[1:-1, 1:-1, 1:-1] = np.where(m.active, z["akhir"].astype(float) - T0, 0); q = [np.zeros(m.n) for _ in range(3)]; _flux(x, *m.G, *m.d, *q)
    contact_plot(c, m, E, q, out, foot)
    mag = np.full(m.n, np.nan)
    for b in m.box: mag[b] = np.sqrt(sum(v[b] ** 2 for v in q))
    f, ax = plt.subplots(2, 1, figsize=(6.4, 6.6), constrained_layout=True); nn = limits(s, "fluks_maks_sel_Wm2")
    for a, v in zip(ax, ("depan", "atas")): im = panel(a, m, mag, v, FLUX, nn)
    bar(f, im, ax, "Fluks panas total di dalam sel (W/m²)"); f.suptitle(title(c, "Fluks panas, akhir rekaman") + "\n" + foot, fontsize=8.5); f.savefig(os.path.join(out, s + "_fluks_akhir.png"), dpi=300); plt.close(f)
    h = np.genfromtxt(os.path.join(RES, s, "riwayat_waktu.csv"), delimiter=",", names=True)
    info = pack.load_json("11_Simulation_Results", "Python_FVM", s, "ringkasan.json")
    j = int(np.argmin(abs(h["Time_s"] - info["hotspot"]["waktu_s"])))
    f, a = plt.subplots(figsize=(6.6, 4.3), constrained_layout=True); bar(f, panel(a, m, display(h["Time_s"][j]), "depan", HEAT, norm), a, lab); a.plot(h["hotspot_x_mm"][j], h["hotspot_y_mm"][j], "o", mfc="none", mec="white", ms=11, mew=1.8)
    a.annotate("Titik terpanas %s °C\nt = %s menit" % (idn(h["Tmaks_sel_C"][j]), idn(h["Time_s"][j] / 60, "%.1f")), (h["hotspot_x_mm"][j], h["hotspot_y_mm"][j]), xytext=(-150, 176), fontsize=8, arrowprops=dict(arrowstyle="-", lw=.8), bbox=dict(fc="white", ec="none", alpha=.85))
    f.suptitle(title(c, "Lokasi titik terpanas") + "\n" + foot, fontsize=8.5); f.savefig(os.path.join(out, s + "_hotspot.png"), dpi=300); plt.close(f); print("kontur", s, flush=True)


def animate(s):
    c, m = case(s); z = load(s); T0 = float(z["T0"]); norm = limits(s, "Tmaks_sel_C"); h = np.genfromtxt(os.path.join(RES, s, "riwayat_waktu.csv"), delimiter=",", names=True); t = h["Time_s"] / 60
    f = plt.figure(figsize=(9.6, 7.2), dpi=100); g = f.add_gridspec(3, 2, height_ratios=[1.45, 1.1, .8], width_ratios=[1, .025], hspace=.42, wspace=.03, left=.08, right=.92, top=.885, bottom=.07)
    ax = [f.add_subplot(g[i, 0]) for i in range(3)]; F = lambda i: mask(m, z["rise"][i].astype(float) + T0)
    im = [panel(ax[k], m, F(0), v, HEAT, norm) for k, v in enumerate(("depan", "atas"))]; cb = f.colorbar(im[0], cax=f.add_subplot(g[:2, 1]), format=FMT); cb.set_label("Suhu (°C)"); cb.outline.set_visible(False)
    a = ax[2]; a.plot(t, h["Tmaks_sel_C"] - T0, color="#c2c2c2", lw=1.2); line, = a.plot([], [], color="#f47230", lw=2); dot, = a.plot([], [], "o", color="#f47230", ms=7, mec="white"); a.set_xlabel("Waktu (menit)"); a.set_ylabel("Kenaikan\nmaksimum (K)"); a.set_xlim(0, t[-1]); a.grid(color="#e7e7e7", lw=.6)
    for s_ in ("top", "right"): a.spines[s_].set_visible(False)
    a.xaxis.set_major_formatter(FMT); a.yaxis.set_major_formatter(FMT); f.text(.08, .960, title(c, "Simulasi FVM Python").replace("\n", " · "), fontsize=10); lab = f.text(.08, .928, "", fontsize=9, color="#444444")
    p = os.path.join(R, "15_Animations", s + ".mp4"); w = None
    os.makedirs(os.path.dirname(p), exist_ok=True)
    # Gunakan lapisan tetap untuk sumbu. Hanya warna, waktu dan kurva perlu diperbarui.
    for artist in [*im, line, dot, lab]: artist.set_animated(True)
    f.canvas.draw()
    background = f.canvas.copy_from_bbox(f.bbox)
    for i in range(len(z["t"])):
        E = F(i)
        for k, v in enumerate(("depan", "atas")): im[k].set_array(cut(m, E, *VIEW[v][:2]).T.ravel())
        n = int(np.argmin(abs(h["Time_s"] - z["t"][i]))); line.set_data(t[:n + 1], h["Tmaks_sel_C"][:n + 1] - T0); dot.set_data([t[n]], [h["Tmaks_sel_C"][n] - T0])
        lab.set_text("t = %s menit   arus %s A   suhu maksimum %s °C" % (idn(t[n], "%.1f"), idn(h["Current_A"][n], "%.1f"), idn(h["Tmaks_sel_C"][n])))
        f.canvas.restore_region(background)
        for axis, mesh in zip(ax, im):
            for artist in [mesh, *axis.patches, *axis.texts]: axis.draw_artist(artist)
        for artist in (line, dot, lab): f.draw_artist(artist)
        B = cv2.cvtColor(np.asarray(f.canvas.buffer_rgba()), cv2.COLOR_RGBA2BGR)
        if w is None:
            w = cv2.VideoWriter(p, cv2.VideoWriter_fourcc(*"mp4v"), 12, (B.shape[1], B.shape[0]))
            if not w.isOpened(): raise IOError("Encoder MPEG-4 tidak tersedia")
        w.write(B)
        if i == len(z["t"]) - 1: [w.write(B) for _ in range(12)]
    w.release(); plt.close(f); v = cv2.VideoCapture(p)
    count = 0
    while v.read()[0]: count += 1
    v.release()
    if count != len(z["t"]) + 12: raise IOError("Animasi tidak lengkap: " + s)
    print("animasi", s, count, "bingkai", os.path.getsize(p) // 1024, "KB", flush=True)


if __name__ == "__main__":
    for s in sys.argv[2:]: dict(kontur=contour, animasi=animate)[sys.argv[1]](s)
