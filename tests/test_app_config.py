import json
from pathlib import Path
from app_config import AppConfig


def test_default_base_dir_is_none_when_no_config(tmp_path):
    cfg = AppConfig(config_path=tmp_path / "config.json")
    assert cfg.base_dir is None


def test_save_and_reload_base_dir(tmp_path):
    cfg_path = tmp_path / "config.json"
    cfg = AppConfig(config_path=cfg_path)
    cfg.base_dir = Path("/some/music/folder")
    cfg.save()
    cfg2 = AppConfig(config_path=cfg_path)
    assert cfg2.base_dir == Path("/some/music/folder")


def test_config_file_is_valid_json(tmp_path):
    cfg_path = tmp_path / "config.json"
    cfg = AppConfig(config_path=cfg_path)
    cfg.base_dir = Path("/music")
    cfg.save()
    data = json.loads(cfg_path.read_text())
    assert data["base_dir"] == "/music"


def test_handles_missing_key_gracefully(tmp_path):
    cfg_path = tmp_path / "config.json"
    cfg_path.write_text("{}")
    cfg = AppConfig(config_path=cfg_path)
    assert cfg.base_dir is None


def test_clear_comments_defaults_to_false(tmp_path):
    cfg = AppConfig(config_path=tmp_path / "config.json")
    assert cfg.clear_comments is False


def test_clear_comments_persists(tmp_path):
    cfg_path = tmp_path / "config.json"
    cfg = AppConfig(config_path=cfg_path)
    cfg.clear_comments = True
    cfg.save()
    cfg2 = AppConfig(config_path=cfg_path)
    assert cfg2.clear_comments is True
