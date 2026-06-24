from pathlib import Path
import edge_tts
from app.video.tts import TTSProvider


class EdgeTTSProvider(TTSProvider):
    """微软 Edge-TTS 实现（MVP 免费方案）"""

    def __init__(self, voice: str = "zh-CN-XiaoxiaoNeural"):
        self.__voice = voice

    async def generate(self, text: str, output_path: Path) -> Path:
        communicate = edge_tts.Communicate(text, self.__voice)
        await communicate.save(str(output_path))
        return output_path

    def supported_languages(self) -> list[str]:
        return ["zh-CN", "en-US"]
