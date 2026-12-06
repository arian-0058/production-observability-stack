# 📊 Production Observability Stack

پیاده‌سازی کامل یک پشته مانیتورینگ، لاگینگ متمرکز و هشداردهی در سطح پروداکشن (**Prometheus + Grafana + Loki + Promtail + Alertmanager**) بر روی یک وب‌استک ۳ لایه‌ای کانتینری (**Nginx + Flask + Redis**) با قابلیت استقرار یک‌دستوری (**One-Command Deployment**) و پیکربندی خودکار (**Provisioning as Code**).

---

## 🏗️ معماری سیستم و جریان داده‌ها (Architecture)

تمامی سرویس‌ها درون یک شبکه ایزوله داکر (`observability-net`) اجرا می‌شوند. متریک‌ها توسط اکسپورترها جمع‌آوری و توسط Prometheus اسکریپ می‌شوند، لاگ‌های کانتینرها از طریق سوکت داکر توسط Promtail به Loki ارسال می‌گردند و در نهایت تمامی داده‌ها در داشبوردهای از پیش کانفیگ‌شده Grafana بصری‌سازی می‌شوند:

```mermaid
graph LR
    subgraph "Target 3-Tier Web Stack"
        U[Client / ab Load Test] -->|:80| N[Nginx Reverse Proxy]
        N -->|:5000| F[Flask Backend]
        F -->|:6379| R[(Redis DB)]
    end

    subgraph "Metrics Collection"
        N -.->|/stub_status :8080| NE[Nginx Exporter]
        H[Host OS] -.->|/proc & /sys| NODE[Node Exporter]
        D[Docker Engine] -.->|docker.sock| CAD[cAdvisor]
        NE --> P[Prometheus :9090]
        NODE --> P
        CAD --> P
    end

    subgraph "Centralized Logging"
        D -.->|Container Logs| PT[Promtail]
        PT --> L[Loki :3100]
    end

    subgraph "Visualization & Alerting"
        P --> G[Grafana :3000]
        L --> G
        P -->|Alert Rules| AM[Alertmanager :9093]
        AM -->|Webhook / Bot API| TG[Telegram Notifications]
    end
```

---

## 📁 ساختار مخزن (Repository Structure)

```text
production-observability-stack/
├── docker-compose.yml                  # ارکستراسیون وب‌استک هدف + کل استک مانیتورینگ و لاگینگ
├── .env.example                        # الگوی متغیرهای محیطی (بدون توکن واقعی)
├── .gitignore                          # حذف فایل .env و داده‌های موقت از تاریخچه گیت
├── app/
│   ├── nginx/
│   │   └── nginx.conf                  # پروکسی معکوس + فعال‌سازی stub_status داخلی
│   └── flask/
│       ├── app.py                      # سرویس بک‌اند با اندپوینت‌های / و /health و /stress
│       ├── requirements.txt            # وابستگی‌های پایتون (Flask, Redis, Gunicorn)
│       └── Dockerfile                  # ایمیج سبک با کاربر غیر root
├── monitoring/
│   ├── prometheus/
│   │   ├── prometheus.yml              # تنظیمات Scrape Jobها و اتصال به Alertmanager
│   │   └── alert_rules.yml             # ۵ قانون هشداردهی (قطعی سرویس/DB، CPU و RAM بالا)
│   ├── alertmanager/
│   │   └── alertmanager.yml            # مسیریابی هشدارها به تلگرام (Firing & Resolved)
│   ├── loki/
│   │   └── loki-config.yml             # تنظیمات ذخیره‌سازی TSDB (Schema v13)
│   ├── promtail/
│   │   └── promtail-config.yml         # جمع‌آوری خودکار لاگ کانتینرها با docker_sd_configs
│   └── grafana/
│       └── provisioning/
│           ├── datasources/
│           │   └── datasources.yml     # اتصال خودکار Prometheus و Loki به Grafana
│           └── dashboards/
│               ├── dashboards.yml      # لود خودکار فایل‌های JSON داشبوردها
│               ├── server-overview.json
│               └── containers-and-traffic.json
├── docs/
│   └── screenshots/                    # تصاویر داشبوردها، تست بار و هشدارهای فعال
└── README.md
```

---

## 🧩 جدول سرویس‌ها و پورت‌ها (Services & Ports)

