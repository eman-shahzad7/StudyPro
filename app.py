import random
from datetime import datetime
from flask import Flask, flash, redirect, render_template, request, session
from werkzeug.security import check_password_hash, generate_password_hash

from helpers import apology, get_db, login_required
from simplifier import generate_flashcards, simplify_text

app = Flask(__name__)
app.secret_key = "studypro_secret_key_change_in_prod"

@app.context_processor
def inject_user_prefs():
    if session.get("user_id"):
        db = get_db()
        user = db.execute("SELECT username, theme, preferred_style FROM users WHERE id = ?", (session["user_id"],)).fetchone()
        db.close()
        if user:
            return {"current_theme": user["theme"], "default_style": user["preferred_style"], "username": user["username"]}
    return {"current_theme": "light", "default_style": "simple", "username": None}


@app.route("/")
@login_required
def index():
    db = get_db()
    uid = session["user_id"]
    notes = db.execute("SELECT * FROM notes WHERE user_id = ? ORDER BY created_at DESC", (uid,)).fetchall()
    total_cards = db.execute("SELECT COUNT(*) AS c FROM flashcards WHERE user_id = ?", (uid,)).fetchone()["c"]
    mastered_cards = db.execute("SELECT COUNT(*) AS c FROM flashcards WHERE user_id = ? AND mastered = 1", (uid,)).fetchone()["c"]
    tasks = db.execute("SELECT * FROM study_tasks WHERE user_id = ? AND completed = 0 ORDER BY due_date ASC LIMIT 5", (uid,)).fetchall()
    quizzes = db.execute("SELECT * FROM quiz_results WHERE user_id = ? ORDER BY taken_at DESC LIMIT 5", (uid,)).fetchall()
    db.close()
    mastery_pct = round((mastered_cards / total_cards) * 100) if total_cards > 0 else 0
    return render_template("index.html", notes=notes, total_cards=total_cards, mastered_cards=mastered_cards, mastery_pct=mastery_pct, tasks=tasks, quizzes=quizzes)


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        confirmation = request.form.get("confirmation", "")

        if not username:
            return apology("must provide a username")
        if not password or password != confirmation:
            return apology("password must match and not be empty")

        db = get_db()
        try:
            cur = db.execute("INSERT INTO users (username, hash) VALUES (?, ?)", (username, generate_password_hash(password)))
            db.commit()
            session["user_id"] = cur.lastrowid
        except Exception:
            db.close()
            return apology("username already exists")
        db.close()
        return redirect("/")
    return render_template("register.html")

@app.route("/login", methods=["GET", "POST"])
def login():
    session.clear()
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")  
        db = get_db()
        user = db.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()
        db.close()
        if not user or not check_password_hash(user["hash"], password):
            return apology("invalid username or password", 403)
        session["user_id"] = user["id"]
        return redirect("/")
    return render_template("login.html")

@app.route("/logout")
def logout():
    session.clear()
    return redirect("/login")

@app.route("/create", methods=["GET", "POST"])
@login_required
def create():
    if request.method == "POST":
        topic = request.form.get("topic", "").strip().title()
        title = request.form.get("title", "").strip()
        original = request.form.get("original_text", "").strip()
        style = request.form.get("style", "simple")
        if not topic or not title or not original:
            return apology("please fill in topic, title, and notes")

        simplified = simplify_text(original, style)
        auto_cards = generate_flashcards(original)
        db = get_db()
        cur = db.execute(
            "INSERT INTO notes (user_id, topic, title, original_text, simplified_text, style_used) VALUES (?, ?, ?, ?, ?, ?)",
            (session["user_id"], topic, title, original, simplified, style),
        )
        note_id = cur.lastrowid
        for card in auto_cards:
            db.execute(
                "INSERT INTO flashcards (user_id, note_id, topic, front, back) VALUES (?, ?, ?, ?, ?)",
                (session["user_id"], note_id, topic, card["front"], card["back"]),
            )
        db.commit()
        db.close()
        flash(f"Notes simplified and {len(auto_cards)} flashcards generated!")
        return redirect(f"/note/{note_id}")
    return render_template("create.html")


@app.route("/note/<int:note_id>")
@login_required
def view_note(note_id):
    db = get_db()
    note = db.execute("SELECT * FROM notes WHERE id = ? AND user_id = ?", (note_id, session["user_id"])).fetchone()
    if not note:
        db.close()
        return apology("note not found", 400)
    cards = db.execute("SELECT * FROM flashcards WHERE note_id = ? AND user_id = ?", (note_id, session["user_id"])).fetchall()
    db.close()
    return render_template("note.html", note=note, cards=cards)


