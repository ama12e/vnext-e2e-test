"""Flask タスク管理アプリ — Web UI + API + SQLite"""

import sqlite3
import os
from datetime import datetime
from flask import Flask, request, jsonify, render_template, redirect, url_for

app = Flask(__name__)
DB_PATH = os.path.join(os.path.dirname(__file__), "tasks.db")


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db()
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            description TEXT DEFAULT '',
            status TEXT NOT NULL DEFAULT 'open',
            assignee TEXT DEFAULT NULL,
            deadline TEXT DEFAULT NULL,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS audit_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            task_id INTEGER NOT NULL,
            action TEXT NOT NULL,
            actor TEXT NOT NULL,
            details TEXT DEFAULT '',
            created_at TEXT NOT NULL
        );
    """)
    conn.close()


@app.route("/")
def index():
    conn = get_db()
    tasks = conn.execute("SELECT * FROM tasks ORDER BY id DESC").fetchall()
    conn.close()
    today = datetime.now().strftime("%Y-%m-%d")
    return render_template("index.html", tasks=tasks, today=today)


@app.route("/tasks/new", methods=["GET", "POST"])
def new_task():
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        description = request.form.get("description", "").strip()
        if not title:
            return render_template("new_task.html", error="Title is required")
        now = datetime.now().isoformat()
        conn = get_db()
        cursor = conn.execute(
            "INSERT INTO tasks (title, description, status, created_at, updated_at) VALUES (?, ?, 'open', ?, ?)",
            (title, description, now, now),
        )
        task_id = cursor.lastrowid
        conn.execute(
            "INSERT INTO audit_log (task_id, action, actor, details, created_at) VALUES (?, 'create', 'user', ?, ?)",
            (task_id, f"Created task: {title}", now),
        )
        conn.commit()
        conn.close()
        return redirect(url_for("index"))
    return render_template("new_task.html")


@app.route("/tasks/<int:task_id>")
def task_detail(task_id):
    conn = get_db()
    task = conn.execute("SELECT * FROM tasks WHERE id = ?", (task_id,)).fetchone()
    logs = conn.execute("SELECT * FROM audit_log WHERE task_id = ? ORDER BY id DESC", (task_id,)).fetchall()
    conn.close()
    if not task:
        return "Task not found", 404
    return render_template("task_detail.html", task=task, logs=logs)


# API endpoints
@app.route("/api/tasks", methods=["GET"])
def api_list_tasks():
    conn = get_db()
    tasks = conn.execute("SELECT * FROM tasks ORDER BY id DESC").fetchall()
    conn.close()
    return jsonify([dict(t) for t in tasks])


@app.route("/api/tasks", methods=["POST"])
def api_create_task():
    data = request.get_json()
    title = data.get("title", "").strip()
    if not title:
        return jsonify({"error": "Title is required"}), 400
    now = datetime.now().isoformat()
    deadline = data.get("deadline") or None
    conn = get_db()
    cursor = conn.execute(
        "INSERT INTO tasks (title, description, status, deadline, created_at, updated_at) VALUES (?, ?, 'open', ?, ?, ?)",
        (title, data.get("description", ""), deadline, now, now),
    )
    task_id = cursor.lastrowid
    conn.execute(
        "INSERT INTO audit_log (task_id, action, actor, details, created_at) VALUES (?, 'create', 'api', ?, ?)",
        (task_id, f"Created: {title}", now),
    )
    conn.commit()
    task = conn.execute("SELECT * FROM tasks WHERE id = ?", (task_id,)).fetchone()
    conn.close()
    return jsonify(dict(task)), 201


@app.route("/api/tasks/<int:task_id>", methods=["GET"])
def api_get_task(task_id):
    conn = get_db()
    task = conn.execute("SELECT * FROM tasks WHERE id = ?", (task_id,)).fetchone()
    conn.close()
    if not task:
        return jsonify({"error": "Not found"}), 404
    return jsonify(dict(task))


if __name__ == "__main__":
    init_db()
    app.run(debug=True, port=5555)
