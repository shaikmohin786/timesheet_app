# Timesheet Real-time App (Flask + Firebase Realtime DB)

This is a ready-to-deploy full-stack Flask application with a Bootstrap-based modern UI and real-time updates using Firebase Realtime Database.

## Features
- Admin panel (HR): add/edit/delete employees, view real-time timesheets
- Employee panel: login with ID and password, submit daily timesheets
- Real-time updates: Admin dashboard updates instantly via Firebase client SDK
- Secure server-side Firebase access using service account (provided as environment variable)

## Deploy (Render)
1. Push this repo to GitHub.
2. Create a new Web Service on Render, connect the repo.
3. Set **Start Command**: `gunicorn app:app`
4. Add Environment Variables on Render:
   - `FIREBASE_DB_URL` -> e.g. https://your-project.firebaseio.com
   - `FIREBASE_SERVICE_ACCOUNT` -> paste the **entire** service account JSON content (multiline)
   - `FIREBASE_CLIENT_CONFIG` -> paste the firebase client config JSON (single-line or valid JSON)
   - `ADMIN_PASSWORD` -> a strong admin password
   - `FLASK_SECRET_KEY` -> any secret string
5. Deploy and open the app URL.
6. Visit `/admin/login` to login as admin. Use the ADMIN_PASSWORD env var value.

## Local testing
1. Create virtualenv and install deps:
   ```
   python -m venv venv
   source venv/bin/activate
   pip install -r requirements.txt
   ```
2. Export env vars locally (example):
   ```
   export FIREBASE_DB_URL="https://your-project.firebaseio.com"
   export FIREBASE_SERVICE_ACCOUNT="$(cat /path/to/serviceAccountKey.json)"
   export FIREBASE_CLIENT_CONFIG='{"apiKey":"...","authDomain":"...","databaseURL":"https://your-project.firebaseio.com","projectId":"...","storageBucket":"...","messagingSenderId":"...","appId":"..."}'
   export ADMIN_PASSWORD="choose-a-strong-password"
   export FLASK_SECRET_KEY="some-secret"
   ```
3. Run:
   ```
   python app.py
   ```

## Notes
- Passwords are hashed with bcrypt.
- For production, lock down Firebase rules and rotate service accounts if leaked.
