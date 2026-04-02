"""
reorganize_music.py

Core reorganization logic. No sys.argv, no hardcoded paths.

CLI usage:
    python3 reorganize_music.py /path/to/music [--dry-run]

GUI/programmatic usage:
    from reorganize_music import reorganize
    reorganize(Path("/path/to/music"), dry_run=True, callback=print)
"""

import shutil
import mutagen
import mutagen.mp4
from pathlib import Path
from typing import Callable

SKIP_DIRS  = {"_archive", "requirements", "py"}
AUDIO_EXTS = {".flac", ".mp3", ".aiff", ".m4a", ".wav"}


def _clear_comment(path: Path, callback: Callable[[str], None]) -> None:
    """Remove comment tag from an audio file. Logs a warning on failure."""
    try:
        audio = mutagen.File(str(path))
        if audio is None:
            callback(f"  warning: could not read tags from {path.name}")
            return
        changed = False
        if audio.tags:
            if isinstance(audio.tags, mutagen.mp4.MP4Tags):
                # MP4 (M4A)
                if "©cmt" in audio.tags:
                    del audio.tags["©cmt"]
                    changed = True
            elif hasattr(audio.tags, "delall"):
                # ID3 (MP3, AIFF, WAV)
                if audio.tags.getall("COMM"):
                    audio.tags.delall("COMM")
                    changed = True
            else:
                # Vorbis Comment (FLAC, OGG)
                for key in list(audio.tags.keys()):
                    if key.upper() == "COMMENT":
                        del audio.tags[key]
                        changed = True
        if changed:
            audio.save()
    except Exception as exc:
        callback(f"  warning: could not clear comment from {path.name}: {exc}")


def reorganize(base_dir: Path, dry_run: bool, callback: Callable[[str], None], clear_comments: bool = False) -> None:
    archive_dir = base_dir / "_archive"
    prefix_tag = "[dry-run] " if dry_run else ""

    if not dry_run:
        archive_dir.mkdir(exist_ok=True)

    folders = sorted(
        f for f in base_dir.iterdir()
        if f.is_dir() and f.name not in SKIP_DIRS
    )

    if not folders:
        callback("No folders found to process.")
        return

    for folder in folders:
        parts = folder.name.split(" - ", 1)
        if len(parts) != 2:
            callback(f"Skipping (no ' - ' separator): {folder.name}")
            continue

        band_name, album_name = parts
        if band_name.startswith("The "):
            band_name = band_name[4:] + ", The"
        dest_dir    = base_dir / band_name / album_name
        archive_dst = archive_dir / folder.name

        if dest_dir.exists():
            callback(f"Already exists, skipping: {band_name} / {album_name}")
            continue

        callback(f"{prefix_tag}Processing: {folder.name}")
        callback(f"{prefix_tag}  -> {band_name} / {album_name}")

        if not dry_run:
            dest_dir.mkdir(parents=True, exist_ok=True)

        name_prefix = folder.name + " - "

        for f in sorted(folder.iterdir()):
            if f.stem.lower() == "cover" and f.suffix.lower() in {".jpg", ".jpeg", ".png"}:
                callback(f"{prefix_tag}  copy  {f.name}  ->  folder.jpg")
                if not dry_run:
                    shutil.copy2(f, dest_dir / "folder.jpg")
            elif f.suffix.lower() in AUDIO_EXTS:
                new_name = f.name[len(name_prefix):] if f.name.startswith(name_prefix) else f.name
                callback(f"{prefix_tag}  copy  {f.name}")
                callback(f"{prefix_tag}     ->  {new_name}")
                if not dry_run:
                    shutil.copy2(f, dest_dir / new_name)
                    if clear_comments:
                        _clear_comment(dest_dir / new_name, callback)
                elif clear_comments:
                    callback(f"{prefix_tag}  clear comment: {new_name}")
            else:
                callback(f"{prefix_tag}  skip  {f.name}")

        if not dry_run and archive_dst.exists():
            n = 1
            while (archive_dir / f"{folder.name}_{n}").exists():
                n += 1
            archive_dst = archive_dir / f"{folder.name}_{n}"

        callback(f"{prefix_tag}  archive -> _archive/{archive_dst.name}")
        if not dry_run:
            shutil.move(str(folder), str(archive_dst))

        callback(f"Done: {band_name} / {album_name}")

    callback("\nDry run complete - no files were changed." if dry_run else "\nDone.")


if __name__ == "__main__":
    import argparse
    from pathlib import Path as _Path
    parser = argparse.ArgumentParser()
    parser.add_argument("base_dir", nargs="?", default=".")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    reorganize(_Path(args.base_dir), dry_run=args.dry_run, callback=print)
