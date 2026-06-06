# Burlington Tennis Booking Job

A dockerized python script that automatically schedules your preferred courts and times on Burlington Tennis or Pickleball. It pulls your dynamic booking preferences (e.g. `preferred_times`, `target_date`, `court_priority`) directly from PocketBase, which is managed via the web UI.

## Configuration

1. Copy `config_example.json` to `config.json` and fill in your credentials.
   - **pocketbase**: Used to fetch the target date and user preferences.
   - **tennis**: Your login credentials for the Burlington tennis booking site.

Alternatively, you can provide these as environment variables:
- `TENNIS_USER_ID`
- `TENNIS_PASSWORD`
- `PB_URL`
- `PB_ADMIN_EMAIL`
- `PB_ADMIN_PASSWORD`

## Running Locally

Requires `pipenv` to be installed.

```bash
pipenv install
pipenv run python main.py
```

## Running via Docker Compose

This project is configured to run as a cronjob (daily at 11:59 PM) inside a Docker container.

```bash
docker compose up -d
```
