import pytest
from app.video.subtitle import SubtitleParser, SubtitleSegment


def test_parse_simple_script():
    parser = SubtitleParser()
    script = "今天天气真好。我们去公园吧。"
    segments = parser.parse(script)
    assert len(segments) == 2
    assert segments[0].index == 0
    assert segments[0].text == "今天天气真好。"
    assert segments[1].text == "我们去公园吧。"
    assert segments[0].duration > 0


def test_parse_multiple_punctuations():
    parser = SubtitleParser()
    script = "你好吗？我很好！你呢？"
    segments = parser.parse(script)
    assert len(segments) == 3
    assert segments[0].text == "你好吗？"
    assert segments[1].text == "我很好！"


def test_parse_empty_script():
    parser = SubtitleParser()
    assert parser.parse("") == []


def test_parse_single_sentence():
    parser = SubtitleParser()
    segments = parser.parse("只有一句话。")
    assert len(segments) == 1
    assert segments[0].text == "只有一句话。"


def test_duration_estimation():
    """验证时长估算：每字0.25s + 句尾间隔0.3s"""
    parser = SubtitleParser()
    script = "一二三四五六七八九十。"
    segments = parser.parse(script)
    assert segments[0].duration == pytest.approx(10 * 0.25 + 0.3, rel=0.1)


def test_parse_no_punctuation():
    """没有标点符号时整段作为一条字幕"""
    parser = SubtitleParser()
    script = "这是一段没有标点符号的长文本内容"
    segments = parser.parse(script)
    assert len(segments) == 1
    assert segments[0].text == script


def test_parse_trailing_spaces():
    """验证标点前后空格被正确处理"""
    parser = SubtitleParser()
    script = "第一句 。 第二句。"
    segments = parser.parse(script)
    assert len(segments) == 2
    assert segments[0].text == "第一句。"
