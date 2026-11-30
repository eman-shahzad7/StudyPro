# StudyPro

**Live demo:** [Open StudyPro](https://emanshahzad.pythonanywhere.com)

A web app that turns hard textbook language into plain English and helps students remember what they read through flashcards, quizzes and a study planner.

## Why I built this

Textbooks and class notes are full of long, complicated English words and giant paragraphs that feel overwhelming, especially when English is not your first language. Even after reading a page two or three times, it is easy to forget the main points before a test.

StudyPro solves both problems at once: it makes hard text easier to understand, and it helps students remember it through active practice. Instead of reading the same notes again and again, students get plain-English versions of their notes plus flashcards, self-tests and quizzes made from them.

## Tech stack

Python, Flask, SQLite, HTML, CSS, Bootstrap 5 and JavaScript.

## How it works

Each student creates an account. All notes, flashcards, quiz scores and tasks stay private to that user in the database.

- **Dashboard (`/`)**: Shows total saved notes, flashcard mastery with a progress bar, upcoming tasks and recent quiz scores.
- **Note Simplifier (`/create` and `/note/<id>`)**: Paste hard text from a book or class, pick a topic and choose one of three styles.
  - *Super Simple* swaps hard words for easy ones and splits long sentences.
  - *Everyday Casual English* keeps a natural flow with simpler words.
  - *Cheat-Sheet* pulls out the key sentences into a short list.

  On the note page, the easy version sits next to the original text. **Self-Test: Hide Key Words** blurs long words so you can click them to check your memory.
- **3D Flashcards (`/flashcards`)**: Flashcards are made automatically whenever a note is simplified. You can also add custom cards, filter by topic and flip any card in 3D. Mark cards as mastered once you know them.
- **Practice Quiz (`/quiz`)**: Take a multiple-choice quiz on all topics or one subject. Questions are built from your flashcards, with answers from other cards mixed in as wrong options. The quiz is graded instantly, shows right and wrong answers and saves your score.
- **Study Planner (`/planner`)**: Add study goals with due dates. The planner counts the days left and lets you mark tasks as done.
- **Settings (`/settings`)**: Switch between Light and Dark mode and save a default simplifying style.

## Project files

- `app.py`: The main Flask file with accounts, sessions, routes, quizzes and database queries.
- `simplifier.py`: Loads the word list, swaps hard words for easy ones, shortens sentences and makes starter flashcards.
- `simple_words.json`: Maps 400 hard academic words to simple everyday words.
- `init_db.py` and `studypro.db`: Create and store the SQLite database, which has five tables: `users`, `notes`, `flashcards`, `quiz_results` and `study_tasks`.
- `helpers.py`: Contains `@login_required` to protect pages and `apology()` for error messages.
- `templates/`: Eleven HTML templates (`apology`, `create`, `flashcards`, `index`, `layout`, `login`, `note`, `planner`, `quiz`, `register` and `settings`).
- `static/styles.css`: Custom styles for Dark Mode, 3D card flips and blurred self-test words.
- `requirements.txt`: Lists `flask` and `werkzeug`.

## Running it locally

```
pip install -r requirements.txt
python init_db.py
flask run
```

Run these from the project folder, since the database and word list are loaded with relative paths. Then open the address Flask prints in your terminal.

## Design choices and what I learned

I built an offline word engine in `simplifier.py` and `simple_words.json` instead of using a paid AI API. This keeps StudyPro free, fast and easy to run without API keys. I used SQLite with separate tables linked by `user_id`, so each student's data is private.

Testing every page taught me how to debug real issues. For example, I added `note_id` to the `flashcards` table so cards link back to the notes they came from, and I fixed template loops and SQL queries until every feature worked smoothly.

## Possible next steps

- Smarter sentence splitting and a larger word list
- Spaced repetition for flashcards
- Export notes and flashcards as PDF