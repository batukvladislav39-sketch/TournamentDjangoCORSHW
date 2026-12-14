from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

SECRET_KEY = "dev-only-not-for-production"
DEBUG = True
ALLOWED_HOSTS = ["127.0.0.1", "localhost"]

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "rest_framework",
    "django_filters",   # ← нове в ПР №2.17.3
    "corsheaders",      # ← нове в ПР №2.17.3
    "scoreboard",
]

MIDDLEWARE = [
    # CorsMiddleware мусить стояти ВИЩЕ за CommonMiddleware: інакше редірект
    # CommonMiddleware піде без CORS-заголовків, і браузер приховає відповідь.
    "corsheaders.middleware.CorsMiddleware",
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": BASE_DIR / "db.sqlite3",
    }
}

AUTH_PASSWORD_VALIDATORS = []

LANGUAGE_CODE = "uk"
TIME_ZONE = "Europe/Kyiv"
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

REST_FRAMEWORK = {
    # Конверт {count, next, previous, results} із ПР №2.16.3.
    # Власний клас із page_size_query_param підключається у в'юсі матчів.
    "DEFAULT_PAGINATION_CLASS": "rest_framework.pagination.PageNumberPagination",
    "PAGE_SIZE": 20,
    "EXCEPTION_HANDLER": "scoreboard.exceptions.exception_handler",
}

# Рівно один дозволений origin. Зірочки (CORS_ALLOW_ALL_ORIGINS) тут бути не
# повинно: тоді перевірка «чужий origin не проходить» стає неперевірюваною.
CORS_ALLOWED_ORIGINS = ["http://localhost:3000"]

# Без цього рядка заголовок у відповіді є, а JS бачить undefined.
CORS_EXPOSE_HEADERS = ["X-Poll-After"]
