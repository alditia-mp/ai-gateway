# AI Gateway

Satu pintu untuk semua aplikasi yang mau bertanya ke AI. Gateway ini mengatur jatah tiap tim, menyimpan jawaban yang sudah pernah ditanyakan, pindah ke AI cadangan kalau AI utama mati, dan mengirim email kalau itu terjadi.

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
| Permintaan tiba-tiba ramai | Pod bertambah otomatis, dari 2 sampai 5 |
| AI utama mati tanpa ada yang tahu | Alarm CloudWatch mengirim email |

## Arsitektur

![Arsitektur di AWS](docs/images/architecture.png)

Resource AWS untuk aplikasi dibuat dengan Terraform di folder `infra/`, region Sydney (budget alert dibuat manual di Console):

- Satu server EC2 di VPC sendiri, tanpa port masuk. Akses lewat Session Manager
- API key disimpan di SSM Parameter Store (SecureString), tidak ditulis di kode
- Server memakai IAM role, jadi tidak ada access key di server
- Alarm CloudWatch dan SNS untuk email kalau AI utama gagal
- Disk terenkripsi
- Server terhapus sendiri setelah 3 jam, supaya tidak lupa dimatikan

## Uji beban (25 Desember 2026)

20 pengirim bersamaan selama 3 menit, tiap pertanyaan berbeda supaya tidak dijawab cache.

| Hasil | Angka |
|---|---|
| Total permintaan | 9.686 |
| Rata-rata per detik | 53,8 |
| Berhasil (200) | 9.686 (100%) |
| Pod gateway | naik dari 2 ke 5 |

![Hasil uji beban](docs/images/uji-beban.png)

CPU mencapai 250% dari target 60%, lalu Kubernetes menambah pod:

![Pod bertambah](docs/images/skala.png)

Angka ini dengan AI tiruan, dan pengirim beban berjalan di server yang sama, jadi bukan gambaran kapasitas produksi.

## Alert email (25 Desember 2026)

AI utama dimatikan, lalu satu pertanyaan dikirim. Email alarm masuk:

![Email alarm](docs/images/alert.png)

## Tes dasar di AWS (24 Desember 2026)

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
- Kuota belum direset berkala
- Policy Session Manager bawaan AWS masih mengizinkan server membaca parameter lain
- `/v1/usage` belum dilindungi API key
- Semua pod di server memakai IAM role yang sama
- Belum ada dashboard dan tes otomatis
- Alert baru untuk kegagalan AI

## Menjalankan di laptop

Butuh Docker. Buat file `.env` berisi API key:

```
API_KEYS='{"kunci-contoh": {"name": "Tim CS", "limit": 3}}'
```

```bash
docker compose up --build
```

Buka `http://127.0.0.1:8000/docs`, isi `x-api-key` dengan key yang ada di `.env`.

## Menjalankan di AWS

Buat `infra/terraform.tfvars` (tidak ikut ke GitHub):

```hcl
api_keys    = "{\"kunci-contoh\": {\"name\": \"Tim CS\", \"limit\": 3}}"
alert_email = "email@contoh.com"
```

Setelah `apply`, klik **Confirm subscription** di email dari AWS.

```bash
cd infra
terraform init
terraform apply
# setelah selesai
terraform destroy
```
