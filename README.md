# Workout Helper Web App

Small Flask web application that helps with daily workouts:
- Browse workouts by level/category
- Build a simple daily plan by target minutes
- Log completed workouts and track total minutes

## Run locally

```bash
pip install -r requirements.txt
python run.py
```

Web app runs on `http://localhost:5000`.
API endpoints are available under the same host.

## Web page

- `GET /` opens the workout dashboard in your browser.

## Endpoints

- `GET /health`
- `GET /workouts?level=beginner&category=cardio`
- `GET /plan?minutes=30`
- `POST /log`
- `GET /log`

## Example requests

```bash
curl http://localhost:5000/workouts
curl "http://localhost:5000/plan?minutes=35"
curl -X POST http://localhost:5000/log \
  -H "Content-Type: application/json" \
  -d "{\"workout_id\":2,\"completed_minutes\":15}"
curl http://localhost:5000/log
```
