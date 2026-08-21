# Mama's Kitchen — Restaurant Web App (Phase 1)

## What's here
- `app.py` — Flask app with routes for Home, Menu, and Reservations
- `models.py` — SQLAlchemy models: `MenuItem`, `Reservation`
- `config.py` — reads DB URL and secret key from environment variables
- `templates/` — Jinja2 HTML templates
- `static/css/style.css` — styling
- `requirements.txt` — Python dependencies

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
   Then load it (simplest way — install `python-dotenv` and add
   `from dotenv import load_dotenv; load_dotenv()` at the top of `app.py`,
   or just `export` the variables manually in your terminal).

4. Create the database tables. Open a Python shell:
   ```
   python3
   >>> from app import app
   >>> from models import db
   >>> with app.app_context():
   ...     db.create_all()
   ```

5. Run the app:
   ```
   python3 app.py
   ```
   Visit http://127.0.0.1:5000

## Adding menu items via the admin page

1. Set an admin password (in `.env` or exported in your shell):
   ```
   ADMIN_PASSWORD=some-strong-password
   ```
2. Visit http://127.0.0.1:5000/admin/login and log in.
3. From the dashboard you can add, edit, and delete menu items —
   no shell needed.

This uses a single shared password stored in an environment variable
(session-based login, no user accounts/database table). That's fine
for a one-person admin like your mom managing her own menu. If you
ever want per-user logins, that's a natural upgrade later
(Flask-Login + a `User` table with hashed passwords).

**Security note:** always set a real `ADMIN_PASSWORD` before deploying —
never leave the `changeme` default running publicly.

## Next step
Once this runs locally end-to-end (you can view the menu, submit a
reservation, and see it land in Postgres), you're ready for Phase 2:
preparing this for deployment on AWS EC2 + RDS.
