import pytest
from pathlib import Path
from unittest.mock import patch, MagicMock
from app.video.compliance import ComplianceChecker, ComplianceResult


class TestComplianceChecker:
    """测试 ComplianceChecker"""

    @pytest.fixture
    def sample_video(self, tmp_path: Path) -> Path:
        p = tmp_path / "test.mp4"
        p.write_text("fake video data")
        return p

    def test_check_passes_for_valid_video(self, sample_video: Path):
        """验证合规视频通过检查"""
        checker = ComplianceChecker()

        with patch.object(checker, "_check_duration", return_value=True):
            with patch.object(checker, "_check_resolution", return_value=True):
                with patch.object(checker, "_check_watermark", return_value=True):
                    result = checker.check(sample_video, expected_duration=30.0)

        assert result.passed is True
        assert len(result.issues) == 0

    def test_check_duration_failure(self, sample_video: Path):
        """验证时长超标被检测"""
        checker = ComplianceChecker()

        with patch.object(checker, "_check_duration", return_value=False):
            with patch.object(checker, "_check_resolution", return_value=True):
                with patch.object(checker, "_check_watermark", return_value=True):
                    result = checker.check(sample_video, expected_duration=95.0)

        assert result.passed is False
        assert any("duration" in issue.lower() for issue in result.issues)

    def test_check_watermark_failure(self, sample_video: Path):
        """验证水印缺失被检测"""
        checker = ComplianceChecker()

        with patch.object(checker, "_check_duration", return_value=True):
            with patch.object(checker, "_check_resolution", return_value=True):
                with patch.object(checker, "_check_watermark", return_value=False):
                    result = checker.check(sample_video, expected_duration=30.0)

        assert result.passed is False
        assert any("watermark" in issue.lower() or "AI" in issue for issue in result.issues)

    def test_compliance_result_dataclass(self):
        result = ComplianceResult(
            passed=True,
            issues=[],
            checks={"duration": True, "watermark": True, "resolution": True},
        )
        assert result.passed is True
        assert len(result.issues) == 0
