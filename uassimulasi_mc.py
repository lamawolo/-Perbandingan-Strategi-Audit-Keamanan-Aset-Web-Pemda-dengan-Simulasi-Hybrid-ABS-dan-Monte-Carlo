"""
Mesin Monte Carlo untuk model Hybrid ABS + Monte Carlo.
Logika identik dengan rumus pada sheet Sim_S0..Sim_S3 di Model_Simulasi_ABS_MonteCarlo.xlsx.

Pemakaian (dari folder yang sama dengan file Excel):
    python simulasi_mc.py Model_Simulasi_ABS_MonteCarlo.xlsx 1000 20261205
Hasil ditulis ke file baru Hasil_MC_baru.xlsx (sheet Hasil_MC). Salin sheet tersebut ke model
(Move or Copy) untuk mengganti sheet Hasil_MC lama; model asli tidak diubah.
"""
import sys, math, datetime
import numpy as np
import openpyxl
from openpyxl.chart import BarChart, LineChart, Reference
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side

T = 24
SKEN = ["S0 Baseline", "S1 Audit periodik", "S2 Audit adaptif", "S3 Adaptif + kapasitas"]

# alamat sel parameter di sheet Parameter (dipakai builder dan mesin)
PARAM = dict(prm_T="B5", prm_pmax="B6", prm_kappa="B7",
             prm_mKEV="B9", prm_mAdm="B10", prm_kPort="B11", prm_mHSTS="B12",
             prm_mTLS="B13", prm_kUmur="B14", prm_kTemuan="B15",
             prm_beta="B17", prm_refSub="B18",
             prm_resid="B20", prm_rasioKap="B21", prm_interval="B22",
             prm_multKap="B23", prm_gamma="B24", prm_uplift="B26")
FIRST, LAST = 5, 64          # baris data di Data_Aset
NROW = LAST - FIRST + 1


def baca_input(path):
    wb = openpyxl.load_workbook(path)
    wp, wd = wb["Parameter"], wb["Data_Aset"]
    P = {k: wp[v].value for k, v in PARAM.items()}
    def tab(r1, r2, ncol):
        return [[wp.cell(r, c).value for c in range(1, ncol + 1)] for r in range(r1, r2 + 1)]
    skala = {int(a): b for a, b in tab(30, 33, 2)}
    boblay = {a: b for a, b in tab(37, 44, 2) if a}
    peta = {int(a): b for a, b in tab(47, 51, 2)}
    kelas = {a: (b, c) for a, b, c in tab(54, 57, 3)}
    inst_tab = [a for a, *_ in tab(60, 67, 1) if a]
    rows = []
    for r in range(FIRST, LAST + 1):
        v = [wd.cell(r, c).value for c in range(1, 18)]
        if v[0] not in (None, ""):
            rows.append(v)
    N = len(rows)
    col = lambda j: [x[j] for x in rows]
    inst = np.array(col(1))
    sub = np.array(col(13), float)
    p0 = np.array([ (x[10] if x[10] not in (None, "") else peta.get(int(x[14]), 0.0)) for x in rows], float)
    yes = lambda j, s="Ya": np.array([1.0 if x[j] == s else 0.0 for x in rows])
    mult = (np.where(yes(9) == 1, P["prm_mKEV"], 1) * np.where(yes(6) == 1, P["prm_mAdm"], 1)
            * (1 + P["prm_kPort"] * np.array(col(5), float))
            * np.where(yes(3, "Tidak") == 1, P["prm_mHSTS"], 1) * np.where(yes(2) == 1, P["prm_mTLS"], 1)
            * (1 + P["prm_kUmur"] * np.array(col(4), float)) * (1 + P["prm_kTemuan"] * np.array(col(7), float)))
    pdet = np.minimum(P["prm_pmax"], p0 * mult)
    beta_i = P["prm_beta"] * np.minimum(1, sub / P["prm_refSub"])
    L = np.array([skala.get(int(x[15]), 0) * boblay.get(x[11], 1) * (1 + (P["prm_uplift"] if x[12] == "Ya" else 0))
                  * (0.5 + x[8] / 20) for x in rows], float)
    bobot = np.array([kelas.get(x[16], (1, 0))[0] for x in rows], float)
    flag = np.array([kelas.get(x[16], (1, 0))[1] for x in rows], float)
    groups = {}
    for k in inst_tab:
        idx = np.where(inst == k)[0]
        if len(idx):
            groups[k] = (idx, P["prm_rasioKap"] * sub[idx].mean())
    return dict(P=P, N=N, ids=col(0), p0=p0, mult=mult, pdet=pdet, beta_i=beta_i, L=L,
                bobot=bobot, flag=flag, groups=groups)


