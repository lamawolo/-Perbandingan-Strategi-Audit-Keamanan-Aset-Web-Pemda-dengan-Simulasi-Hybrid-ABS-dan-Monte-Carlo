"""Uji-t berpasangan, ANOVA pengukuran berulang, dan sensitivitas."""
import itertools, numpy as np
from scipy import stats
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import simulasi_mc as m
from uji_model import ubah, FILE

def berpasangan(out, key):
    baris = []
    for a, b in itertools.combinations(range(4), 2):
        d = out[a][key] - out[b][key]; n = len(d); se = d.std(ddof=1) / n ** .5
        t = stats.ttest_rel(out[a][key], out[b][key]); h = stats.t.ppf(.975, n - 1) * se
        baris.append([a, b, d.mean(), d.mean() - h, d.mean() + h, t.statistic, t.pvalue, d.mean() / d.std(ddof=1)])
    # koreksi Holm
    urut = np.argsort([r[6] for r in baris]); maks = 0
    for i, j in enumerate(urut):
        maks = max(maks, min(1, baris[j][6] * (len(baris) - i))); baris[j].append(maks)
    return baris

def anova_rm(out, key):
    Y = np.column_stack([out[s][key] for s in range(4)]); n, k = Y.shape; g = Y.mean()
    ssk = n * ((Y.mean(0) - g) ** 2).sum(); sss = k * ((Y.mean(1) - g) ** 2).sum()
    sse = ((Y - g) ** 2).sum() - ssk - sss
    F = (ssk / (k - 1)) / (sse / ((n - 1) * (k - 1)))
    # epsilon Greenhouse-Geisser
    S = np.cov(Y, rowvar=False); C = np.eye(k) - 1 / k; S = C @ S @ C
    eps = np.trace(S) ** 2 / ((k - 1) * np.trace(S @ S))
    df1, df2 = eps * (k - 1), eps * (k - 1) * (n - 1)
    return F, df1, df2, stats.f.sf(F, df1, df2), ssk / (ssk + sse), stats.friedmanchisquare(*Y.T)

KASUS = [("Dasar", {}), ("beta = 0", dict(prm_beta=0)), ("beta = 0,16", dict(prm_beta=.16)),
         ("Kapasitas 0,02", dict(prm_rasioKap=.02)), ("Kapasitas 0,05", dict(prm_rasioKap=.05)),
         ("Kapasitas 0,10", dict(prm_rasioKap=.10)), ("Pengali KEV 3", dict(prm_mKEV=3)),
         ("kappa 10", dict(prm_kappa=10)), ("kappa 200", dict(prm_kappa=200)),
         ("Residual 0,3", dict(prm_resid=.3)), ("gamma = 0", dict(prm_gamma=0))]

def sensitivitas(inp, R=500, seed=7):
    return [(n, [o[s]["kerugian"].mean() for s in range(4)]) for n, kw in KASUS
            for o in [m.simulasi(ubah(inp, **kw), R, seed)]]

if __name__ == "__main__":
    inp = m.baca_input(FILE); out = m.simulasi(inp, 1000, 20261205)
    for key in ["kerugian", "insiden"]:
        print(key, "ANOVA", anova_rm(out, key))
        for r in berpasangan(out, key):
            print("S%d-S%d selisih=%.2f CI95=[%.2f, %.2f] t=%.1f p=%.3g dz=%.2f p_Holm=%.3g" % tuple(r))
    s = sensitivitas(inp)
    for n, v in s:
        print(n, [round(x) for x in v])
    y = np.arange(len(s)); plt.figure(figsize=(7, 5))
    for j, nm in enumerate(["S0", "S1", "S2", "S3"]):
        plt.plot([v[j] / 1000 for _, v in s], y, "o", label=nm)
    plt.yticks(y, [n for n, _ in s]); plt.gca().invert_yaxis(); plt.grid(alpha=.3)
    plt.xlabel("Kerugian rata-rata (miliar Rp)"); plt.legend(); plt.tight_layout()
    plt.savefig("gambar_sensitivitas.png", dpi=200)
