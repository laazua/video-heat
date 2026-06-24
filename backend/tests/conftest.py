from pathlib import Path
import pytest


@pytest.fixture
def sample_script() -> str:
    """一段模拟的热点脚本"""
    return (
        "今日AI圈有大新闻。"
        "OpenAI发布了新一代模型。"
        "性能较上一代提升了三倍。"
        "业界对此反应热烈。"
    )


@pytest.fixture
def output_dir(tmp_path: Path) -> Path:
    """临时输出目录"""
    d = tmp_path / "output"
    d.mkdir(parents=True, exist_ok=True)
    return d