def _fixes(s, cap, t, P):
    if s == 1:
        return math.floor(cap * P["prm_interval"] + 0.5 + 1e-9) if t % P["prm_interval"] == 0 else 0
    c = cap * P["prm_multKap"] if s == 3 else cap
    return math.floor(c * t + 1e-9) - math.floor(c * (t - 1) + 1e-9)


def simulasi(inp, R, seed=None, U=None, V=None, draw=None):
    P, N = inp["P"], inp["N"]
    rng = np.random.default_rng(seed)
    if U is None:
        U = rng.random((R, N, T)); V = rng.random((R, N, T))
    if draw is None:
        pc = np.clip(inp["p0"], 0.001, 0.999)
        draw = rng.beta(pc * P["prm_kappa"], (1 - pc) * P["prm_kappa"], size=(R, N))
    psim = np.minimum(P["prm_pmax"], draw * inp["mult"])
    tie = (16 + np.arange(1, N + 1)) / 1e9
    out = {}
    for s in range(4):
        Rm = np.zeros((R, N)); X = np.zeros((R, N)); cum = np.zeros((R, N))
        sumR = np.zeros((R, N)); totX = np.zeros((R, N))
        for t in range(1, T + 1):
            if s == 0:
                score = np.where((Rm == 0) & (cum > 0), V[:, :, t - 1], -1.0)
            elif s == 1:
                score = np.where((Rm == 0) & (t % P["prm_interval"] == 0), V[:, :, t - 1], -1.0)
            else:
                score = np.where(Rm == 0, inp["bobot"] * inp["pdet"] * (1 + P["prm_gamma"] * (X == 1)) + tie, -1.0)
            newR = Rm.copy()
            lat = np.zeros((R, N))
            for k, (idx, cap) in inp["groups"].items():
                f = _fixes(s, cap, t, P)
                if f > 0:
                    sc = score[:, idx]
                    rank = (sc[:, None, :] > sc[:, :, None]).sum(-1)
                    fix = (sc > 0) & (rank < f)
                    newR[:, idx] = np.where(Rm[:, idx] == 1, 1, fix)
            # semua aset (termasuk yang instansinya tak terdaftar) memakai kelompok id_instansi yang sama
            for k, (idx, cap) in inp["groups"].items():
                cnt = X[:, idx].sum(1, keepdims=True)
                lat[:, idx] = ((cnt - X[:, idx]) > 0)
            peff = np.minimum(P["prm_pmax"], 1 - (1 - psim * np.where(Rm == 1, P["prm_resid"], 1)) * (1 - inp["beta_i"] * lat))
            Xn = (U[:, :, t - 1] < peff).astype(float)
            Rm = newR; X = Xn; cum += X; totX += X; sumR += Rm
        closure = np.where(Rm == 1, T - sumR + 1, np.nan)
        nflag = inp["flag"].sum()
        out[s] = dict(
            insiden=totX.sum(1),
            terkompromi=(totX > 0).sum(1).astype(float),
            kerugian=(totX * inp["L"]).sum(1),
            tinggi_belum=((inp["flag"] == 1) & (Rm == 0)).sum(1) / nflag if nflag else np.zeros(R),
            bulan_tutup=np.array([np.nanmean(c) if np.isfinite(c).any() else np.nan for c in closure]),
            diperbaiki=Rm.sum(1))
    return out


