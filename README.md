# Serverless Image Processing Pipeline (Görsel işleme hattı)

Bulut Bilişim dersi, Proje 12 | Cloud Computing course, Project 12

**Dil / Language:** [Türkçe](#türkçe) | [English](#english)

## Demo videosu / Demo video

[YouTube Demo Video](https://youtu.be/1QgbAQas5Tk)

---

# Türkçe

## 1. Amaç

Bu proje, AWS üzerinde tamamen sunucusuz (serverless) bir görsel işleme hattı kurar. Bir depolama alanına (bucket) fotoğraf yüklendiğinde bir fonksiyon otomatik çalışır. Fonksiyon fotoğrafı küçültür ve üzerine filigran ekler. İşlenmiş fotoğraf ikinci bir bucket'a kaydedilir.

Ders belgesindeki görev: *"Depoya yüklenen fotoğrafları otomatik küçülten ve filigran ekleyen fonksiyonlar."* Beklenen çıktı: yüklemeden işlenmiş görsele kadar uçtan uca çalışan hat.

## 2. Mimari

![Mimari diyagram](architecture.png)

**Akış:**

1. Kullanıcı bir `.jpg` veya `.png` fotoğrafı giriş bucket'ına (`img-pipeline-in-1`) yükler.
2. S3, `ObjectCreated` olayı gönderir ve bu olay `img-processor-3` Lambda fonksiyonunu tetikler.
3. Fonksiyon fotoğrafı indirir, Pillow ile en uzun kenarı en fazla 800 piksel olacak şekilde küçültür ve filigran ekler.
4. Fonksiyon sonucu çıkış bucket'ına (`img-pipeline-in-2`) kaydeder.
5. Her çalışmanın logları CloudWatch Logs'a gider.

## 3. Kullanılan AWS servisleri

| Servis | Projedeki görevi |
|---|---|
| Amazon S3 (giriş bucket'ı) | Orijinal fotoğrafları alır ve olayı başlatır |
| Amazon S3 (çıkış bucket'ı) | İşlenmiş fotoğrafları saklar |
| AWS Lambda (Python 3.12, x86_64) | Küçültme ve filigran kodunu çalıştırır |
| Lambda Layer | Fonksiyona Pillow kütüphanesini sağlar |
| AWS IAM | Fonksiyona yalnızca gereken izinleri verir |
| Amazon CloudWatch Logs | Her çalışmanın loglarını saklar |
| AWS Budgets | Herhangi bir maliyet oluşursa e-posta gönderir |

**Bölge:** `eu-north-1` (Stockholm)

## 4. Kurulum

### 4.1 Maliyet koruması

Herhangi bir maliyet oluşursa e-posta gelmesi için sıfır harcama bütçesi (`My Zero-Spend Budget`) oluşturuldu. Hesap AWS Free plan üzerindedir.

![Bütçe](screenshots/02-budget.png)

### 4.2 S3 bucket'ları

`eu-north-1` bölgesinde, tüm herkese açık erişim engellenmiş iki genel amaçlı bucket oluşturuldu:

- `img-pipeline-in-1`: giriş (orijinaller)
- `img-pipeline-in-2`: çıkış (işlenmişler)

İki ayrı bucket kullanılmasının nedeni: fonksiyon sonucu kendini tetikleyen aynı bucket'a yazsaydı, kendi kendini sonsuz döngüde tetikler ve maliyet oluşturabilirdi.

![Bucket'lar](screenshots/04-buckets.png)

### 4.3 IAM izinleri

Fonksiyonun çalışma rolünde `S3ImagePipelineAccess` adlı satır içi (inline) bir politika vardır. Yalnızca `img-pipeline-in-1` üzerinde `s3:GetObject` ve `img-pipeline-in-2` üzerinde `s3:PutObject` izni verir. Bkz. `iam-policy.json`.

![IAM politikası S3ImagePipelineAccess](screenshots/11-iam-s3-policy.png)
![Kaynak tabanlı politika](screenshots/10-iam-resource-policy.png)

### 4.4 Pillow layer

Lambda'nın Python ortamında Pillow bulunmaz. Kütüphane AWS CloudShell'de Python 3.12 ve x86_64 için derlendi ve `pillow-py312` adıyla Lambda layer olarak yayınlandı. Komutlar için bkz. `build_layer.sh`.

### 4.5 Lambda fonksiyonu ve tetikleyici

- Fonksiyon adı: `img-processor-3` (kod: `lambda_function.py`)
- Çalışma ortamı: Python 3.12, mimari x86_64
- Layer: `pillow-py312` (sürüm 1)
- Bellek: 512 MB, zaman aşımı: 30 saniye
- Tetikleyici: `img-pipeline-in-1` üzerindeki S3 `ObjectCreated` olayları

![Lambda genel görünüm](screenshots/08-lambda-overview.png)
![Fonksiyon yapılandırması](screenshots/09-config.png)
![Kod](screenshots/12-code.png)

## 5. Sonuçlar

### 5.1 Test

`img-pipeline-in-1` bucket'ına fotoğraf yüklendi. Birkaç saniye içinde küçültülmüş ve filigran eklenmiş hali `img-pipeline-in-2` bucket'ında göründü.

![Giriş bucket'ındaki orijinal](screenshots/05-img-pipeline-in-1.png)
![Çıkış bucket'ındaki işlenmiş görsel](screenshots/06-img-pipeline-in-2.png)
![Öncesi ve sonrası](screenshots/15-before-after.png)

`.txt` gibi desteklenmeyen bir dosya yüklendiğinde fonksiyon onu atlar ve çıkış bucket'ına kopyalamaz.

### 5.2 CloudWatch logları ve metrikleri

![Çağrılar](screenshots/12-cw-invocations.png)
![Metrikler](screenshots/13-cw-metrics-row.png)
![Çalışma ayrıntıları](screenshots/14-cw-report-detail.png)

## 6. Maliyet

Kullanılan tüm servisler bu iş yükü için AWS ücretsiz kullanım sınırları içindedir (Lambda yalnızca fotoğraf yüklendiğinde çalışır; yalnızca birkaç küçük test fotoğrafı saklandı). Proje boyunca sıfır harcama bütçe uyarısı açıktı.

**Toplam maliyet:** 0,00 $

![Fatura özeti](screenshots/03-bill-zero.png)

## 7. Yapay zekâ kullanım beyanı

Bu projede iki yapay zekâ aracı kullanıldı:

- **Gemini ve Claude:** AWS servislerinin (S3 bucket'ları gibi) nasıl kullanılacağı konusunda yardım.
- **Claude:** kod üretimi (Lambda fonksiyonu, Pillow layer komutları, IAM politikası) ve dokümantasyon (README, mimari diyagram).

Tüm adımları kendi AWS hesabımda kendim çalıştırdım ve test ettim.

---

# English

## 1. Purpose

This project builds a fully serverless image processing pipeline on AWS. When a photo is uploaded to a storage bucket, a function runs automatically. It shrinks the photo and adds a watermark. The processed photo is saved in a second bucket.

The task from the course: *"Depoya yüklenen fotoğrafları otomatik küçülten ve filigran ekleyen fonksiyonlar."* Expected output: a working pipeline from upload to processed image.

## 2. Architecture

![Architecture diagram](architecture.png)

**Flow:**

1. A user uploads a `.jpg` or `.png` photo to the input bucket `img-pipeline-in-1`.
2. S3 sends an `ObjectCreated` event that triggers the Lambda function `img-processor-3`.
3. The function downloads the photo, resizes it with Pillow so the longest side is at most 800 px, and adds a watermark.
4. The function saves the result to the output bucket `img-pipeline-in-2`.
5. Logs of every run go to CloudWatch Logs.

## 3. AWS services used

| Service | Role in the project |
|---|---|
| Amazon S3 (input bucket) | Receives original photos and fires the event |
| Amazon S3 (output bucket) | Stores processed photos |
| AWS Lambda (Python 3.12, x86_64) | Runs the resize and watermark code |
| Lambda Layer | Provides the Pillow library to the function |
| AWS IAM | Gives the function only the permissions it needs |
| Amazon CloudWatch Logs | Stores the logs of each run |
| AWS Budgets | Sends an email if any cost appears |

**Region:** `eu-north-1` (Stockholm)

## 4. Setup

### 4.1 Cost protection

Created a zero-spend budget (`My Zero-Spend Budget`) so an email is sent if any cost appears. The account uses the AWS Free plan.

![Budget](screenshots/02-budget.png)

### 4.2 S3 buckets

Two general-purpose buckets were created in `eu-north-1`, with all public access blocked:

- `img-pipeline-in-1`: input (originals)
- `img-pipeline-in-2`: output (processed)

Two separate buckets are used because, if the function wrote its result into the bucket that triggers it, it would trigger itself in an endless loop and could create costs.

![Buckets](screenshots/04-buckets.png)

### 4.3 IAM permissions

The function's execution role has an inline policy, `S3ImagePipelineAccess`. It only allows `s3:GetObject` on `img-pipeline-in-1` and `s3:PutObject` on `img-pipeline-in-2`. See `iam-policy.json`.

![IAM policy S3ImagePipelineAccess](screenshots/11-iam-s3-policy.png)
![Resource-based policy](screenshots/10-iam-resource-policy.png)

### 4.4 Pillow layer

Lambda's Python runtime does not include Pillow. The library was built in AWS CloudShell for Python 3.12 and x86_64, then published as a Lambda layer named `pillow-py312`. For the commands, see `build_layer.sh`.

### 4.5 Lambda function and trigger

- Function name: `img-processor-3` (code: `lambda_function.py`)
- Runtime: Python 3.12, architecture x86_64
- Layer: `pillow-py312` (version 1)
- Memory: 512 MB, timeout: 30 seconds
- Trigger: S3 `ObjectCreated` events on `img-pipeline-in-1`

![Lambda overview](screenshots/08-lambda-overview.png)
![Function configuration](screenshots/09-config.png)
![Code](screenshots/12-code.png)

## 5. Results

### 5.1 Test

A photo was uploaded to `img-pipeline-in-1`. Within a few seconds, the resized and watermarked version appeared in `img-pipeline-in-2`.

![Original in input bucket](screenshots/05-img-pipeline-in-1.png)
![Processed in output bucket](screenshots/06-img-pipeline-in-2.png)
![Before and after](screenshots/15-before-after.png)

When an unsupported file such as a `.txt` is uploaded, the function skips it and does not copy it to the output bucket.

### 5.2 CloudWatch logs and metrics

![Invocations](screenshots/12-cw-invocations.png)
![Metrics](screenshots/13-cw-metrics-row.png)
![Run details](screenshots/14-cw-report-detail.png)

## 6. Cost

All services used are inside the AWS free allowances for this workload (Lambda runs only when a photo is uploaded; only a few small test photos were stored). A zero-spend budget alert was active during the whole project.

**Total cost:** $0.00

![Billing summary](screenshots/03-bill-zero.png)

## 7. AI usage declaration

Two AI tools were used in this project:

- **Gemini and Claude:** help with how to use AWS services (such as S3 buckets).
- **Claude:** code generation (Lambda function, Pillow layer commands, IAM policy) and documentation (README, architecture diagram).

I ran and tested all the steps myself in my own AWS account.
