# MediLocker

A consent-based medical record locker built with Python and Django.
A portfolio project: it uses made-up data only and is not for real patient records.

## Status

- [x] Step 1: project setup, six roles, signup, login, access control, tests
- [x] Step 2: patient registration, smart card with QR, camera scan, block and reissue
- [x] Step 3: medical records and reports, encrypted with AES-256-GCM
- [ ] Step 4: consent, emergency view, audit log
- [ ] Step 5: prescriptions, claims, appointments
- [ ] Step 6: analytics dashboard

## Run it (Windows)

Needs Python 3.10 or newer.

```bat
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
python -c "from django.core.management.utils import get_random_secret_key as k; print(k())"
```

Paste the printed key into `.env` after `SECRET_KEY=`, then:

```bat
python manage.py make_record_key
python manage.py migrate
python manage.py seed_demo
python manage.py runserver
```

Open http://127.0.0.1:8000 and log in as `demo_patient`, `demo_hospital`, `demo_doctor`,
`demo_pharmacy`, `demo_insurer` or `demo_admin`. The password is `Demo@Medi2026` (local demo only).

In PowerShell, if activation says "running scripts is disabled", first run
`Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned`.

On macOS or Linux use `source .venv/bin/activate` and `cp` in place of `copy`.

To use the Django admin at `/admin`, run `python manage.py createsuperuser`.

## Try the smart card

1. Log in as `demo_hospital`, register a made-up patient and issue a card.
2. Save a screenshot of the card.
3. Log in as `demo_doctor`, open **Scan a card**, and show the QR to the camera or upload the screenshot.
4. Reissue the card and scan the old picture again: it is refused.

The QR holds only a random token, never medical data.

## How records are protected

- Diagnosis, notes, file names and reports are encrypted with AES-256-GCM before saving.
  `python manage.py peek_database` shows what is stored.
- The key is `RECORD_KEY` in `.env`, never in Git. If it is lost, records cannot be recovered.
- A doctor adds records only within 15 minutes of scanning an active card.
- Limits: names and emergency details are not encrypted, and one key protects all records.

## Run the tests

```bat
python manage.py test
```

## Push to GitHub

Create an empty repository on GitHub, then:

```bat
git init
git add .
git status
git commit -m "Step 1: project setup, roles and login"
git branch -M main
git remote add origin https://github.com/YOUR-USERNAME/medilocker.git
git push -u origin main
```

Check in `git status` that `.env` and `db.sqlite3` are not listed.
