"""Gambar diagram model konseptual."""
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch as B, Rectangle
fig, ax = plt.subplots(figsize=(12, 7.4)); ax.set_xlim(0, 120); ax.set_ylim(0, 74); ax.axis("off")
def box(x, y, w, h, t, body, fc, fs=9.6):
    ax.add_patch(B((x, y), w, h, boxstyle="round,pad=0.3", fc=fc, ec="#1F3864"))
    ax.text(x + w / 2, y + h - 2.2, t, ha="center", va="center", fontsize=10.5, weight="bold")
    ax.text(x + w / 2, y + (h - 3.5) / 2, body, ha="center", va="center", fontsize=fs, linespacing=1.5)
def panah(a, b, **k): ax.annotate("", xy=b, xytext=a, arrowprops=dict(arrowstyle="-|>", color="#1F3864", lw=1.6, **k))
ax.add_patch(Rectangle((27, 22), 66, 50, fill=False, ls="--", lw=1.6, ec="#B22222"))
ax.text(60, 69.8, "BATAS SISTEM: aplikasi web instansi pemerintah, 24 bulan", ha="center", color="#B22222", weight="bold", fontsize=10)
box(1, 30, 22, 38, "INPUT", "Atribut aplikasi (id_aset):\nEPSS, KEV, CVSS, port,\nadmin, TLS, HSTS,\numur versi, temuan\n\nInstansi (id_instansi):\njumlah subdomain\n\nKebijakan S0–S3", "#E8F0FB")
box(29, 46, 29, 20, "Entitas: Aplikasi (id_aset)", "Status: diperbaiki (0/1),\ninsiden (0/1)\np = EPSS × pengali", "#FFF3D6")
box(62, 46, 29, 20, "Agen: Penyerang", "Insiden acak per bulan\n+ penyebaran lateral\ndalam instansi (beta)", "#FFF3D6")
box(29, 25, 62, 16, "Agen: Instansi pemerintah (id_instansi)", "Memperbaiki aplikasi sesuai kapasitas (rasio × subdomain) dan kebijakan\nPrioritas S2/S3: bobot kelas risiko × p dasar × (1 + gamma bila baru insiden)", "#FFF3D6")
box(97, 30, 22, 38, "OUTPUT (KPI)", "Total insiden\n\nKerugian (juta Rp)\n\nAplikasi terkompromi\n\nTinggi/Kritis belum\ndiperbaiki\n\nBulan kerentanan\ntertutup", "#E6F4EA")
panah((23.5, 50), (26.7, 50)); panah((93.3, 50), (96.5, 50)); panah((62, 56), (58.5, 56)); panah((44, 41.5), (44, 45.5)); panah((76, 45.5), (76, 41.5))
ax.text(61, 43.3, "status bulan t−1", ha="center", fontsize=8.5, style="italic")
box(1, 1, 58, 16, "Asumsi", "Tidak ada kerentanan baru; kapasitas tetap; semua aplikasi awalnya belum diperbaiki\nSisa peluang setelah perbaikan 10%; kerugian per insiden deterministik\nParameter belum dikalibrasi", "#F2F2F2", 9)
box(62, 1, 57, 16, "Di luar batas sistem", "Infrastruktur non-web, antrean kerja rinci, kerentanan baru,\nbiaya audit dan personel, WAF, pelatihan", "#F2F2F2", 9)
plt.tight_layout(); plt.savefig("gambar_konsep.png", dpi=200)
