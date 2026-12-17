import json
import os
from datetime import date
from flask import Flask, flash, jsonify, redirect, render_template, request, url_for
from dotenv import load_dotenv

from database import (
    create_task, delete_task, get_dashboard_data, get_note,
    get_tasks, init_db, save_note, update_task
)

load_dotenv()

app = Flask(__name__)
app.config["SECRET_KEY"] = os.getenv("FLASK_SECRET_KEY", "local-dev-key-change-me")
init_db()


@app.template_filter("pretty_date")
def pretty_date(value):
    if not value:
        return "Not specified"
    try:
        return date.fromisoformat(value).strftime("%d %b %Y")
    except (TypeError, ValueError):
        return value


@app.route("/")
def dashboard():
    data = get_dashboard_data()
    return render_template("dashboard.html", **data, today=date.today().isoformat())


@app.route("/analyze", methods=["GET", "POST"])
def analyze():
    if request.method == "POST":
        title = request.form.get("title", "").strip() or "Untitled notes"
        content = request.form.get("content", "").strip()
        subject = request.form.get("subject", "").strip()

        if not content:
            flash("Paste your notes before analysing them.", "error")
            return render_template("analyze.html", title=title, content=content, subject=subject)

        result, error, demo_mode = analyze_notes(content)
        if error:
            flash(error, "error")
            return render_template("analyze.html", title=title, content=content, subject=subject)

        note_id = save_note(title, content, result["summary"])
        for item in result["tasks"]:
            create_task(
                title=item["title"],
                description=item.get("description", ""),
                subject=subject,
                owner=item.get("owner") or "",
                due_date=item.get("due_date") or "",
                priority=item.get("priority", "Medium"),
                source_note_id=note_id,
            )

        if demo_mode:
            flash("Demo analysis complete. Add a Groq API key to enable AI-generated results.", "success")
        else:
            flash(f"Analysis complete. {len(result['tasks'])} action item(s) added.", "success")
        return redirect(url_for("note_detail", note_id=note_id))

    return render_template("analyze.html", title="", content="", subject="")


def analyze_notes(content):
    """Analyse notes with Groq. A transparent local demo is used without an API key."""
    api_key = os.getenv("GROQ_API_KEY", "").strip()
    if not api_key:
        return demo_analysis(content), None, True

    try:
        from groq import Groq

        client = Groq(api_key=api_key)
        completion = client.chat.completions.create(
            model=os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile"),
            temperature=0,
            response_format={"type": "json_object"},
            messages=[
                {
                    "role": "system",
                    "content": """
You are StudyWise AI, an accurate study-notes organiser.
Return one JSON object with exactly these top-level keys:
{
  "summary": "A short, faithful summary of the notes.",
  "tasks": [
    {
      "title": "A concise action item",
      "description": "Relevant detail from the notes or an empty string",
      "owner": null,
      "due_date": null,
      "priority": "Low"
    }
  ]
}
Rules:
- Do not add facts that are not in the notes.
- Extract only clear actions that someone needs to do. Do not turn general facts into tasks.
- Use owner only when a person is clearly named as responsible; otherwise use null.
- Use due_date only when a complete calendar date is explicitly stated (YYYY-MM-DD). Otherwise use null. Do not calculate or guess dates from words such as tomorrow or next week.
- Use priority High only when the notes clearly indicate urgency/importance; Low only when clearly low priority; otherwise Medium.
- If there are no clear action items, return an empty tasks array.
- Keep the summary concise and preserve the meaning of the source.
- Do not include markdown fences.
"""
                },
                {"role": "user", "content": content},
            ],
        )
        raw = completion.choices[0].message.content or "{}"
        parsed = json.loads(raw)
        return validate_analysis(parsed), None, False
    except Exception as exc:
        app.logger.exception("Groq analysis failed")
        return None, "The AI service could not analyse these notes. Check your API key, internet connection and model setting, then try again.", False


