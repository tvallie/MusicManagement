import pytest
from pathlib import Path
from reorganize_music import reorganize
import struct
from mutagen.flac import FLAC as MutagenFLAC


def _write_minimal_flac(path: Path) -> None:
    """Write a minimal valid FLAC file to disk (no audio frames, just STREAMINFO)."""
    marker = b"fLaC"
    block_header = bytes([0x80, 0x00, 0x00, 0x22])  # last block, type 0, length 34
    block_data = struct.pack(">HH", 4096, 4096)  # min/max blocksize
    block_data += b"\x00\x00\x00\x00\x00\x00"   # min/max framesize
    val = (44100 << 44) | (15 << 36)             # 44100 Hz, mono, 16-bit, 0 samples
    block_data += struct.pack(">Q", val)
    block_data += b"\x00" * 16                   # MD5
    path.write_bytes(marker + block_header + block_data)


def make_flat_structure(tmp_path):
    folder = tmp_path / "The Cure - Disintegration"
    folder.mkdir()
    (folder / "The Cure - Disintegration - 01 Plainsong.flac").touch()
    (folder / "The Cure - Disintegration - 02 Pictures of You.flac").touch()
    (folder / "cover.jpg").touch()
    return folder


def test_dry_run_does_not_move_files(tmp_path):
    make_flat_structure(tmp_path)
    logs = []
    reorganize(tmp_path, dry_run=True, callback=logs.append)
    assert (tmp_path / "The Cure - Disintegration").exists()
    assert not (tmp_path / "The Cure" / "Disintegration").exists()


def test_dry_run_logs_expected_output(tmp_path):
    make_flat_structure(tmp_path)
    logs = []
    reorganize(tmp_path, dry_run=True, callback=logs.append)
    combined = "\n".join(logs)
    assert "The Cure" in combined
    assert "Disintegration" in combined


def test_live_run_creates_nested_structure(tmp_path):
    make_flat_structure(tmp_path)
    reorganize(tmp_path, dry_run=False, callback=lambda _: None)
    dest = tmp_path / "Cure, The" / "Disintegration"
    assert dest.exists()
    assert (dest / "01 Plainsong.flac").exists()
    assert (dest / "02 Pictures of You.flac").exists()


def test_live_run_renames_cover(tmp_path):
    make_flat_structure(tmp_path)
    reorganize(tmp_path, dry_run=False, callback=lambda _: None)
    assert (tmp_path / "Cure, The" / "Disintegration" / "folder.jpg").exists()


def test_live_run_archives_original_folder(tmp_path):
    make_flat_structure(tmp_path)
    reorganize(tmp_path, dry_run=False, callback=lambda _: None)
    assert (tmp_path / "_archive" / "The Cure - Disintegration").exists()
    assert not (tmp_path / "The Cure - Disintegration").exists()


def test_skips_folder_without_separator(tmp_path):
    (tmp_path / "NoSeparatorHere").mkdir()
    logs = []
    reorganize(tmp_path, dry_run=False, callback=logs.append)
    combined = "\n".join(logs)
    assert "skipping" in combined.lower() or "skip" in combined.lower()


def test_skips_already_processed_destination(tmp_path):
    make_flat_structure(tmp_path)
    dest = tmp_path / "The Cure" / "Disintegration"
    dest.mkdir(parents=True)
    logs = []
    reorganize(tmp_path, dry_run=False, callback=logs.append)
    combined = "\n".join(logs)
    assert "skip" in combined.lower() or "exist" in combined.lower()


def test_archive_collision_creates_numbered_copy(tmp_path):
    """If _archive/Artist - Album already exists, archive to _archive/Artist - Album_1 instead of erroring."""
    make_flat_structure(tmp_path)
    # Pre-populate the archive so a collision exists
    archive_slot = tmp_path / "_archive" / "The Cure - Disintegration"
    archive_slot.mkdir(parents=True)
    logs = []
    reorganize(tmp_path, dry_run=False, callback=logs.append)
    assert (tmp_path / "_archive" / "The Cure - Disintegration_1").exists()
    assert not (tmp_path / "The Cure - Disintegration").exists()


def test_archive_collision_increments_further(tmp_path):
    """If _1 also exists, use _2."""
    make_flat_structure(tmp_path)
    archive = tmp_path / "_archive"
    (archive / "The Cure - Disintegration").mkdir(parents=True)
    (archive / "The Cure - Disintegration_1").mkdir()
    reorganize(tmp_path, dry_run=False, callback=lambda _: None)
    assert (tmp_path / "_archive" / "The Cure - Disintegration_2").exists()