| سرویس | ایمیج (Pinned Version) | پورت محلی | وظیفه |
| :--- | :--- | :---: | :--- |
| **Target Nginx** | `nginx:1.27-alpine` | `80` | پروکسی معکوس اپلیکیشن و ارائه `/stub_status` روی شبکه داخلی |
| **Target Flask** | Custom (`python:3.12-slim`) | `5000` (داخلی) | اپلیکیشن وب با شمارنده Redis و اندپوینت‌های `/health` و `/stress` |
| **Target Redis** | `redis:7.4-alpine` | `6379` (داخلی) | پایگاه‌داده In-Memory برای ذخیره شمارنده بازدیدها |
| **Prometheus** | `prom/prometheus:v2.55.1` | `9090` | موتور جمع‌آوری متریک‌ها (TSDB) و ارزیابی قوانین هشدار |
| **Grafana** | `grafana/grafana:11.2.2` | `3000` | بصری‌سازی متریک‌ها و لاگ‌ها با Provisioning خودکار |
| **Alertmanager** | `prom/alertmanager:v0.27.0` | `9093` | مدیریت، گروه‌بندی و ارسال نوتیفیکیشن هشدارها به تلگرام |
| **Loki** | `grafana/loki:3.1.1` | `3100` | موتور ذخیره‌سازی و ایندکس متمرکز لاگ‌ها |
| **Promtail** | `grafana/promtail:3.1.1` | `9080` (داخلی) | ایجنت جمع‌آوری لاگ کانتینرها از سوکت داکر |
| **Node Exporter** | `prom/node-exporter:v1.8.2` | `9100` | استخراج متریک‌های سطح سیستم‌عامل (CPU, RAM, Disk, Network) |
| **cAdvisor** | `gcr.io/cadvisor/cadvisor:v0.49.1` | `8081` | استخراج مصرف منابع به تفکیک هر کانتینر داکر |
| **Nginx Exporter** | `nginx/nginx-prometheus-exporter:1.3.0` | `9113` (داخلی) | تبدیل متریک‌های `stub_status` به فرمت استاندارد Prometheus |

---

## 💻 راهنمای راه‌اندازی سریع (Quick Start)

### ۱. کلون مخزن و ساخت فایل متغیرهای محیطی

```bash
git clone [https://github.com/arian-0058/production-observability-stack.git](https://github.com/arian-0058/production-observability-stack.git)
cd production-observability-stack

# کپی الگوی متغیرهای محیطی (در صورت نیاز توکن تلگرام را در .env وارد کنید)
cp .env.example .env
```

### ۲. اجرای کل استک با یک دستور

```bash
docker compose up -d --build
docker compose ps
```

### ۳. دسترسی به پنل‌ها

* **اپلیکیشن هدف:** `http://localhost/` و `http://localhost/health`
* **Grafana (داشبوردها و لاگ‌ها):** `http://localhost:3000` (نام کاربری و رمز پیش‌فرض: `admin` / `admin`)
* **Prometheus (تارگت‌ها و قوانین):** `http://localhost:9090/targets` و `http://localhost:9090/alerts`
* **Alertmanager:** `http://localhost:9093`

> **نکته:** به دلیل استفاده از **Grafana Provisioning as Code**، تمامی منابع داده (Prometheus و Loki) و هر دو داشبورد (`Server Overview` و `Containers, Nginx Traffic & Live Logs`) بدون نیاز به هیچ تنظیم دستی بلافاصله پس از اجرا لود می‌شوند.

---

## 🧪 تست‌های بحران و بار سنگین (Chaos & Load Testing)

### سناریوی ۱: شبیه‌سازی قطعی دیتابیس (Redis Outage)

با متوقف کردن عمدی کانتینر دیتابیس (`docker stop target-redis`) و ارسال درخواست به اپلیکیشن:
1. اپلیکیشن کد خطای `503 Service Unavailable` برگردانده و خطای اتصال در لاگ‌های Loki ثبت شد.
2. پس از ۳۰ ثانیه، قانون `DatabaseContainerDown` در Prometheus از حالت `Normal` به **`Firing`** تغییر وضعیت داد.
3. هشدار با برچسب `severity="critical"` به Alertmanager ارسال و برای رسیور `telegram-notifications` مسیریابی شد.
4. پس از اجرای `docker start target-redis`، سرویس به وضعیت `healthy` بازگشت و وضعیت هشدار **Resolved** شد.

![Prometheus Alert Rules Firing](docs/screenshots/prometheus-rules-firing.png)
![Alertmanager Redis Down](docs/screenshots/alertmanager-redis-down.png)

---

### سناریوی ۲: تست بار سنگین با Apache Bench (`ab`)

ترافیک همزمان سنگین از درون شبکه داکر روی Nginx شبیه‌سازی شد:

```bash
# تست ترافیک بالا (۱۰ هزار درخواست با همزمانی ۱۰۰)
docker run --rm --network production-observability-stack_observability-net \
  httpd:2.4-alpine ab -n 10000 -c 100 http://nginx/

# تست فشار CPU (۲ هزار درخواست روی روت /stress با همزمانی ۴۰)
docker run --rm --network production-observability-stack_observability-net \
  httpd:2.4-alpine ab -n 2000 -c 40 http://nginx/stress
```

#### خلاصه نتایج بنچمارک

| اندپوینت | تعداد کل درخواست | همزمانی (Concurrency) | نرخ پاسخ (RPS) | میانگین زمان پاسخ | زمان کل تست |
| :--- | :---: | :---: | :---: | :---: | :---: |
| `/` (Nginx + Flask + Redis) | `10,000` | `100` | **327.68 req/s** | `305.18 ms` | `30.52 s` |
| `/stress` (CPU Intensive) | `2,000` | `40` | **36.46 req/s** | `1097.01 ms` | `54.85 s` |

