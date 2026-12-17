# StudyWise AI

**Your studies, organised intelligently.**

StudyWise AI is a Flask study organiser that turns lecture notes and study discussions into a short summary and a structured list of action items. Tasks from different notes are stored together so they can be reviewed, edited, prioritised and marked as complete.

## Features

- Paste lecture notes, meeting notes or study discussions.
- Generate a concise summary using the Groq API.
- Extract clear action items with owner, due date and priority when the source supports them.
- Keep tasks from different notes in one task list.
- Add, edit, filter, complete and delete tasks.
- View pending tasks in a simple study-planner page.
- Save note history in a local SQLite database.
- Responsive white-and-blue interface.

## Technology

- Python and Flask
- HTML, CSS and JavaScript
- SQLite
- Groq API
- python-dotenv

## Requirements

- Python 3.10 or newer
- Internet connection for Groq-powered analysis
- A Groq API key for AI analysis

## Run locally

### 1. Download and open the project

Open the `StudyWise-AI` folder in Visual Studio Code.

### 2. Create a virtual environment

Windows:

```powershell
py -3.13 -m venv venv
```

### 3. Activate it

```powershell
venv\\Scripts\\activate
```

If PowerShell blocks activation, use Command Prompt or run:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\\venv\\Scripts\\Activate.ps1
```

### 4. Install packages

```powershell
python -m pip install -r requirements.txt
```

### 5. Configure the API key

Copy `.env.example` and rename the copy to `.env`. Add your Groq API key:

```env
GROQ_API_KEY=your_actual_key_here
GROQ_MODEL=llama-3.3-70b-versatile
FLASK_SECRET_KEY=use-a-long-random-secret
```

Never commit `.env` or share your API key. The `.gitignore` file excludes it.

Without a key, the app runs in clearly labelled demo mode. Demo mode uses simple keyword matching and is not AI; use a Groq key for the actual AI assessment.

### 6. Start the application

```powershell
python app.py
```

Open this address in your browser:

```text
http://127.0.0.1:5000
```

The SQLite database is created automatically at `instance/studywise.db`.

## Sample notes

Three sample note files are available in the `samples/` folder. Copy their contents into the AI Notes Analyzer to test different situations.

## Design decisions

- **Flask:** keeps the application small and straightforward to run.
- **SQLite:** stores notes and tasks locally without requiring a separate database server.
- **Separate notes and tasks tables:** tasks from multiple notes can be shown in one place.
- **Editable AI output:** AI extraction can be imperfect, so users can correct tasks.
- **Conservative extraction:** owners and dates are left blank when the source does not clearly provide them. The app does not guess missing details.
- **Demo mode:** makes it possible to explore the interface without an API key, while clearly distinguishing rule-based output from AI output.

## How AI is used

When `GROQ_API_KEY` is configured, the app sends the pasted note text to a Groq-hosted language model. The prompt asks for a short summary and a JSON list of explicit action items. It instructs the model not to invent owners or dates. The server validates the returned JSON before saving it.

The original notes and generated summary are saved in SQLite. Extracted tasks are saved in the shared task list and linked to the note that produced them.

## One possible AI error and how it is handled

An AI model might incorrectly interpret a sentence as a task or return a date that is not valid. The prompt asks the model to extract only clear actions and only use complete dates explicitly stated in the notes. The application also validates the returned JSON and date format. Users can edit or delete an incorrect task. These checks reduce errors but do not guarantee perfect extraction, so users should review the results.

## Future improvements

- Add user accounts and private workspaces.
- Support uploaded PDF and Word notes.
- Add calendar integration and recurring study sessions.
- Improve date interpretation with a user-selected reference date.
- Add subject-based progress charts and reminders.
- Add automated tests for note extraction and task management.

## Sample test checklist

- [ ] Analyse notes that contain two clear tasks.
- [ ] Analyse notes that contain no action items.
- [ ] Check that an unspecified owner remains “Not specified”.
- [ ] Check that an unspecified due date remains “Not specified”.
- [ ] Analyse a second note and confirm tasks from both notes appear under My Tasks.
- [ ] Edit a task and save the changes.
- [ ] Mark a task as done and then pending again.
- [ ] Filter tasks by status and priority.
- [ ] Delete a task.
- [ ] Restart the app and confirm notes and tasks remain saved.

## Deployment notes

For a simple Render deployment:

- Build command: `pip install -r requirements.txt`
- Start command: `gunicorn app:app`
- Add `GROQ_API_KEY`, `GROQ_MODEL` and `FLASK_SECRET_KEY` as environment variables in Render.
- Use a persistent disk for the SQLite database and set `DATABASE_PATH` to a file on that disk. Without persistent storage, local database data may be lost when the service restarts or redeploys.

## Project status

This is a portfolio mini-project. Review AI-generated results before using them for real deadlines or academic decisions.