def test_the_prefix_moves_to_end_of_folder_name(tmp_path):
    """'The Cure - Disintegration' should create 'Cure, The/Disintegration/'."""
    make_flat_structure(tmp_path)
    reorganize(tmp_path, dry_run=False, callback=lambda _: None)
    assert (tmp_path / "Cure, The" / "Disintegration").exists()
    assert not (tmp_path / "The Cure" / "Disintegration").exists()


def test_the_prefix_files_copied_correctly(tmp_path):
    """Files inside a 'The ...' band folder land in the renamed folder."""
    make_flat_structure(tmp_path)
    reorganize(tmp_path, dry_run=False, callback=lambda _: None)
    assert (tmp_path / "Cure, The" / "Disintegration" / "01 Plainsong.flac").exists()


def test_band_without_the_prefix_unchanged(tmp_path):
    """'Pearl Jam - Ten' should still create 'Pearl Jam/Ten/'."""
    folder = tmp_path / "Pearl Jam - Ten"
    folder.mkdir()
    (folder / "Pearl Jam - Ten - 01 Once.flac").touch()
    reorganize(tmp_path, dry_run=False, callback=lambda _: None)
    assert (tmp_path / "Pearl Jam" / "Ten").exists()


def test_there_prefix_not_treated_as_the(tmp_path):
    """'There Will Be Blood - OST' should not be renamed (only 'The ' prefix qualifies)."""
    folder = tmp_path / "There Will Be Blood - OST"
    folder.mkdir()
    reorganize(tmp_path, dry_run=False, callback=lambda _: None)
    assert (tmp_path / "There Will Be Blood" / "OST").exists()


def test_skips_reserved_dirs(tmp_path):
    (tmp_path / "_archive").mkdir()
    (tmp_path / "py").mkdir()
    (tmp_path / "requirements").mkdir()
    logs = []
    reorganize(tmp_path, dry_run=False, callback=logs.append)
    combined = "\n".join(logs)
    assert "_archive" not in combined


def make_flac_with_comment(path: Path, comment: str = "unwanted") -> None:
    """Create a minimal FLAC file with a COMMENT tag for testing."""
    _write_minimal_flac(path)
    f = MutagenFLAC(str(path))
    f["COMMENT"] = [comment]
    f.save()


def test_clear_comments_removes_comment_from_flac(tmp_path):
    folder = tmp_path / "Pearl Jam - Ten"
    folder.mkdir()
    make_flac_with_comment(folder / "Pearl Jam - Ten - 01 Once.flac")
    reorganize(tmp_path, dry_run=False, clear_comments=True, callback=lambda _: None)
    dest = tmp_path / "Pearl Jam" / "Ten" / "01 Once.flac"
    tags = MutagenFLAC(str(dest))
    assert "COMMENT" not in tags


def test_clear_comments_false_preserves_comment(tmp_path):
    folder = tmp_path / "Pearl Jam - Ten"
    folder.mkdir()
    make_flac_with_comment(folder / "Pearl Jam - Ten - 01 Once.flac", comment="keep me")
    reorganize(tmp_path, dry_run=False, clear_comments=False, callback=lambda _: None)
    dest = tmp_path / "Pearl Jam" / "Ten" / "01 Once.flac"
    tags = MutagenFLAC(str(dest))
    assert tags.get("COMMENT") == ["keep me"]


def test_dry_run_clear_comments_logs_but_does_not_modify_file(tmp_path):
    folder = tmp_path / "Pearl Jam - Ten"
    folder.mkdir()
    make_flac_with_comment(folder / "Pearl Jam - Ten - 01 Once.flac")
    logs = []
    reorganize(tmp_path, dry_run=True, clear_comments=True, callback=logs.append)
    assert "clear comment" in "\n".join(logs).lower()
    # Original file must be untouched
    orig = folder / "Pearl Jam - Ten - 01 Once.flac"
    assert "COMMENT" in MutagenFLAC(str(orig))


def test_clear_comments_no_error_when_no_comment_tag(tmp_path):
    folder = tmp_path / "Pearl Jam - Ten"
    folder.mkdir()
    _write_minimal_flac(folder / "Pearl Jam - Ten - 01 Once.flac")
    # Must complete without raising
    reorganize(tmp_path, dry_run=False, clear_comments=True, callback=lambda _: None)
    dest = tmp_path / "Pearl Jam" / "Ten" / "01 Once.flac"
    assert dest.exists()


def test_clear_comments_logs_warning_on_unreadable_file(tmp_path):
    folder = tmp_path / "Pearl Jam - Ten"
    folder.mkdir()
    # Empty file — mutagen will fail to parse it
    (folder / "Pearl Jam - Ten - 01 Once.flac").write_bytes(b"not audio")
    logs = []
    reorganize(tmp_path, dry_run=False, clear_comments=True, callback=logs.append)
    combined = "\n".join(logs)
    assert "warning" in combined.lower()
