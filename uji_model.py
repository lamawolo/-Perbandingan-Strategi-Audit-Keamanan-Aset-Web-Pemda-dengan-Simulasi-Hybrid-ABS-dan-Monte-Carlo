"""Verifikasi (ekstrem, analitis, trace, silang Excel-Python) dan validasi terbatas."""
import math, numpy as np, openpyxl
from scipy import stats
import simulasi_mc as m

FILE = "Model_Simulasi_ABS_MonteCarlo.xlsx"

def ubah(inp, **kw):
    """Salinan input dengan parameter diubah (beta, rasio kapasitas, pengali KEV, dll)."""
    i = dict(inp); P = dict(inp["P"]); P.update(kw); i["P"] = P
    if "prm_beta" in kw:
        i["beta_i"] = inp["beta_i"] / inp["P"]["prm_beta"] * P["prm_beta"]
    if "prm_rasioKap" in kw:
        i["groups"] = {k: (a, c / inp["P"]["prm_rasioKap"] * P["prm_rasioKap"]) for k, (a, c) in inp["groups"].items()}
    if "prm_mKEV" in kw:
        ws = openpyxl.load_workbook(FILE)["Data_Aset"]
        kev = np.array([ws.cell(r, 10).value == "Ya" for r in range(5, 5 + inp["N"])])
        i["mult"] = np.where(kev, inp["mult"] / inp["P"]["prm_mKEV"] * P["prm_mKEV"], inp["mult"])
        i["pdet"] = np.minimum(P["prm_pmax"], inp["p0"] * i["mult"])
    return i

def ekstrem(inp):
    R, N = 500, inp["N"]
    a = m.simulasi(inp, R, 7, draw=np.zeros((R, N)))
    b = m.simulasi(ubah(inp, prm_rasioKap=0), R, 7)
    c = m.simulasi(ubah(inp, prm_resid=0, prm_beta=0, prm_rasioKap=10), R, 7)
    d = m.simulasi(ubah(inp, prm_pmax=1.0), R, 7, draw=np.ones((R, N)), U=np.zeros((R, N, 24)), V=np.zeros((R, N, 24)))
    return dict(peluang_nol=[a[s]["insiden"].mean() for s in range(4)],
                kapasitas_nol=[b[s]["kerugian"].mean() for s in range(4)],
                kapasitas_besar_tanpa_sisa=[c[s]["insiden"].mean() for s in range(4)],
                peluang_satu=[d[s]["insiden"].mean() for s in range(4)])

def analitis(inp, R=4000):
    """Tanpa perbaikan dan tanpa lateral: E[insiden] = 24 x jumlah E[min(pmax, EPSS_sampel x pengali)]."""
    P = inp["P"]; k = P["prm_kappa"]; harap = 0.0
    for p0, mu in zip(inp["p0"], inp["mult"]):
        d = stats.beta(np.clip(p0, .001, .999) * k, (1 - np.clip(p0, .001, .999)) * k)
        c = P["prm_pmax"] / mu
        u = np.linspace(1e-7, 1 - 1e-7, 100001)
        harap += 24 * np.mean(np.minimum(d.ppf(u), c) * mu)
    x = m.simulasi(ubah(inp, prm_rasioKap=0, prm_beta=0), R, 11)[0]["insiden"]
    se = x.std(ddof=1) / math.sqrt(R); z = (x.mean() - harap) / se
    return harap, x.mean(), se, z, 2 * stats.norm.sf(abs(z))

def trace(inp):
    """Bulan perbaikan tiap instansi (kapasitas pecahan diakumulasi)."""
    return {k: (cap, [t for t in range(1, 25) if m._fixes(2, cap, t, inp["P"]) > 0]) for k, (_, cap) in inp["groups"].items()}

def silang_excel(inp):
    """Bilangan acak tersimpan di Excel dipakai ulang di Python; hasil harus sama dengan Hasil_Live."""
    wb = openpyxl.load_workbook(FILE, data_only=True)
    a, d, h = wb["Acak"], wb["Data_Aset"], wb["Hasil_Live"]; N = inp["N"]
    U = np.array([[a.cell(r, c).value for c in range(3, 27)] for r in range(5, 5 + N)])[None]
    V = np.array([[a.cell(r, c).value for c in range(28, 52)] for r in range(5, 5 + N)])[None]
    draw = np.array([d.cell(r, 21).value for r in range(5, 5 + N)], float)[None]
    o = m.simulasi(inp, 1, U=U, V=V, draw=draw)
    key = ["insiden", "terkompromi", "kerugian", "tinggi_belum", "bulan_tutup", "diperbaiki"]
    return max(abs(o[s][k][0] - h.cell(5 + s, 2 + j).value) for s in range(4) for j, k in enumerate(key))

def validasi_pola(inp, R=1000, seed=20261205):
    """Pola literatur: urutan berbasis risiko lebih baik daripada urutan acak; diuji uji-t berpasangan.
    Hanya urutan prioritas yang diubah (perbaikan bulanan, kapasitas sama)."""
    rng = np.random.default_rng(99); N = inp["N"]
    ws = openpyxl.load_workbook(FILE)["Data_Aset"]
    cvss = np.array([ws.cell(r, 9).value for r in range(5, 5 + N)], float)
    def urut(bobot, pdet):
        i = ubah(inp, prm_gamma=0); i["bobot"] = bobot; i["pdet"] = pdet
        return m.simulasi(i, R, seed)[2]["kerugian"]
    o = {"Acak": urut(rng.random((R, N)) + .01, np.ones(N)), "CVSS saja": urut(np.ones(N), cvss + .01),
         "EPSS saja": urut(np.ones(N), inp["p0"]), "Model S2": m.simulasi(inp, R, seed)[2]["kerugian"]}
    tes = {n: stats.ttest_rel(o["Model S2"], o[n]) for n in ["Acak", "CVSS saja", "EPSS saja"]}
    return {n: v.mean() for n, v in o.items()}, {n: (np.mean(o["Model S2"] - o[n]), t.statistic, t.pvalue) for n, t in tes.items()}

def validasi_kapasitas(inp, R=1000, seed=20261205):
    """Kapasitas model dibanding tolok ukur literatur (sekitar 1 dari 10 kerentanan per bulan)."""
    per_bulan = [np.floor(c * 24 + 1e-9) / len(a) / 24 for a, c in inp["groups"].values()]
    t = stats.ttest_1samp(per_bulan, 0.10)
    return per_bulan, t.statistic, t.pvalue

if __name__ == "__main__":
    inp = m.baca_input(FILE)
    print("Ekstrem", ekstrem(inp))
    print("Analitis (harapan, simulasi, SE, z, p)", analitis(inp))
    print("Trace", trace(inp))
    print("Selisih maksimum Excel vs Python", silang_excel(inp))
    print("Validasi pola", validasi_pola(inp))
    print("Validasi kapasitas", validasi_kapasitas(inp))
