# হিসাব খাতা — Django + SQLite + DRF API

একই REST API — **Django HTML**, **React**, **Flutter** সব প্ল্যাটফর্মে ব্যবহার করুন।

**Single-tenant mode:** SQLite ডাটাবেস, subdomain/schema লাগে না — cPanel shared hosting-এ আপলোড করা সহজ।

## Architecture

```
┌─────────────┐  ┌─────────────┐  ┌─────────────┐
│ Django HTML │  │   React     │  │   Flutter   │
│  (web app)  │  │   (SPA)     │  │   (mobile)  │
└──────┬──────┘  └──────┬──────┘  └──────┬──────┘
       │                │                │
       └────────────────┼────────────────┘
                        ▼
              ┌──────────────────┐
              │  /api/v1/  (DRF) │
              │  JWT + Session   │
              └────────┬─────────┘
                       ▼
              ┌──────────────────┐
              │ SQLite (এক DB)   │
              │ shop FK দিয়ে     │
              │ ডেটা আলাদা       │
              └──────────────────┘
```

- **`web/`** — HTML TemplateView
- **`api/`** — Serializer + ViewSet
- **`tenants.Shop`** — দোকান (একটি DB-তে shop FK)

## দ্রুত শুরু (Local)

```bash
cd hisabkhata
python -m venv ../.venv
source ../.venv/bin/activate
pip install -r requirements.txt

python manage.py migrate
python manage.py setup_shop
python manage.py runserver
```

- **HTML UI**: http://127.0.0.1:8000/
- **API**: http://127.0.0.1:8000/api/v1/
- **লগইন**: `admin` / `admin123`

## cPanel আপলোড

1. `hisabkhata/` ফোল্ডার zip করে cPanel File Manager-এ আপলোড করুন
2. **Setup Python App** → Python 3.10+ সিলেক্ট করুন
3. Application root: `hisabkhata`
4. Application startup file: `passenger_wsgi.py`
5. Terminal থেকে:

```bash
source /home/USER/virtualenv/hisabkhata/3.11/bin/activate
cd ~/hisabkhata
pip install -r requirements.txt
export DJANGO_SECRET_KEY='your-long-random-key'
export DJANGO_DEBUG=False
export DJANGO_ALLOWED_HOSTS=yourdomain.com,www.yourdomain.com
python manage.py migrate
python manage.py setup_shop
python manage.py collectstatic --noinput
```

6. `media/` ও `db.sqlite3` ফোল্ডার/ফাইল writable রাখুন (755/775)

**নোট:** Shared cPanel-এ SQLite ঠিকমতো চলে; অনেক দোকান/heavy traffic হলে পরে VPS + PostgreSQL নেওয়া ভালো।

## API Endpoints

| Method | URL | বিবরণ |
|--------|-----|--------|
| POST | `/api/v1/auth/token/` | JWT লগইন |
| POST | `/api/v1/auth/token/refresh/` | Token refresh |
| GET | `/api/v1/tenant/` | বর্তমান দোকান info |
| POST | `/api/v1/public/shops/register/` | নতুন দোকান |
| CRUD | `/api/v1/customers/` | ক্রেতা |
| CRUD | `/api/v1/products/` | পণ্য |
| CRUD | `/api/v1/sales/` | বিক্রয় |

## Environment Variables

| Variable | Default | বিবরণ |
|----------|---------|--------|
| `DJANGO_SECRET_KEY` | dev key | Production-এ অবশ্যই বদলান |
| `DJANGO_DEBUG` | `True` | Production: `False` |
| `DJANGO_ALLOWED_HOSTS` | localhost | আপনার ডোমেইন |
| `SQLITE_PATH` | `db.sqlite3` | DB ফাইল path |

## Files

```
hisabkhata/
├── api/                 # Serializers + ViewSets
├── web/                 # HTML TemplateViews
├── tenants/             # Shop model + setup_shop command
├── passenger_wsgi.py    # cPanel entry point
├── db.sqlite3           # SQLite database (migrate পরে)
└── templates/web/
```
