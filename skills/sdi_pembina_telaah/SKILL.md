---
name: sdi_pembina_telaah
description: Pembina Data (admin ber-tagging OPD bps/bappeda) menelaah metadata daftar data di menu Pemeriksaan > Metadata — memberi saran/advice lalu approve/reject dengan catatan.
---
# sdi_pembina_telaah

Prasyarat: `sdi_whoami` → role `admin` dan `konteks.tagging_opd.portal` ∈ {bps, bappeda}; selain itu portal menolak (AccessDenied).

1. Daftar: `sdi_pembinadata cmd=table scroll=1 id=0` → tampilkan id, nama, OPD, jenis, satuan, status.
2. Untuk satu daftar data: `sdi_pembinadata cmd=detail id=…` (kode indikator, definisi, formula, referensi, urusan, kontak, lisensi) dan
   `cmd=history id=…` (telaah sebelumnya). Bandingkan dengan standar: `sdi_standardata cmd=detail id=…`.
3. Susun saran (advice) yang konkret: kelengkapan metadata (definisi, satuan, cara hitung, kode indikator, referensi/urusan, lisensi/kontak), konsistensi
   nama & type (angka/formula/pertumbuhan). Tawarkan lewat dialog `question` (pola di `sdi_mulai`) dalam satu panggilan:
   `header="Catatan telaah"` opsi `Pakai saran ini` (description = ringkasan saran) atau jawaban bebas pengguna; dan `header="Keputusan"` (Pola D) opsi `Setujui` / `Tolak` bila `tipe` belum disebut.
4. `sdi_pembina_telaah daftar_data_id=… tipe=approved|rejected catatan="<saran>" cek_saja=true` → dialog konfirmasi (Pola A) `header="Konfirmasi telaah"`:
   opsi `Ya, setujui` / `Ya, tolak` (sesuai `tipe`; description = cmd + catatan) dan `Batal`; lanjut hanya bila jawaban **persis** label Ya (jawaban bebas → tanya ulang; ditutup → batal),
   lalu eksekusi tanpa `cek_saja`. Tanpa tool `question` → opsi bernomor lewat teks.
   Portal menolak catatan kosong. Balasan `notification` "… berhasil di approved/rejected".
5. Spasial: gunakan `sdi_pembinaspasial` (`cmd=table scroll=1 id=<wilayah_id>`, lalu `approvalKabupaten|Kecamatan|Kelurahan data={item, review, notes}` — item = baris tabel).
