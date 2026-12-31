import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mesh_hex import *
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt; from matplotlib.collections import PolyCollection
c = konfigurasi(); lv = sys.argv[1]; G, x, y, z, s = garis(c, c["mesh"][lv]); P, Q, t = mesh_yz(G, y, z, s); print(lv, "garis", len(x), len(y), len(z), "penampang", len(P), len(Q), "hex", len(Q) * (len(x) - 1), "simpul", len(P) * len(x), mutu_hex(P, Q, x))
d = P[Q]; A = .5 * abs((d[:, 2, 0] - d[:, 0, 0]) * (d[:, 3, 1] - d[:, 1, 1]) - (d[:, 3, 0] - d[:, 1, 0]) * (d[:, 2, 1] - d[:, 0, 1])); print("luas total", A.sum(), 198 * 209, "cincin", A[t == 1].sum() / 3, np.pi * 29, "rongga", A[t == 2].sum() / 3, np.pi * 196, "lubang", A[t == 3].sum(), np.pi * 225)
e = np.sort(np.concatenate([Q[:, [i, (i + 1) % 4]] for i in range(4)]), 1); u, n = np.unique(e, axis=0, return_counts=True); print("sisi dipakai >2:", (n > 2).sum(), "sisi tepi:", (n == 1).sum(), "keliling grid:", 2 * (len(y) + len(z) - 2))
f, a = plt.subplots(figsize=(11, 10.5)); a.add_collection(PolyCollection(d[:, :, ::-1], array=t, cmap="Pastel1", edgecolors="k", linewidths=.25)); a.set(xlim=(-105, 105), ylim=(-3, 197), aspect="equal", xlabel="z", ylabel="y"); f.savefig(sys.argv[2], dpi=110); 
