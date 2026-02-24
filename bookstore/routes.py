import json
from pathlib import Path

from flask import abort, jsonify, redirect, render_template, request, url_for
from flasgger import Swagger

from bookstore import app

swagger = Swagger(app)
DATA_DIR = Path(__file__).parent
WORKOUTS_PATH = DATA_DIR / "workouts.json"
WORKOUT_LOG_PATH = DATA_DIR / "workout_log.json"


def _read_json(path, default):
    if not path.exists():
        return default
    with path.open("r", encoding="utf-8") as file:
        return json.load(file)


def _write_json(path, payload):
    with path.open("w", encoding="utf-8") as file:
        json.dump(payload, file, indent=2)


def load_workouts():
    return _read_json(WORKOUTS_PATH, [])


def load_workout_log():
    return _read_json(WORKOUT_LOG_PATH, [])


def save_workout_log(entries):
    _write_json(WORKOUT_LOG_PATH, entries)


@app.route("/health", methods=["GET"])
def health():
    return jsonify({"status": "ok"}), 200


@app.route("/", methods=["GET"])
def home():
    workouts_data = load_workouts()
    entries = load_workout_log()
    total_minutes = sum(item.get("completed_minutes", 0) for item in entries)

    plan_minutes = request.args.get("minutes")
    plan_payload = None
    plan_error = None
    if plan_minutes:
        try:
            target_minutes = int(plan_minutes)
            if target_minutes <= 0:
                raise ValueError
            selected = []
            scheduled = 0
            for workout in workouts_data:
                if scheduled >= target_minutes:
                    break
                selected.append(workout)
                scheduled += int(workout.get("minutes", 0))
            plan_payload = {
                "target_minutes": target_minutes,
                "scheduled_minutes": scheduled,
                "workouts": selected,
            }
        except ValueError:
            plan_error = "Target minutes must be a positive integer."

    return render_template(
        "index.html",
        workouts=workouts_data,
        log_entries=entries,
        total_minutes=total_minutes,
        plan=plan_payload,
        plan_error=plan_error,
        log_error=request.args.get("log_error"),
    )


@app.route("/web/log", methods=["POST"])
def web_log_workout():
    workout_id_raw = request.form.get("workout_id")
    completed_raw = request.form.get("completed_minutes")

    try:
        workout_id = int(workout_id_raw)
        completed_minutes = int(completed_raw)
    except (TypeError, ValueError):
        return redirect(url_for("home", log_error="Enter valid numbers for workout and minutes."))

    if completed_minutes <= 0:
        return redirect(url_for("home", log_error="Completed minutes must be greater than 0."))

    workout = next((item for item in load_workouts() if item["id"] == workout_id), None)
    if workout is None:
        return redirect(url_for("home", log_error="Selected workout does not exist."))

    entry = {
        "workout_id": workout_id,
        "name": workout["name"],
        "completed_minutes": completed_minutes,
    }
    log_entries = load_workout_log()
    log_entries.append(entry)
    save_workout_log(log_entries)
    return redirect(url_for("home"))


@app.route("/workouts", methods=["GET"])
def workouts():
    """List all available workouts
    ---
    responses:
      200:
        description: Workout catalog
    """
    level = request.args.get("level")
    category = request.args.get("category")
    all_workouts = load_workouts()

    filtered = all_workouts
    if level:
        filtered = [item for item in filtered if item.get("level") == level.lower()]
    if category:
        filtered = [item for item in filtered if item.get("category") == category.lower()]

    return jsonify(filtered), 200


@app.route("/plan", methods=["GET"])
def plan():
    """Build a simple workout plan by target minutes
    ---
    parameters:
      - name: minutes
        in: query
        type: integer
        required: false
        description: Daily target minutes (default 30)
    responses:
      200:
        description: Suggested plan for the day
      400:
        description: Invalid target minutes
    """
    try:
        target_minutes = int(request.args.get("minutes", 30))
    except ValueError:
        abort(400, description="minutes must be an integer")

    if target_minutes <= 0:
        abort(400, description="minutes must be greater than 0")

    selected = []
    current_minutes = 0
    for workout in load_workouts():
        if current_minutes >= target_minutes:
            break
        selected.append(workout)
        current_minutes += int(workout.get("minutes", 0))

    return jsonify(
        {
            "target_minutes": target_minutes,
            "scheduled_minutes": current_minutes,
            "workouts": selected,
        }
    ), 200


@app.route("/log", methods=["POST"])
def log_workout():
    """Save a completed workout entry
    ---
    parameters:
      - name: body
        in: body
        required: true
        schema:
          type: object
          properties:
            workout_id:
              type: integer
            completed_minutes:
              type: integer
    responses:
      201:
        description: Workout entry created
      400:
        description: Invalid request body
    """
    payload = request.get_json(silent=True) or {}
    workout_id = payload.get("workout_id")
    completed_minutes = payload.get("completed_minutes")

    if not isinstance(workout_id, int) or not isinstance(completed_minutes, int):
        abort(400, description="workout_id and completed_minutes must be integers")

    workout = next((item for item in load_workouts() if item["id"] == workout_id), None)
    if workout is None:
        abort(400, description="Unknown workout_id")

    if completed_minutes <= 0:
        abort(400, description="completed_minutes must be greater than 0")

    entry = {
        "workout_id": workout_id,
        "name": workout["name"],
        "completed_minutes": completed_minutes,
    }

    log_entries = load_workout_log()
    log_entries.append(entry)
    save_workout_log(log_entries)

    return jsonify(entry), 201


@app.route("/log", methods=["GET"])
def get_log():
    """List completed workout entries
    ---
    responses:
      200:
        description: Workout log
    """
    entries = load_workout_log()
    total_minutes = sum(item.get("completed_minutes", 0) for item in entries)
    return jsonify({"entries": entries, "total_minutes": total_minutes}), 200
