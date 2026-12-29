# Prisoner Management System

## Local development

The project defaults to Django development mode with SQLite, local static files,
and console email. No deployment environment variables are required.

```sh
python -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python manage.py migrate
.venv/bin/python manage.py createsuperuser
.venv/bin/python manage.py runserver
```

Open `http://127.0.0.1:8000/`. The first superuser can configure the operational
station from **Management overview → Station setup**. A database with no
stations can still render the dashboard and remains empty until configuration.
Station and prisoner features become available once the station is saved.

## Staff roles

The project provisions four Django Groups after migrations:

- **Administrator** — manage station, staff and application records.
- **Officer** — admit/update prisoners and record releases, discharges,
  visitations, punishments, photos, and body markings; cannot delete legal
  records or manage accounts.
- **Clerk** — view and update prisoner records and view related history.
- **Viewer** — read-only access.

Superusers have full access. Create staff accounts and assign roles in the
custom management portal. Existing users are not automatically promoted;
users without one of the four roles cannot access the staff portal. Native
Django admin remains available to superusers as a maintenance fallback.

## Data and migrations

Run `python manage.py migrate` before starting the application. The
single-station migration preserves existing records and assigns unassigned
legacy prisoners to a default station when legacy prisoner records exist.
Fresh databases remain unconfigured until a superuser creates the station in
the portal. Existing records assigned to multiple stations must be reviewed
before adopting this single-operational-station setup.

## Validation

```sh
.venv/bin/python manage.py check
.venv/bin/python manage.py test
.venv/bin/python manage.py makemigrations --check --dry-run
```

`DEBUG=True` and the local development secret in `pms/settings.py` are for
development only and must not be used to deploy a live service.
