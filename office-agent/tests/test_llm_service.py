"""llm_service 单元测试（纯函数部分，不涉及网络调用）"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

import pytest
from llm_service import parse_json_response


class TestParseJsonResponse:
    """测试 parse_json_response 的各种输入场景。"""

    def test_valid_json(self):
        text = '{"name": "test", "value": 42}'
        result = parse_json_response(text)
        assert result == {"name": "test", "value": 42}

    def test_json_array(self):
        text = '[1, 2, 3]'
        result = parse_json_response(text)
        assert result == [1, 2, 3]

    def test_json_in_code_block(self):
        text = '```json\n{"key": "value"}\n```'
        result = parse_json_response(text)
        assert result == {"key": "value"}

    def test_json_in_code_block_no_lang(self):
        text = '```\n{"key": "value"}\n```'
        result = parse_json_response(text)
        assert result == {"key": "value"}

    def test_json_with_prefix_text(self):
        text = '这是分析结果：\n{"summary": "测试摘要"}'
        result = parse_json_response(text)
        assert result == {"summary": "测试摘要"}

    def test_json_with_suffix_text(self):
        text = '{"result": "ok"}\n以上是分析结果。'
        result = parse_json_response(text)
        assert result == {"result": "ok"}

    def test_nested_json(self):
        data = {
            "doc_type": "通知",
            "key_points": ["要点1", "要点2"],
            "entities": {"people": ["张三"], "dates": ["2024-01-01"]},
        }
        import json
        text = json.dumps(data, ensure_ascii=False)
        result = parse_json_response(text)
        assert result["doc_type"] == "通知"
        assert len(result["key_points"]) == 2
        assert "张三" in result["entities"]["people"]

    def test_invalid_json_raises(self):
        with pytest.raises(ValueError, match="无法提取 JSON"):
            parse_json_response("这不是JSON，也没有大括号")

    def test_empty_string_raises(self):
        with pytest.raises(ValueError):
            parse_json_response("")

    def test_json_with_chinese(self):
        text = '{"summary": "这是一份关于AI技术的报告", "urgency": "高"}'
        result = parse_json_response(text)
        assert "AI技术" in result["summary"]
        assert result["urgency"] == "高"

    def test_json_in_markdown_with_extra_backticks(self):
        text = '分析结果如下：\n```json\n{\n  "status": "ok",\n  "count": 5\n}\n```\n请参考。'
        result = parse_json_response(text)
        assert result["status"] == "ok"
        assert result["count"] == 5


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
