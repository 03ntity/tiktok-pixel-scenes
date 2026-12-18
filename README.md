<div align="center">

# 🎞️ TikTok Pixel Scenes

**Empat adegan animasi pixel art, satu romantis dan tiga galau, siap direkam jadi konten TikTok.**

Python murni dan tkinter bawaan · tanpa `pip install` · musik latar dibuat langsung oleh program

![Python](https://img.shields.io/badge/Python-3.x-3776AB?logo=python&logoColor=white)
![Dependencies](https://img.shields.io/badge/dependencies-none-brightgreen)
![GUI](https://img.shields.io/badge/GUI-tkinter-ff69b4)
![Platform](https://img.shields.io/badge/music-Windows-0078D6?logo=windows&logoColor=white)

</div>

---

## ✨ Pratinjau

<table>
  <tr>
    <td align="center" width="50%">
      <img src="assets/the-empty-swing.gif" alt="The empty swing" width="100%"><br>
      <b>The empty swing</b><br><code>empty_pg.py</code>
    </td>
    <td align="center" width="50%">
      <img src="assets/the-last-bus.gif" alt="The last bus" width="100%"><br>
      <b>The last bus</b><br><code>rain_halte.py</code>
    </td>
  </tr>
  <tr>
    <td align="center">
      <img src="assets/the-corner.gif" alt="The corner" width="100%"><br>
      <b>The corner</b><br><code>road.py</code>
    </td>
    <td align="center">
      <img src="assets/loves-me-loves-me-not.gif" alt="Loves me, loves me not" width="62%"><br>
      <b>Loves me, loves me not</b><br><code>flowers.py</code>
    </td>
  </tr>
</table>

> GIF di atas hanya potongan pendek. Adegan aslinya berjalan mulus di 30 fps, lengkap dengan musik.

---

## 🎬 Daftar adegan

| Adegan | File | Suasana | Durasi | Cerita |
|---|---|---|---|---|
| 🌸 **Loves me, loves me not** | [`flowers.py`](flowers.py) | Romantis | ± 25 dtk | Kelopak bunga dicabut satu per satu, *"loves me… loves me not…"*, lalu bunga berubah jadi hati dengan pesan *"I LOVE YOU ♥"*. Nama pasangan bisa ditampilkan di akhir. |
| 🍂 **The empty swing** | [`empty_pg.py`](empty_pg.py) | Sedih | ± 49 dtk | Ayunan kosong di taman saat senja musim gugur. Ada kilas balik kenangan berdua, lalu ayunan bergerak sendiri dan tokohnya belajar merelakan. |
| 🌧️ **The last bus** | [`rain_halte.py`](rain_halte.py) | Sedih | ± 50 dtk | Menunggu di halte saat hujan malam. Chat hanya *dibaca*, lalu bus terakhir datang, tapi kamu tidak ada di dalamnya. |
| 🏙️ **The corner** | [`road.py`](road.py) | Gamon | ± 51 dtk | Menunggu berhari-hari di sudut jalan tempat pertama bertemu: hujan, masuk berita, musim dingin, sampai melihat dia lewat bersama orang baru. |

---

## 🚀 Cara menjalankan

Cukup punya **Python 3**. Tidak ada library tambahan yang perlu dipasang.

```bash
git clone https://github.com/03ntity/tiktok-pixel-scenes.git
cd tiktok-pixel-scenes

python flowers.py      # atau: empty_pg.py, rain_halte.py, road.py
```

Jendela akan terbuka dan ukurannya otomatis disesuaikan dengan layar.

> **Linux:** kalau muncul error `No module named tkinter`, pasang dulu dengan `sudo apt install python3-tk`.

### ⌨️ Kontrol

| Tombol | Fungsi |
|---|---|
| <kbd>M</kbd> | Musik latar nyala/mati (hanya di Windows) |
| <kbd>R</kbd> | Ulang adegan dari awal |
| <kbd>Esc</kbd> | Keluar |
| Klik gambar | Ulang adegan (setelah adegan selesai) |

---

## 🛠️ Ubah teksnya sendiri

Setiap file punya blok **PENGATURAN** di bagian paling atas. Ganti nilainya, simpan, lalu jalankan ulang.

```python
# =====================================================================
#  PENGATURAN - ubah teksnya sesukamu
# =====================================================================
NARASI = [
    'WE USED TO COME HERE',
    'EVERY AUTUMN',
    ...
]
KECEPATAN = 1.0    # 0.5 = lebih lambat, 2 = lebih cepat
SKALA = 0          # ukuran piksel di layar; 0 = otomatis
```

| File | Yang bisa diubah |
|---|---|
| `flowers.py` | `NAMA` (muncul *"FOR NAMA"* di akhir), `JUMLAH_KELOPAK`, `TEKS_YA`, `TEKS_TIDAK`, `TEKS_AKHIR` |
| `empty_pg.py` | `NARASI` |
| `rain_halte.py` | `NARASI`, `PESAN` (isi gelembung chat), `TEKS_DIBACA` |
| `road.py` | `NARASI`, `PAPAN` (tulisan di papan karton), `TEKS_HARI` |
| Semua | `KECEPATAN`, `SKALA`, `JUDUL_JENDELA` |

> [!IMPORTANT]
> Font pixel hanya mengenal **huruf kapital A–Z**, angka, dan tanda `. , ' ? ! : ♥`. Huruf kecil dan karakter lain akan tampil kosong.

> [!TIP]
> Di `flowers.py`, `JUMLAH_KELOPAK` yang **ganjil** membuat hitungan berakhir di *"LOVES ME"*.

---

## 📱 Tips merekam untuk TikTok

1. Jalankan adegannya, lalu rekam jendelanya dengan **Xbox Game Bar** (<kbd>Win</kbd> + <kbd>Alt</kbd> + <kbd>R</kbd>) atau **OBS**.
2. `flowers.py` sudah berformat **potret**, jadi pas untuk layar 9:16. Tiga adegan lainnya **lanskap**, jadi letakkan di tengah video vertikal atau *zoom/crop* saat mengedit.
3. Untuk musik, pakai musik bawaan (<kbd>M</kbd>) atau tambahkan lagu dari **library suara TikTok** saat mengedit supaya aman dari masalah hak cipta.
4. Tekan <kbd>R</kbd> sebelum mulai merekam supaya adegan dimulai dari awal.

---

## ⚙️ Cara kerjanya

- **Rendering:** setiap frame digambar piksel demi piksel ke *buffer* RGB berukuran kecil (224×160, atau 180×260 untuk bunga), lalu diperbesar dengan *nearest-neighbor* supaya tetap tajam. Gradasi langit dan cahaya memakai **Bayer dithering** untuk kesan retro.
- **Teks:** memakai font bitmap buatan sendiri yang tertanam di kode.
- **Musik:** dibuat secara prosedural (sintesis gelombang) menjadi file `.wav` di folder *temp*, lalu diputar dengan `winsound`. Karena itu musik hanya tersedia di Windows.
- **Animasi:** jadwal adegan diatur dengan konstanta waktu (`NARASI_T`, `T_…`) dan berjalan di ~30 fps.

## 📂 Struktur

```
.
├── flowers.py        # Loves me, loves me not
├── empty_pg.py       # The empty swing
├── rain_halte.py     # The last bus
├── road.py           # The corner
└── assets/           # GIF pratinjau untuk README
```

---

## ⚠️ Masalah yang diketahui

Menekan <kbd>M</kbd> saat ini memunculkan `AttributeError: 'App' object has no attribute 'hint'` dan **animasinya berhenti**. Label petunjuk di bawah jendela sudah dinonaktifkan, tapi kode musik masih mencoba memperbaruinya. Untuk sementara, rekam tanpa musik bawaan dan tambahkan musik saat mengedit.

<div align="center">

---

Dibuat dengan 💜 dan banyak piksel.

</div>
