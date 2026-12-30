"""Animasi suhu S01-A dari medan FEM Python V2 M03: potongan z = 0 dan kurva suhu, 1920 x 1080, H.264.

  python animations/BUAT_ANIMASI.py      (venv dengan pyvista dan imageio-ffmpeg)
Medan tersimpan tiap 20 s. Gambar di antaranya memakai interpolasi linear, tidak ada data tambahan."""
import csv, os, sys
import numpy as np, pyvista as pv, imageio_ffmpeg
from PIL import Image, ImageDraw
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
V2 = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path[:0] = [os.path.join(V2, "figures"), os.path.join(V2, "config")]
from GAMBAR_3D import Medan, CM, INK, ABU, fo, idn, adegan, mv
SISIPAN, FPS, W, H = 5, 25, 1920, 1080; C1, C2 = "#257de0", "#f47230"


def bingkai():
    m = Medan(frame="puncak"); d = m.d; kunci = sorted(k for k in d.files if k.isdigit()); t = d["t"]; w = [0.0] + [float(t[int(k)]) for k in kunci] + [float(t[-1])]; g = m.gab(list(m.p)); idx = np.concatenate([m.p[b] for b in m.p]); g.clear_data(); g["f000"] = np.full(g.n_points, 20.71)
    for i, k in enumerate(kunci + ["akhir"], 1): g["f%03d" % i] = d[k][idx].astype(np.float32) + 20.71
    q = g.slice(normal="z", origin=(0, 0, .3)); F = np.array([np.asarray(q["f%03d" % i]) for i in range(len(w))]); keep = np.r_[True, np.diff(w) > 1e-6]; return q, np.array(w)[keep], F[keep], (20.71, float(m.d["puncak"].max()) + 20.71), m


def kurva(R, t):
    plt.rcParams["font.family"] = "Arial"; f = plt.figure(figsize=(19.2, 3.7), dpi=100); a = f.add_axes([.06, .2, .8, .68]); a.plot(R["Time_s"], R["maks"], color=C1, lw=2.4, label="Maksimum sel"); a.plot(R["Time_s"], R["evap"], color=C2, lw=2.4, label="Rata-rata evaporator"); a.set_xlim(0, t[-1]); a.set_ylim(20.65, 21.5)
    a.set_xlabel("Waktu (s)", fontsize=17, color=INK); a.set_ylabel("Suhu (°C)", fontsize=17, color=INK); a.tick_params(labelsize=15, colors=ABU, length=0); a.grid(color="#e7e7e7", lw=1); [s.set_visible(False) for s in a.spines.values()]; a.yaxis.set_major_formatter(lambda v, p: idn(v, 2)); a.legend(loc="upper left", fontsize=16, frameon=False)
    f.canvas.draw(); I = Image.fromarray(np.asarray(f.canvas.buffer_rgba())[..., :3].copy()); k = a.transData; pos = lambda x, y: (k.transform((x, y))[0], I.height - k.transform((x, y))[1]); P = lambda x, y: tuple(float(v) for v in pos(x, y)); plt.close(f); return I, P, (P(0, 21.5)[1], P(0, 20.65)[1])


def main():
    with open(os.path.join(V2, "results", "S01_A", "FEM", "M03", "riwayat_waktu.csv")) as f: r = csv.DictReader(f); B = list(r)
    R = {"Time_s": np.array([float(b["Time_s"]) for b in B]), "maks": np.array([max(float(b["Tmaks_Cell%d_C" % i]) for i in range(1, 7)) for b in B]), "evap": np.array([float(b["Tavg_evaporator_C"]) for b in B]), "I": np.array([float(b["Current_A"]) for b in B])}
    q, w, F, c, m = bingkai(); p = adegan((0, 0, 1), (0, 97, 0), 1200, 104, (1500, 590)); q["T"] = F[0].copy(); p.add_mesh(q, scalars="T", cmap=CM, clim=c, show_scalar_bar=False, ambient=1, diffuse=0, n_colors=256, interpolate_before_map=True)
    for b in m.p: e = m.benda(b).slice(normal="z", origin=(0, 0, .3)); e = e.extract_feature_edges(30, boundary_edges=True, non_manifold_edges=False, manifold_edges=False) if e.n_cells else None; e is not None and e.n_points and p.add_mesh(e, color=INK, line_width=1)
    p.renderer.ResetCameraClippingRange(); K, P, (ya, yb) = kurva(R, w); dasar = Image.new("RGB", (W, H), "white"); g = ImageDraw.Draw(dasar); g.text((50, 24), "Suhu pack S01-A, potongan memanjang z = 0", font=fo(38, True), fill=INK); g.text((50, H - 34), "FEM Python V2, mesh M03 (578.049 elemen). Skala tetap. Bukan keluaran ANSYS.", font=fo(20), fill=ABU); dasar.paste(K, (0, 680)); x0, y0, l, h = 1660, 170, 36, 440; dasar.paste(Image.fromarray(np.repeat((CM(np.linspace(1, 0, h))[:, :3] * 255).astype(np.uint8)[:, None], l, 1)), (x0, y0)); g.text((x0, y0 - 42), "Suhu (°C)", font=fo(25, True), fill=INK)
    for f in np.linspace(0, 1, 6): y = y0 + h * (1 - f); g.line((x0 + l, y, x0 + l + 8, y), fill="#9a9a9a", width=2); g.text((x0 + l + 16, y - 14), idn(c[0] + f * (c[1] - c[0]), 2), font=fo(24), fill=INK)
    T = np.unique(np.concatenate([np.linspace(a, b, SISIPAN + 1) for a, b in zip(w[:-1], w[1:])])); T = np.r_[T, [T[-1]] * FPS]; out = os.path.join(V2, "animations", "S01_A_suhu_potongan.mp4"); v = imageio_ffmpeg.write_frames(out, (W, H), fps=FPS, codec="libx264", quality=None, bitrate=None, macro_block_size=8, output_params=["-crf", "20", "-preset", "medium", "-movflags", "+faststart"]); v.send(None)
    for n, t in enumerate(T):
        i = min(np.searchsorted(w, t, "right") - 1, len(w) - 2); u = (t - w[i]) / (w[i + 1] - w[i]); q["T"][:] = (1 - u) * F[i] + u * F[i + 1]; q.GetPointData().GetArray("T").Modified(); q.Modified(); p.render(); a = p.screenshot(None, return_img=True); I = dasar.copy(); I.paste(Image.fromarray(a), (60, 82)); d = ImageDraw.Draw(I)
        d.text((1000, 26), "t = %s s     I = %s A" % (idn(t, 0), idn(np.interp(t, R["Time_s"], R["I"]), 2)), font=fo(32), fill=INK); X = P(t, 21)[0]; d.line((X, 680 + ya, X, 680 + yb), fill="#7a7a7a", width=2)
        for k, w_ in (("maks", C1), ("evap", C2)): y = np.interp(t, R["Time_s"], R[k]); Y = 680 + P(t, y)[1]; d.ellipse((X - 8, Y - 8, X + 8, Y + 8), fill=w_, outline="white", width=2); d.text((1670, 680 + (90 if k == "maks" else 150)), "%s %s °C" % ("Maks" if k == "maks" else "Evap", idn(y, 3)), font=fo(25, True), fill=INK)
        v.send(np.ascontiguousarray(np.asarray(I)))
        if n == len(T) - 1: I.save(out[:-4] + "_akhir.png")
    v.close(); p.close(); print(out, len(T), "bingkai", "%.1f s" % (len(T) / FPS), "%.1f MB" % (os.path.getsize(out) / 1e6))


if __name__ == "__main__": main()
