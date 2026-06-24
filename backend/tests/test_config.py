from app.config import settings


def test_default_values():
    """验证默认配置值"""
    assert settings.api_token == "video-heat-default-token"
    assert settings.video_output_dir == "./output"
    assert settings.db_path == "./data/db.json"
    assert settings.tts_provider == "edge"


def test_env_prefix():
    """验证环境变量前缀为 VH_"""
    assert settings.model_config.get("env_prefix") == "VH_"
