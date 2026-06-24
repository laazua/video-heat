from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # 认证
    api_token: str = "video-heat-default-token"

    # 路径
    video_output_dir: str = "./output"
    music_dir: str = "./music"
    cache_dir: str = "./cache"
    db_path: str = "./data/db.json"

    # 外部服务
    unsplash_key: str = ""
    tts_provider: str = "edge"

    model_config = {"env_prefix": "VH_"}


settings = Settings()