METRIK = [("Total insiden (24 bulan)", "insiden", "0.0"),
          ("Aset pernah terkompromi", "terkompromi", "0.0"),
          ("Kerugian ekspektasi (juta Rp)", "kerugian", "#,##0"),
          ("Aset Tinggi/Kritis belum diperbaiki di akhir", "tinggi_belum", "0.0%"),
          ("Rata-rata bulan kerentanan tertutup", "bulan_tutup", "0.0")]

# ---------------------------------------------------------------- penulisan hasil
F = lambda **k: Font(**{"name": "Arial", "size": 10, **k})
HDR = PatternFill("solid", fgColor="1F3864")
thin = Side(style="thin", color="BFBFBF")
BRD = Border(left=thin, right=thin, top=thin, bottom=thin)


def _hdr(ws, row, col, vals):
    for j, v in enumerate(vals):
        c = ws.cell(row, col + j, v)
        c.font = F(bold=True, color="FFFFFF"); c.fill = HDR
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True); c.border = BRD


def _chart_flags(ch):
    ch.roundedCorners = False
    if ch.legend is not None:
        ch.legend.overlay = False
    if ch.title is not None:
        ch.title.overlay = False
    ch.x_axis.delete = False; ch.y_axis.delete = False


def tulis_hasil_mc(ws, out, R, seed):
    ws._charts = []
    for row in ws["A1:Z80"]:
        for c in row:
            c.value = None; c.border = Border(); c.fill = PatternFill()
    ws["A1"] = "HASIL MONTE CARLO (ABS) - DISTRIBUSI ANTAR ULANGAN"; ws["A1"].font = F(bold=True, size=14)
    ws["A2"] = ("Nilai statis hasil mesin simulasi_mc.py: %d ulangan, seed %d, dibuat %s. Menggunakan parameter dan data "
                "pada sheet Parameter dan Data_Aset saat dibuat. Jika parameter atau data diubah, jalankan ulang skrip "
                "(lihat Ringkasan). Angka acak yang sama dipakai untuk keempat skenario (common random numbers).") % (
                R, seed, datetime.date.today().isoformat())
    ws["A2"].font = F(italic=True); ws["A2"].alignment = Alignment(wrap_text=True, vertical="top")
    ws.merge_cells("A2:H2"); ws.row_dimensions[2].height = 54
    _hdr(ws, 5, 1, ["Ukuran", "Skenario", "Rata-rata", "Simpangan baku", "P5", "Median", "P95"])
    r = 6
    for nama, key, fmt in METRIK:
        for s in range(4):
            x = out[s][key]
            vals = [np.nanmean(x), np.nanstd(x, ddof=1), np.nanpercentile(x, 5), np.nanpercentile(x, 50), np.nanpercentile(x, 95)]
            ws.cell(r, 1, nama); ws.cell(r, 2, SKEN[s])
            for j, v in enumerate(vals):
                ws.cell(r, 3 + j, float(v)).number_format = fmt
            for c in range(1, 8):
                ws.cell(r, c).font = F(); ws.cell(r, c).border = BRD
            r += 1
    ws["A26"] = ("Catatan: 'bulan tertutup' hampir deterministik karena ditentukan kapasitas perbaikan; hanya aset yang sempat diperbaiki dihitung. "
                 "S1 lebih buruk dari S0 karena perbaikan ditunda ke bulan audit, sedangkan S0 langsung menangani aset yang pernah terkena insiden: ini akibat asumsi model, bukan temuan umum.")
    ws["A26"].font = F(italic=True); ws["A26"].alignment = Alignment(wrap_text=True, vertical="top"); ws.merge_cells("A26:G26"); ws.row_dimensions[26].height = 42
    # perbandingan (rumus merujuk tabel di atas) ; kerugian rata2 baris 14-17, insiden baris 6-9
    ws["A28"] = "Perbandingan antar skenario"; ws["A28"].font = F(bold=True, size=12)
    _hdr(ws, 29, 1, ["Perbandingan", "Penurunan rata-rata insiden", "Penurunan rata-rata kerugian", "Peluang kerugian lebih rendah"])
    pairs = [(1, 0), (2, 1), (3, 2), (2, 0), (3, 0)]
    for k, (a, b) in enumerate(pairs):
        rr = 30 + k
        ws.cell(rr, 1, "%s vs %s" % (SKEN[a][:2], SKEN[b][:2]))
        ws.cell(rr, 2, "=1-C%d/C%d" % (6 + a, 6 + b)).number_format = "0.0%"
        ws.cell(rr, 3, "=1-C%d/C%d" % (14 + a, 14 + b)).number_format = "0.0%"
        ws.cell(rr, 4, float(np.mean(out[a]["kerugian"] < out[b]["kerugian"]))).number_format = "0.0%"
        for c in range(1, 5):
            ws.cell(rr, c).font = F(); ws.cell(rr, c).border = BRD
    ws["A35"] = "Penurunan = 1 - rata-rata skenario pertama / rata-rata skenario pembanding. Peluang dihitung berpasangan per ulangan."
    ws["A35"].font = F(italic=True)
    # histogram kerugian
    ws["A37"] = "Distribusi kerugian (proporsi ulangan per kelas)"; ws["A37"].font = F(bold=True, size=12)
    allv = np.concatenate([out[s]["kerugian"] for s in range(4)])
    edges = np.linspace(allv.min(), allv.max() + 1e-9, 21)
    _hdr(ws, 38, 1, ["Batas atas kelas (juta Rp)"] + SKEN)
    for k in range(20):
        ws.cell(39 + k, 1, float(edges[k + 1])).number_format = "#,##0"
        for s in range(4):
            h = np.histogram(out[s]["kerugian"], bins=edges)[0][k] / R
            ws.cell(39 + k, 2 + s, float(h)).number_format = "0.0%"
        for c in range(1, 6):
            ws.cell(39 + k, c).font = F(); ws.cell(39 + k, c).border = BRD
    # grafik
    b = BarChart(); b.type = "col"; b.title = "Kerugian ekspektasi rata-rata (juta Rp)"
    b.add_data(Reference(ws, min_col=3, min_row=14, max_row=17), titles_from_data=False)
    b.set_categories(Reference(ws, min_col=2, min_row=14, max_row=17)); b.legend = None
    b.y_axis.title = "juta Rp"; b.height = 8; b.width = 16; _chart_flags(b)
    ws.add_chart(b, "J5")
    l = LineChart(); l.title = "Distribusi kerugian per skenario"
    l.add_data(Reference(ws, min_col=2, max_col=5, min_row=38, max_row=58), titles_from_data=True)
    l.set_categories(Reference(ws, min_col=1, min_row=39, max_row=58))
    l.y_axis.title = "Proporsi ulangan"; l.x_axis.title = "Batas atas kelas kerugian (juta Rp)"
    l.y_axis.number_format = "0%"; l.height = 9; l.width = 16; _chart_flags(l)
    ws.add_chart(l, "J22")
    for col, w in zip("ABCDEFG", (44, 26, 16, 18, 14, 14, 14)):
        ws.column_dimensions[col].width = w


if __name__ == "__main__":
    src = sys.argv[1]; R = int(sys.argv[2]) if len(sys.argv) > 2 else 1000
    seed = int(sys.argv[3]) if len(sys.argv) > 3 else 20261205
    inp = baca_input(src)
    out = simulasi(inp, R, seed)
    wb = openpyxl.Workbook(); ws = wb.active; ws.title = "Hasil_MC"
    tulis_hasil_mc(ws, out, R, seed)
    dst = "Hasil_MC_baru.xlsx"
    wb.save(dst)
    print("Selesai ->", dst, "(salin sheet Hasil_MC ke model, ganti sheet lama)")
