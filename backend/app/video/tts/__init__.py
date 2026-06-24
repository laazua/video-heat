from abc import ABC, abstractmethod
from pathlib import Path


class TTSProvider(ABC):
    """TTS 引擎统一抽象接口"""

    @abstractmethod
    async def generate(self, text: str, output_path: Path) -> Path:
        """将文本合成为音频文件，返回音频文件路径"""
        ...

    @abstractmethod
    def supported_languages(self) -> list[str]:
        """返回支持的语言列表"""
        ...

    def estimate_cost(self, text: str) -> float:
        """估算该文本的TTS费用（默认0，正式版实现）"""
        return 0.0


def create_tts_provider(config: dict) -> TTSProvider:
    """TTS 提供者工厂"""
    provider_name = config.get("tts_provider", "edge")
    if provider_name == "edge":
        from app.video.tts.edge_provider import EdgeTTSProvider
        voice = config.get("edge_voice", "zh-CN-XiaoxiaoNeural")
        return EdgeTTSProvider(voice=voice)
    elif provider_name == "volcano":
        from app.video.tts.volcano_provider import VolcanoTTSProvider
        return VolcanoTTSProvider(
            app_id=config["volcano_app_id"],
            access_token=config["volcano_access_token"],
        )
    raise ValueError(f"Unknown TTS provider: {provider_name}")
