# Mama's Kitchen — Restaurant Web App

A full-stack restaurant website built with Flask and PostgreSQL, deployed on AWS.
Built as a practical cloud engineering project — real production deployment,
not just a tutorial exercise.

**Live site:** https://beefking-restaurant.duckdns.org

## Features

- **Public site** — home page, menu (with photos), online ordering placeholder,
  and a table reservation form
- **Admin panel** — password-protected dashboard to add/edit/delete menu items
  (with photo upload), and to view/delete incoming reservations
- Mobile-friendly, responsive design with a collapsible nav menu
- Secure password field with show/hide toggle on the admin login

## Tech stack

- **Backend:** Python, Flask, SQLAlchemy
- **Database:** PostgreSQL (local dev), Amazon RDS (production)
- **Frontend:** Jinja2 templates, vanilla CSS/JS (no frameworks)
- **Hosting:** AWS EC2 (Ubuntu), Gunicorn, Nginx (reverse proxy)
- **Domain & HTTPS:** DuckDNS + Let's Encrypt (Certbot), auto-renewing
- **Monitoring:** AWS CloudWatch (billing alarm, EC2 CPU alarm)

## Project structure

```
restaurant_app/
├── app.py              # Flask routes and app setup
├── models.py            # SQLAlchemy models (MenuItem, Reservation)
├── config.py             # Reads DB URL / secrets from environment variables
├── requirements.txt
├── static/
│   ├── css/style.css
│   └── uploads/          # Uploaded menu photos (not committed to git)
└── templates/            # Jinja2 HTML templates
```

## Local setup

1. Install PostgreSQL locally and create a database:
   ```
   createdb restaurant_db
   ```

2. Create a virtual environment and install dependencies:
   ```
   python3 -m venv venv
   source venv/bin/activate      # on Windows: venv\Scripts\activate
   pip install -r requirements.txt
   ```

3. Copy `.env.example` to `.env` and fill in real values:
   ```
   cp .env.example .env
   ```
   `app.py` loads this automatically via `python-dotenv` — no manual `export`
   needed.

4. Create the database tables:
   ```python
   python3
   >>> from app import app
   >>> from models import db
   >>> with app.app_context():
   ...     db.create_all()
   ```
   Note: `db.create_all()` only creates *missing* tables — it won't add new
   columns to tables that already exist. If you pull a change that adds a
   column to an existing model, you'll need to run an `ALTER TABLE` manually
   (see below).

5. Run the app:
   ```
   python3 app.py
   ```
   Visit http://127.0.0.1:5000

## Admin access

Visit `/admin/login` (there's also a small "Admin" link in the site footer).
Log in with the password set in `ADMIN_PASSWORD` in your `.env`. From the
dashboard you can:
- Add/edit/delete menu items, including uploading a photo for each
- View and delete table reservations

## Adding a new database column later

If a model gains a new field (like `image_url` did), existing databases
need a manual migration since `db.create_all()` won't alter existing tables:

```sql
ALTER TABLE menu_items ADD COLUMN new_column_name VARCHAR(500);
```

Run this on both your local database and the production RDS instance.

## Deployment overview

- App runs under **Gunicorn** as a systemd service (`restaurant.service`),
  so it restarts automatically on crash or server reboot
- **Nginx** reverse-proxies port 80/443 to Gunicorn on `127.0.0.1:8000`,
  and serves `/static/` files directly
- **Certbot** manages the SSL certificate and renews it automatically
- Environment variables (DB credentials, secret key, admin password) live
  in a `.env` file on the server — never committed to git

To deploy a code change:
```
git add .
git commit -m "your message"
git push
```
Then on the server:
```
ssh -i your-key.pem ubuntu@your-server-ip
cd ~/restaurant-app
git pull
sudo systemctl restart restaurant
```

## Security notes

- `.env` (real secrets) and `static/uploads/` (user-uploaded photos) are
  excluded from git via `.gitignore` — only `.env.example` (placeholder
  values) is committed
- Admin login uses a single shared password via environment variable and
  session-based auth — sufficient for a one-admin use case; a multi-user
  system with hashed passwords would be a natural upgrade later
