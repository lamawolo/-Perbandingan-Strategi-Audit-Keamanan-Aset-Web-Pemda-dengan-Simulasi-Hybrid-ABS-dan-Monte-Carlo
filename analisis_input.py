"""Pemodelan input: pencocokan distribusi EPSS_maks + uji Kolmogorov-Smirnov (bootstrap parametrik)."""
import numpy as np, openpyxl
from scipy import stats
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt

def data_epss(path="Model_Simulasi_ABS_MonteCarlo.xlsx"):
    ws = openpyxl.load_workbook(path, data_only=True)["Data_Aset"]
    return np.array([ws.cell(r, 11).value for r in range(5, 65)
                     if ws.cell(r, 1).value and ws.cell(r, 11).value not in (None, "")], float)

KANDIDAT = {"Beta": (stats.beta, dict(floc=0, fscale=1), 2), "Lognormal": (stats.lognorm, dict(floc=0), 2),
            "Gamma": (stats.gamma, dict(floc=0), 2), "Weibull": (stats.weibull_min, dict(floc=0), 2),
            "Eksponensial": (stats.expon, dict(floc=0), 1)}

def uji(x, B=2000, seed=20261205):
    rng = np.random.default_rng(seed); hasil = []
    for nama, (d, kw, k) in KANDIDAT.items():
        par = d.fit(x, **kw)
        D = stats.kstest(x, d.cdf, args=par).statistic
        # parameter diduga dari data -> p-value KS dihitung dengan bootstrap
        lebih = 0
        for _ in range(B):
            y = d.rvs(*par, size=len(x), random_state=rng)
            if nama == "Beta":
                y = np.clip(y, 1e-9, 1 - 1e-9)
            lebih += stats.kstest(y, d.cdf, args=d.fit(y, **kw)).statistic >= D
        aic = 2 * k - 2 * np.sum(d.logpdf(x, *par))
        hasil.append((nama, par, D, (lebih + 1) / (B + 1), aic))
    return sorted(hasil, key=lambda h: h[4])

if __name__ == "__main__":
    x = data_epss()
    print("n=%d rata-rata=%.4f sd=%.4f min=%.3f maks=%.3f" % (len(x), x.mean(), x.std(ddof=1), x.min(), x.max()))
    h = uji(x, B=500)
    for n, par, D, p, aic in h:
        print("%-13s D=%.3f p=%.3f AIC=%.1f par=%s" % (n, D, p, aic, np.round(par, 4)))
    g = np.linspace(0.0005, x.max() * 1.05, 400)
    plt.figure(figsize=(7, 3.8))
    plt.step(np.sort(x), np.arange(1, len(x) + 1) / len(x), where="post", label="Data (empiris)", color="black")
    for n, par, *_ in h:
        plt.plot(g, KANDIDAT[n][0].cdf(g, *par), label=n)
    plt.xlabel("EPSS_maks"); plt.ylabel("CDF"); plt.legend(fontsize=8); plt.tight_layout()
    plt.savefig("gambar_fit_epss.png", dpi=200)
