# DevHub Threads — منصة مطورين عربية (Django)

هذه منصة كاملة للمبرمجين: منشورات + أكواد + تاغات + تعليقات + لايك/حفظ + متابعة + مجتمعات + مراسلة + إشعارات.

## تشغيل محلي / Cloud Shell
```bash
pip install -r requirements.txt
python manage.py migrate --run-syncdb
python manage.py createsuperuser
python manage.py runserver 0.0.0.0:8000
```

## بيئة الإنتاج (موصى بها)
- استخدم Postgres عبر متغير: `DATABASE_URL`
- عيّن:
  - `DEBUG=0`
  - `SECRET_KEY=...`
  - `ALLOWED_HOSTS=yourdomain.com yourapp.onrender.com yourapp.vercel.app`
  - `CSRF_TRUSTED_ORIGINS=https://yourdomain.com https://yourapp.onrender.com https://yourapp.vercel.app`

> ملاحظة: على Vercel، SQLite محلي غير دائم. الأفضل Postgres.

## Vercel
- موجود `vercel.json` و `api/index.py`
- عيّن Environment Variables في Vercel:
  - `SECRET_KEY`
  - `DEBUG=0`
  - `DATABASE_URL` (Postgres) — الأفضل
- Build Command:
  - `bash build_files.sh`

## Render
- موجود `render.yaml` جاهز
- اربط الريبو وسيتم إنشاء Postgres وتشغيل migrations و collectstatic تلقائيًا.

## Panel / cavirox
- موجود `Procfile` و `passenger_wsgi.py`
- شغّل gunicorn وطبّق migrate و collectstatic.

