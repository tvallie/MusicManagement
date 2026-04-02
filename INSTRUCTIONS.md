# Music Reorganizer – How to Run

## Launching the app

After building (see below), the app is at `dist/Music Reorganizer.app`.

Double-click it in Finder. Or drag it to your Applications folder.

**Workflow:**
1. Click **Browse…** and pick your music folder (remembered across sessions).
2. Click **Preview (dry run)** — output streams into the log; nothing is moved.
3. Review the log. If it looks right, click **Run for Real**.

---

## Building the app

```bash
cd /Users/todd/CodingProjects/MusicManagement
bash build_app.sh
```

Run this once (or again after any code changes). Takes ~30 seconds.
The result is `dist/Music Reorganizer.app` — self-contained, no venv needed to run it.

---

## First-time setup (one time only)

```bash
cd /Users/todd/CodingProjects/MusicManagement
python3.14 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
bash build_app.sh
```

---

## Giving the app to someone else

You need a **Developer ID Application** certificate (different from Apple Development).
Get one at developer.apple.com → Certificates → Developer ID Application.
Once installed, `build_app.sh` will automatically use it for signing.
After signing, you also need to **notarize** for the app to run on other Macs without a security warning.

For now (your own machine only), the Apple Development certificate is sufficient.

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
