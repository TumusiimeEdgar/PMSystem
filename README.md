# Prisoner Management System

## Local setup

Use Python 3.12 or later and a virtual environment:

```sh
python -m venv .venv
.venv/bin/pip install -r requirements.txt
DJANGO_DEBUG=1 .venv/bin/python manage.py migrate
DJANGO_DEBUG=1 .venv/bin/python manage.py createsuperuser
DJANGO_DEBUG=1 .venv/bin/python manage.py runserver
```

New accounts are non-staff and cannot access prisoner data. Create staff accounts
through Django admin or promote approved users with `is_staff`; public
registration is disabled outside debug mode by default.

## Deployment configuration

Set `DJANGO_SECRET_KEY` to a new, randomly generated secret and set
`DJANGO_DEBUG=0`. Set `DJANGO_ALLOWED_HOSTS` to the exact hostnames serving the
application, `DJANGO_PRISON_NAME` to seed the station name on a new database,
and configure the `DJANGO_DB_*` variables for a production database. An
existing station name is preserved by the migration. SQLite is intended for
local development; production deployments should use a supported database
backend and its corresponding Python driver.

Serve the application exclusively over HTTPS. Secure cookies, SSL redirect,
and one-year HSTS are enabled by default when debug mode is off. Only enable
HSTS after confirming that the entire domain is permanently HTTPS. Configure
`DJANGO_CSRF_TRUSTED_ORIGINS` for trusted origins when required by the proxy.
If TLS terminates at a reverse proxy, either enforce HTTPS redirects there or
set `DJANGO_TRUST_X_FORWARDED_PROTO=1` only when the proxy strips any client
supplied `X-Forwarded-Proto` header and sets its own.
Configure email using `DJANGO_EMAIL_*` and `DJANGO_CONTACT_RECIPIENTS`; do not
put credentials in source control.

Run database migrations before serving traffic. The migration creates or
selects one default station and assigns unassigned legacy prisoner records to
it. It stops if existing prisoner records are assigned to multiple stations,
so they must be reviewed and consolidated before this single-station upgrade.
The migration also stops if existing station names are duplicated; resolve
those duplicates before upgrading.
The application only exposes records assigned to the default station. Staff
users and Django admin are restricted to that station; create/modify multiple
prison stations only after implementing explicit user-to-station access.
Keep `MEDIA_ROOT` outside any web-server document root; uploaded images are
served through an authenticated station-scoped endpoint.

The Django secret key and SMTP app password previously present in project
settings must be rotated. Removing values from the current settings file does
not remove them from existing Git history.

## Checks

```sh
.venv/bin/python manage.py check
.venv/bin/python manage.py test
.venv/bin/python manage.py makemigrations --check --dry-run
```
