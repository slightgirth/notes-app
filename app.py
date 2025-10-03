from __future__ import annotations
from datetime import datetime
import os

from flask import Flask, render_template, request, redirect, url_for, flash
from flask_sqlalchemy import SQLAlchemy
import markdown as md

# --- Paths & Config ---
BASE_DIR = os.path.abspath(os.path.dirname(__file__))
DB_PATH = os.path.join(BASE_DIR, "notes.sqlite3")

app = Flask(__name__)
app.config["SQLALCHEMY_DATABASE_URI"] = f"sqlite:///{DB_PATH}"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
app.config["SECRET_KEY"] = "dev-secret-key"  # replace for production

db = SQLAlchemy(app)

# --- Models ---
class Note(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(280), nullable=False)
    content = db.Column(db.Text, nullable=False)
    tags = db.Column(db.String(280), default="")  # comma-separated
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(
        db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False
    )

    def tag_list(self):
        return [t.strip() for t in (self.tags or "").split(",") if t.strip()]

# --- Filters ---
@app.template_filter("md")
def render_markdown(text: str):
    """Render Markdown to HTML (used in templates)."""
    return md.markdown(text or "", extensions=["fenced_code", "tables"])

# --- Routes ---
@app.route("/", methods=["GET"])
def index():
    q = request.args.get("q", "").strip()
    tag = request.args.get("tag", "").strip()
    query = Note.query

    if q:
        like = f"%{q}%"
        query = query.filter(
            (Note.title.ilike(like))
            | (Note.content.ilike(like))
            | (Note.tags.ilike(like))
        )
    if tag:
        like = f"%{tag}%"
        query = query.filter(Note.tags.ilike(like))

    notes = query.order_by(Note.updated_at.desc()).all()
    return render_template("index.html", notes=notes, q=q, tag=tag)

@app.route("/add", methods=["POST"])
def add():
    title = request.form.get("title", "").strip()
    content = request.form.get("content", "").strip()
    tags = request.form.get("tags", "").strip()

    if not title or not content:
        flash("Title and content are required.", "error")
        return redirect(url_for("index"))

    note = Note(title=title, content=content, tags=tags)
    db.session.add(note)
    db.session.commit()
    flash("Note added!", "ok")
    return redirect(url_for("index"))

@app.route("/edit/<int:note_id>", methods=["POST"])
def edit(note_id: int):
    note = Note.query.get_or_404(note_id)
    title = request.form.get("title", "").strip()
    content = request.form.get("content", "").strip()
    tags = request.form.get("tags", "").strip()

    if not title or not content:
        flash("Title and content are required.", "error")
        return redirect(url_for("index"))

    note.title = title
    note.content = content
    note.tags = tags
    db.session.commit()
    flash("Note updated!", "ok")
    return redirect(url_for("index"))

@app.route("/delete/<int:note_id>", methods=["POST"])
def delete(note_id: int):
    note = Note.query.get_or_404(note_id)
    db.session.delete(note)
    db.session.commit()
    flash("Note deleted.", "ok")
    return redirect(url_for("index"))

# --- Entrypoint ---
if __name__ == "__main__":
    # Ensure DB/tables exist (Flask 3.x safe)
    with app.app_context():
        db.create_all()
    app.run(debug=True)
