import pytest
from pathlib import Path
from unittest.mock import AsyncMock, patch, MagicMock
from app.video.subtitle import SubtitleSegment
from app.video.media_fetcher import MediaFetcher, MediaAsset


class TestMediaFetcher:
    """测试 MediaFetcher"""

    @pytest.mark.asyncio
    async def test_fetch_with_template_fallback(self, tmp_path: Path):
        """验证当 Unsplash 无匹配时，走模板兜底"""
        cache_dir = tmp_path / "cache"
        cache_dir.mkdir()

        fetcher = MediaFetcher(cache_dir=cache_dir)

        segments = [
            SubtitleSegment(index=0, text="今日AI圈有大新闻。", duration=2.0),
        ]

        # 模拟模板目录存在，但无真实模板文件时，应创建 placeholder
        with patch.object(fetcher, "_search_unsplash", AsyncMock(return_value=None)):
            assets = await fetcher.fetch(segments)

        assert len(assets) == 1
        assert assets[0].segment_index == 0
        assert assets[0].source == "template"
        # 验证模板文件被创建
        assert assets[0].image_path.exists()

    @pytest.mark.asyncio
    async def test_fetch_multiple_segments(self, tmp_path: Path):
        """验证多段字幕都获取到素材"""
        cache_dir = tmp_path / "cache"
        cache_dir.mkdir()

        fetcher = MediaFetcher(cache_dir=cache_dir)

        segments = [
            SubtitleSegment(index=0, text="第一段。", duration=1.0),
            SubtitleSegment(index=1, text="第二段。", duration=1.0),
        ]

        with patch.object(fetcher, "_search_unsplash", AsyncMock(return_value=None)):
            assets = await fetcher.fetch(segments)

        assert len(assets) == 2
        assert {a.segment_index for a in assets} == {0, 1}

    @pytest.mark.asyncio
    async def test_fetch_unsplash_success(self, tmp_path: Path, monkeypatch):
        """验证 Unsplash API 返回时下载图片"""
        cache_dir = tmp_path / "cache"
        cache_dir.mkdir()

        # Mock httpx 响应
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.content = b"fake_image_bytes"

        mock_client = AsyncMock()
        mock_client.__aenter__.return_value = mock_client
        mock_client.get.return_value = mock_response

        # Mock jieba 分词
        monkeypatch.setattr("jieba.lcut", lambda x: ["AI", "科技"])

        fetcher = MediaFetcher(cache_dir=cache_dir, unsplash_key="test_key")

        segments = [
            SubtitleSegment(index=0, text="AI科技新突破。", duration=2.0),
        ]

        with patch("httpx.AsyncClient", return_value=mock_client):
            # Mock _search_unsplash 直接返回一个图片 URL
            original_search = fetcher._search_unsplash
            async def mock_search(keywords):
                # 模拟 Unsplash 搜索成功，返回图片 URL
                search_mock = MagicMock()
                search_mock.status_code = 200
                search_data = {
                    "results": [
                        {
                            "urls": {"regular": "https://images.unsplash.com/photo-test"},
                            "id": "test123",
                        }
                    ]
                }
                search_mock.json = MagicMock(return_value=search_data)
                search_mock.raise_for_status = MagicMock()
                return search_mock

            fetcher._search_unsplash = mock_search

            assets = await fetcher.fetch(segments)

        assert len(assets) == 1
        assert assets[0].source == "unsplash"
        assert assets[0].image_path.exists()

    def test_media_asset_dataclass(self):
        """验证 MediaAsset dataclass"""
        asset = MediaAsset(
            segment_index=0,
            image_path=Path("/tmp/test.jpg"),
            source="template",
        )
        assert asset.segment_index == 0
        assert str(asset.image_path) == "/tmp/test.jpg"
        assert asset.source == "template"
