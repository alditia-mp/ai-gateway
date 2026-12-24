# AI Gateway

Satu pintu untuk semua aplikasi yang mau bertanya ke AI. Gateway ini mengatur jatah tiap tim, menyimpan jawaban yang sudah pernah ditanyakan, dan pindah ke AI cadangan kalau AI utama mati.

Dibuat dengan Python (FastAPI), DynamoDB, Kubernetes (k3s), Terraform, dan AWS.

> Ini project simulasi. AI-nya tiruan (hanya mengulang pertanyaan), dan tim serta datanya juga.

## Kenapa dibuat

Bayangkan perusahaan yang punya banyak aplikasi berbasis AI.

| Masalah | Yang dikerjakan gateway |
|---|---|
| AI utama mati, semua aplikasi ikut error | Pindah ke AI cadangan |
| Satu tim memakai terlalu banyak | Kuota per API key |
| Pertanyaan sama dibayar berulang | Jawaban disimpan di cache |
| Tidak tahu siapa memakai apa | Tiap pemakaian dicatat |
| Satu gateway mati | Ada 2 pod, yang hilang diganti Kubernetes |

## Arsitektur

![Arsitektur di AWS](docs/images/architecture.png)

Semua resource AWS dibuat dengan Terraform di folder `infra/`, region Sydney:

- Satu server EC2 di VPC sendiri, tanpa port masuk. Akses lewat Session Manager
- IAM role yang hanya boleh mengakses satu tabel DynamoDB, jadi tidak ada access key di server
- Disk terenkripsi
- Server terhapus sendiri setelah 3 jam, supaya tidak lupa dimatikan

## Hasil tes di AWS (24 Desember 2026)

| Tes | Hasil |
|---|---|
| Pertanyaan yang sama dikirim dua kali | Kedua dijawab dari cache |
| AI utama dimatikan | Dijawab AI cadangan |
| Satu pod gateway dihapus | 3 pertanyaan sesudahnya terjawab, pod baru muncul |
| Kuota 3, dikirim 4 pertanyaan | Yang ke-4 ditolak (429) |

Semua pod berjalan:

![Pod di server](docs/images/pods.png)

Cache:

![Cache](docs/images/cache.png)

AI cadangan:

![AI cadangan](docs/images/cadangan.png)

Hapus pod:

![Hapus pod](docs/images/hapus-pod.png)

Kuota:

![Kuota](docs/images/kuota.png)

## Biaya

Server hanya dinyalakan untuk tes lalu dihapus dengan `terraform destroy`. Perkiraan biaya demo di bawah USD 0,2 (dihitung dari lama menyala, bukan dari tagihan).

## Batasan

- Hanya satu server. Kalau server mati, semuanya berhenti
- AI masih tiruan
- API key dan kuota masih ditulis di kode, dan kuota belum direset berkala
- `/v1/usage` belum dilindungi API key
- Semua pod di server memakai IAM role yang sama
- Belum ada uji beban, dashboard, dan alert

## Menjalankan di laptop

Butuh Docker.

```bash
docker compose up --build
```

Buka `http://127.0.0.1:8000/docs`, isi `x-api-key` dengan `key-cs` atau `key-hr`.

## Menjalankan di AWS

```bash
cd infra
terraform init
terraform apply
# setelah selesai
terraform destroy
```