def demo_analysis(content):
    """Simple rule-based demonstration; this is not presented as AI analysis."""
    lines = [line.strip(" -\t•") for line in content.splitlines() if line.strip()]
    action_words = ("todo", "to do", "need to", "must", "submit", "complete", "prepare",
                    "revise", "study", "read", "email", "send", "finish", "bring", "create")
    tasks = []
    for line in lines:
        lowered = line.lower()
        if any(word in lowered for word in action_words):
            clean = line.strip()
            tasks.append({
                "title": clean[:110],
                "description": "Detected by the local demo rule. Review this task before relying on it.",
                "owner": None,
                "due_date": None,
                "priority": "Medium",
            })
    summary = " ".join(lines[:3])
    if len(summary) > 420:
        summary = summary[:417].rsplit(" ", 1)[0] + "..."
    if not summary:
        summary = "No readable note content was found."
    return {"summary": summary, "tasks": tasks}


def validate_analysis(data):
    if not isinstance(data, dict):
        raise ValueError("AI response must be a JSON object.")
    summary = str(data.get("summary", "")).strip()[:2000] or "No summary returned."
    raw_tasks = data.get("tasks", [])
    if not isinstance(raw_tasks, list):
        raw_tasks = []

    tasks = []
    for item in raw_tasks:
        if not isinstance(item, dict):
            continue
        title = str(item.get("title", "")).strip()[:180]
        if not title:
            continue
        due_date = item.get("due_date")
        if due_date:
            try:
                date.fromisoformat(str(due_date))
                due_date = str(due_date)
            except ValueError:
                due_date = None
        priority = str(item.get("priority", "Medium")).title()
        if priority not in {"Low", "Medium", "High"}:
            priority = "Medium"
        owner = item.get("owner")
        tasks.append({
            "title": title,
            "description": str(item.get("description", "")).strip()[:1000],
            "owner": str(owner).strip()[:100] if owner else None,
            "due_date": due_date,
            "priority": priority,
        })
    return {"summary": summary, "tasks": tasks}


@app.route("/note/<int:note_id>")
def note_detail(note_id):
    note = get_note(note_id)
    if not note:
        flash("That note could not be found.", "error")
        return redirect(url_for("dashboard"))
    return render_template("note_detail.html", note=note, tasks=get_tasks(note_id=note_id))


@app.route("/tasks")
def tasks_page():
    status = request.args.get("status", "all")
    priority = request.args.get("priority", "all")
    tasks = get_tasks(status=status, priority=priority)
    return render_template("tasks.html", tasks=tasks, selected_status=status, selected_priority=priority)


@app.route("/tasks/add", methods=["POST"])
def add_task():
    title = request.form.get("title", "").strip()
    if not title:
        flash("A task needs a title.", "error")
        return redirect(url_for("tasks_page"))
    create_task(
        title=title,
        description=request.form.get("description", "").strip(),
        subject=request.form.get("subject", "").strip(),
        owner=request.form.get("owner", "").strip(),
        due_date=request.form.get("due_date", "").strip(),
        priority=request.form.get("priority", "Medium"),
    )
    flash("Task added.", "success")
    return redirect(url_for("tasks_page"))


@app.route("/tasks/<int:task_id>/update", methods=["POST"])
def task_update(task_id):
    update_task(
        task_id,
        title=request.form.get("title", "").strip(),
        description=request.form.get("description", "").strip(),
        subject=request.form.get("subject", "").strip(),
        owner=request.form.get("owner", "").strip(),
        due_date=request.form.get("due_date", "").strip(),
        priority=request.form.get("priority", "Medium"),
        status=request.form.get("status", "Pending"),
    )
    flash("Task updated.", "success")
    return redirect(request.referrer or url_for("tasks_page"))


@app.route("/tasks/<int:task_id>/toggle", methods=["POST"])
def task_toggle(task_id):
    from database import toggle_task
    toggle_task(task_id)
    return redirect(request.referrer or url_for("tasks_page"))


@app.route("/tasks/<int:task_id>/delete", methods=["POST"])
def task_delete(task_id):
    delete_task(task_id)
    flash("Task deleted.", "success")
    return redirect(request.referrer or url_for("tasks_page"))


@app.route("/planner")
def planner():
    tasks = get_tasks(status="Pending")
    return render_template("planner.html", tasks=tasks)


@app.route("/history")
def history():
    from database import get_notes
    return render_template("history.html", notes=get_notes())


if __name__ == "__main__":
    app.run(debug=True)