@app.route("/flashcards", methods=["GET", "POST"])
@login_required
def flashcards():
    db = get_db()
    uid = session["user_id"]
    if request.method == "POST":
        action = request.form.get("action")
        if action == "add":
            topic = request.form.get("topic", "").strip().title()
            front = request.form.get("front", "").strip()
            back = request.form.get("back", "").strip()
            if topic and front and back:
                db.execute("INSERT INTO flashcards (user_id, topic, front, back) VALUES (?, ?, ?, ?)", (uid, topic, front, back))
                db.commit()
                flash("Custom flashcard added!")

        elif action == "toggle_master":
            card_id = request.form.get("card_id")
            db.execute("UPDATE flashcards SET mastered = 1 - mastered WHERE id = ? AND user_id = ?", (card_id, uid))
            db.commit()

        elif action == "delete":
            card_id = request.form.get("card_id")
            db.execute("DELETE FROM flashcards WHERE id = ? AND user_id = ?", (card_id, uid))
            db.commit()

        db.close()
        return redirect("/flashcards")

    selected_topic = request.args.get("topic", "All")
    topics = [r["topic"] for r in db.execute("SELECT DISTINCT topic FROM flashcards WHERE user_id = ? ORDER BY topic", (uid,)).fetchall()]
    if selected_topic != "All":
        cards = db.execute("SELECT * FROM flashcards WHERE user_id = ? AND topic = ? ORDER BY id DESC", (uid, selected_topic)).fetchall()
    else:
        cards = db.execute("SELECT * FROM flashcards WHERE user_id = ? ORDER BY id DESC", (uid,)).fetchall()
    db.close()
    return render_template("flashcards.html", cards=cards, topics=topics, selected_topic=selected_topic)



@app.route("/quiz", methods=["GET", "POST"])
@login_required
def quiz():
    db = get_db()
    uid = session["user_id"]
    topics = [r["topic"] for r in db.execute("SELECT DISTINCT topic FROM flashcards WHERE user_id = ? ORDER BY topic", (uid,)).fetchall()]

    if request.method == "POST":
        if request.form.get("stage") == "grade":
            topic = request.form.get("topic", "All")
            total = int(request.form.get("total", 0))
            score = 0
            review = []
            for i in range(total):
                q_text = request.form.get(f"q_{i}")
                correct = request.form.get(f"correct_{i}")
                chosen = request.form.get(f"ans_{i}", "")
                is_right = chosen == correct
                if is_right:
                    score += 1
                review.append({"question": q_text, "chosen": chosen, "correct": correct, "is_right": is_right})

            db.execute("INSERT INTO quiz_results (user_id, topic, score, total) VALUES (?, ?, ?, ?)", (uid, topic, score, total))
            db.commit()
            db.close()
            return render_template("quiz.html", mode="results", score=score, total=total, review=review, topic=topic, topics=topics)

        topic = request.form.get("topic", "All")
        all_cards = db.execute("SELECT * FROM flashcards WHERE user_id = ?", (uid,)).fetchall()
        pool = [c for c in all_cards if topic == "All" or c["topic"] == topic]
        db.close()
        if len(pool) < 2:
            flash("Add at least 2 flashcards in this topic to start a practice quiz!")
            return redirect("/flashcards")

        selected = random.sample(pool, min(5, len(pool)))
        all_backs = list({c["back"] for c in all_cards})
        questions = []
        for card in selected:
            wrong = [b for b in all_backs if b != card["back"]]
            distractors = random.sample(wrong, min(3, len(wrong)))
            options = distractors + [card["back"]]
            random.shuffle(options)
            questions.append({"front": card["front"], "correct": card["back"], "options": options})
        return render_template("quiz.html", mode="take", questions=questions, topic=topic, topics=topics)

    db.close()
    return render_template("quiz.html", mode="select", topics=topics)


@app.route("/planner", methods=["GET", "POST"])
@login_required
def planner():
    db = get_db()
    uid = session["user_id"]
    if request.method == "POST":
        action = request.form.get("action")
        if action == "add":
            topic = request.form.get("topic", "").strip().title()
            task = request.form.get("task", "").strip()
            due_date = request.form.get("due_date", "")
            if topic and task and due_date:
                db.execute("INSERT INTO study_tasks (user_id, topic, task, due_date) VALUES (?, ?, ?, ?)", (uid, topic, task, due_date))
                db.commit()
        elif action == "toggle":
            tid = request.form.get("task_id")
            db.execute("UPDATE study_tasks SET completed = 1 - completed WHERE id = ? AND user_id = ?", (tid, uid))
            db.commit()
        elif action == "delete":
            tid = request.form.get("task_id")
            db.execute("DELETE FROM study_tasks WHERE id = ? AND user_id = ?", (tid, uid))
            db.commit()

        db.close()
        return redirect("/planner")

    rows = db.execute("SELECT * FROM study_tasks WHERE user_id = ? ORDER BY completed ASC, due_date ASC", (uid,)).fetchall()
    db.close()
    today = datetime.now().date()
    tasks = []
    for r in rows:
        item = dict(r)
        try:
            days_left = (datetime.strptime(r["due_date"], "%Y-%m-%d").date() - today).days
        except ValueError:
            days_left = 0
        item["days_left"] = days_left
        tasks.append(item)

    return render_template("planner.html", tasks=tasks)


@app.route("/settings", methods=["GET", "POST"])
@login_required
def settings():
    db = get_db()
    uid = session["user_id"]
    if request.method == "POST":
        theme = request.form.get("theme", "light")
        preferred_style = request.form.get("preferred_style", "simple")
        db.execute("UPDATE users SET theme = ?, preferred_style = ? WHERE id = ?", (theme, preferred_style, uid))
        db.commit()
        db.close()
        flash("Settings saved!")
        return redirect("/settings")

    user = db.execute("SELECT * FROM users WHERE id = ?", (uid,)).fetchone()
    db.close()

    return render_template("settings.html", user=user)


if __name__ == "__main__":
    app.run(debug=True)