# Simulasi Hybrid ABS + Monte Carlo: strategi audit aplikasi web instansi pemerintah

id_instansi = instansi pemerintah; id_aset = aplikasi perangkat lunak pada instansi.
Data AST-0002 s.d. AST-0040 adalah data ilustrasi sintetis.

## Menjalankan
    pip install -r requirements.txt
    python simulasi_mc.py Model_Simulasi_ABS_MonteCarlo.xlsx 1000 20261205
    python analisis_input.py
    python uji_model.py
    python analisis_statistik.py
    python buat_diagram.py

## Seed
- 20261205: eksperimen utama, uji statistik, bootstrap KS
- 7: sensitivitas dan uji ekstrem
- 11: perbandingan analitis
- 99: urutan acak pada validasi pola

simulasi_mc.py (mesin) tidak diubah. Skrip lain memakai fungsinya.
uji_model.silang_excel membaca bilangan acak yang tersimpan di file Excel; jika file dihitung ulang (F9) lalu disimpan,
perbandingan tetap berlaku karena Hasil_Live ikut tersimpan.
