# Pulse: a Django music streaming app

Pulse is a music streaming web app built with Django. It has a persistent audio player, playlists, likes, charts and uploads, and works on both desktop and mobile.

## Features

- **Persistent player**: queues the tracks on the current page, with seek, volume, shuffle, repeat and keyboard controls (Space, Shift+←/→). Your track and position are restored after you navigate to another page.
- **Library**: playlists (create, add and remove songs, delete), liked songs, downloads, artists and albums.
- **Discovery**: home feed, charts ranked by real play counts, new releases, a shuffled "For you" mix, genre pages and search across songs, artists, albums and genres.
- **Uploads**: signed-in users can upload songs and add artists, albums and genres.
- **Accounts**: sign up with a profile (name, date of birth, country, photo), log in and view your profile page.
- **Responsive layout**: a sidebar on desktop; a bottom tab bar and mini-player on mobile.

## Tech stack

Django 5.1, SQLite or Postgres, Tailwind CSS, vanilla JavaScript, WhiteNoise and Gunicorn.

## Run locally

```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_demo      # 12 generated tracks, 5 artists, 3 playlists
python manage.py runserver
```

`seed_demo` generates its own audio clips and cover art, so there are no copyrighted files involved and the repo contains no binary media.

## Deploy to Render

1. In Render, choose **New → Blueprint** and select this repository.
2. Render reads `render.yaml`, creates the `pulse-music` web service, generates `SECRET_KEY` and runs `build.sh`. The build installs dependencies, collects static files, runs migrations and seeds the demo music.
3. Optional settings:
   - `DATABASE_URL`: use Postgres so accounts persist across redeploys.
   - `DJANGO_SUPERUSER_USERNAME`, `DJANGO_SUPERUSER_EMAIL`, `DJANGO_SUPERUSER_PASSWORD`: create an admin account during the build.

On Render's free plan, files uploaded through the site are lost on each redeploy. The seeded demo content is regenerated on every build.
