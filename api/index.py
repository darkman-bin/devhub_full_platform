import os
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.append(str(BASE_DIR))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "threader.settings")

import django
django.setup()

# ✅ Vercel: إذا ما في DATABASE_URL بنستخدم SQLite /tmp ونطبق migrate تلقائيًا (Demo)
if os.environ.get("VERCEL") and not os.environ.get("DATABASE_URL"):
    try:
        from django.core.management import call_command
        call_command("migrate", interactive=False, run_syncdb=True, verbosity=0)
    except Exception:
        pass

from django.core.wsgi import get_wsgi_application
app = get_wsgi_application()
