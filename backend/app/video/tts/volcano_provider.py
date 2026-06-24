from pathlib import Path
from app.video.tts import TTSProvider


class VolcanoTTSProvider(TTSProvider):
    """火山引擎 TTS 实现（正式版方案）"""

    def __init__(self, app_id: str, access_token: str):
        self._app_id = app_id
        self._access_token = access_token
        # self._client = volcengine.Client(app_id, access_token)

    async def generate(self, text: str, output_path: Path) -> Path:
        # result = await self._client.synthesis(text)
        # output_path.write_bytes(result.audio_data)
        # return output_path
        raise NotImplementedError("Volcano TTS requires volcengine SDK and API keys")

    def supported_languages(self) -> list[str]:
        return ["zh-CN"]

    def estimate_cost(self, text: str) -> float:
        # 火山引擎按字符计费（示例费率）
        return len(text) * 0.0001
