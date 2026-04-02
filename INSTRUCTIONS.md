# Music Reorganizer – How to Run

## Launching the app

Double-click **MusicReorganizer.app** in Finder (it's in the project folder).

The window will open — no terminal needed.

**Workflow:**
1. Click **Browse…** and pick your music folder (remembered across sessions).
2. Click **Preview (dry run)** — output streams into the log; nothing is moved.
3. Review the log. If it looks right, click **Run for Real**.

---

## If you move the project

The `.app` bundle has the project path baked in. After moving, rebuild it:

```bash
cd /path/to/MusicManagement
bash build_app.sh
```

---

## First-time setup (one time only)

```bash
cd /Users/todd/CodingProjects/MusicManagement
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
bash build_app.sh
```

---

## Run tests

```bash
source .venv/bin/activate
pytest tests/ -v
```

---

## What it does

Takes a flat folder of albums named `Artist - Album` and reorganises them into `Artist/Album/`:

```
Before:
  The Cure - Disintegration/
    The Cure - Disintegration - 01 Plainsong.flac
    cover.jpg

After:
  The Cure/
    Disintegration/
      01 Plainsong.flac
      folder.jpg
  _archive/
    The Cure - Disintegration/   ← original kept here
```

Folders that don't match the `Artist - Album` pattern are skipped.