در حین اجرای تست، جهش آنی (Spike) در نرخ درخواست‌های Nginx (بیش از `200 req/s` در پنجره ۱ دقیقه‌ای)، تعداد کانکشن‌های فعال (`100`) و افزایش `System Load Average` سرور (از `~0.8` به `~3.6`) به صورت زنده در داشبوردهای Grafana ثبت شد:

![Grafana Nginx Traffic Spike](docs/screenshots/grafana-nginx-traffic-spike.png)
![Grafana Server Overview](docs/screenshots/grafana-server-overview.png)

---

## 🛠️ گزارش چالش‌ها و عیب‌یابی (Troubleshooting & Case Studies)

### ۱. خطای `TLS handshake timeout` هنگام دانلود همزمان ایمیج‌ها با Docker Compose
* **مشکل (Problem):** شکست مرحله اول `docker compose up -d` حین دریافت همزمان ۶ ایمیج مانیتورینگ و سرویس هدف.
* **علائم (Symptoms):** خطای `failed to copy: httpReadSeeker ... net/http: TLS handshake timeout` روی دامنه `production.cloudfront.docker.com`.
* **علت ریشه‌ای (Root Cause):** دانلود موازی لایه‌های متعدد توسط موتور داکر روی شبکه دارای اختلال/پروکسی باعث اشباع و قطع شدن Handshakeهای TLS می‌شود.
* **راه‌حل (Fix):** دریافت تکی ایمیج‌ها با `docker pull` و محدود کردن `max-concurrent-downloads` در تنظیمات موتور Docker Desktop.
* **درس آموخته‌شده (Lesson Learned):** در محیط‌های با پهنای باند ناپایدار یا پشت پروکسی، تفکیک مرحله Pull از Build/Up و محدودسازی دانلود موازی پایداری استقرار را تضمین می‌کند.

### ۲. خطای `unable to prepare context` به دلیل ناهماهنگی مسیر `docker-compose.yml`
* **مشکل (Problem):** شکست بیلد سرویس `flask` هنگام اجرای `docker compose up -d --build`.
* **علائم (Symptoms):** پیام `unable to prepare context: path "...\app\flask" not found` با اشاره به پوشه والد پروژه.
* **علت ریشه‌ای (Root Cause):** قرار گرفتن فایل `docker-compose.yml` یک سطح بالاتر از دایرکتوری ریشه مخزن، باعث می‌شد Docker Compose مسیر نسبی `./app/flask` را نسبت به پوشه والد جستجو کند.
* **راه‌حل (Fix):** انتقال `docker-compose.yml` به ریشه اصلی مخزن (`production-observability-stack/`) و اجرای مجدد بیلد.
* **درس آموخته‌شده (Lesson Learned):** ابزار Docker Compose در صورت نبود فایل در دایرکتوری جاری، به‌صورت خودکار به پوشه‌های والد رجوع می‌کند؛ بنابراین کنترل محل قرارگیری فایل و ساختار درختی پیش از بیلد ضروری است.

### ۳. گزارش کاذب `Failed requests (Length)` در ابزار Apache Bench روی پاسخ‌های JSON پویا
* **مشکل (Problem):** در تست `ab -n 10000 -c 100 http://nginx/`، با وجود پاسخگویی سالم سرویس (`Connect: 0, Receive: 0, Exceptions: 0`)، عدد `Failed requests: 9991 (Length: 9991)` نمایش داده شد.
* **علائم (Symptoms):** تمام درخواست‌ها کد `200 OK` دریافت کردند اما `ab` آن‌ها را تحت عنوان خطای `Length` شمارش کرد؛ در حالی که روی روت `/stress` تعداد خطا `0` بود.
* **علت ریشه‌ای (Root Cause):** ابزار `ab` طول بایت اولین پاسخ را به عنوان مبنا (`Document Length: 53 bytes`) ذخیره می‌کند. از آنجا که اندپوینت `/` شمارنده `visits` را در Redis افزایش می‌دهد، با عبور عدد از یک‌رقمی به دو، سه، چهار و پنج‌رقمی، طول JSON تغییر کرده و `ab` آن را اختلاف طول (Length mismatch) تلقی می‌کند.
* **راه‌حل (Fix):** تفکیک دقیق خطاهای شبکه/HTTP از خطای Length در گزارش بنچمارک و اجرای تست موازی روی اندپوینت `/stress` با طول پاسخ ثابت (`22 bytes`) برای تایید صفر بودن خطاهای واقعی (`Failed requests: 0`).
* **درس آموخته‌شده (Lesson Learned):** هنگام Load Testing اندپوینت‌های داینامیک با `ab`، بررسی جزئیات `(Connect, Receive, Length, Exceptions)` یا استفاده از فلگ `-l` (پذیرش طول متغیر) برای جلوگیری از تحلیل اشتباه ضروری است.