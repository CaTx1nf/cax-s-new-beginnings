"""file_parser 单元测试"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

import pytest
from file_parser import parse_uploaded_file, parse_to_dataframe


# ===== parse_uploaded_file =====

class TestParseTxt:
    def test_utf8(self):
        data = "你好世界".encode("utf-8")
        assert parse_uploaded_file(data, "test.txt") == "你好世界"

    def test_gbk(self):
        data = "你好世界".encode("gbk")
        assert parse_uploaded_file(data, "test.txt") == "你好世界"

    def test_max_len(self):
        data = "a" * 100000
        result = parse_uploaded_file(data.encode("utf-8"), "test.txt")
        assert len(result) <= 50000

    def test_empty(self):
        result = parse_uploaded_file(b"", "test.txt")
        assert result == ""


class TestParseCsv:
    def test_basic_csv(self):
        csv = "name,score\nAlice,90\nBob,85\n"
        result = parse_uploaded_file(csv.encode("utf-8"), "data.csv")
        assert "Alice" in result
        assert "90" in result
        assert "行数: 2" in result

    def test_gbk_csv(self):
        csv = "姓名,分数\n张三,90\n李四,85\n"
        result = parse_uploaded_file(csv.encode("gbk"), "data.csv")
        assert "张三" in result


class TestParseExcel:
    def test_unsupported_ext(self):
        with pytest.raises(ValueError, match="不支持的文件格式"):
            parse_uploaded_file(b"test", "test.xyz")


# ===== parse_to_dataframe =====

class TestParseToDataframe:
    def test_csv_returns_dict(self):
        csv = "name,score\nAlice,90\nBob,85\n"
        result = parse_to_dataframe(csv.encode("utf-8"), "data.csv")
        assert result is not None
        assert "columns" in result
        assert "numeric_columns" in result
        assert result["row_count"] == 2
        assert "score" in result["numeric_columns"]
        assert result["labels"] == ["Alice", "Bob"]

    def test_non_excel_returns_none(self):
        result = parse_to_dataframe(b"hello", "test.txt")
        assert result is None

    def test_chart_data(self):
        csv = "dept,sales\nA,100\nB,200\nC,150\n"
        result = parse_to_dataframe(csv.encode("utf-8"), "sales.csv")
        assert result is not None
        assert "sales" in result["chart_data"]
        assert result["chart_data"]["sales"] == [100, 200, 150]


# ===== test_files 集成测试 =====

class TestTestFiles:
    """用 test_files/ 目录下的文件做集成测试。"""

    @pytest.fixture
    def test_dir(self):
        return Path(__file__).parent.parent / "test_files"

    def test_txt_file(self, test_dir):
        txt_path = test_dir / "学校通知.txt"
        if not txt_path.exists():
            pytest.skip("测试文件不存在")
        result = parse_uploaded_file(txt_path.read_bytes(), txt_path.name)
        assert len(result) > 100

    def test_csv_file(self, test_dir):
        csv_path = test_dir / "销售数据.csv"
        if not csv_path.exists():
            pytest.skip("测试文件不存在")
        result = parse_uploaded_file(csv_path.read_bytes(), csv_path.name)
        assert "行数" in result

    def test_excel_file(self, test_dir):
        xlsx_path = test_dir / "销售数据.xlsx"
        if not xlsx_path.exists():
            pytest.skip("测试文件不存在")
        result = parse_uploaded_file(xlsx_path.read_bytes(), xlsx_path.name)
        assert "行数" in result

    def test_excel_dataframe(self, test_dir):
        xlsx_path = test_dir / "销售数据.xlsx"
        if not xlsx_path.exists():
            pytest.skip("测试文件不存在")
        result = parse_to_dataframe(xlsx_path.read_bytes(), xlsx_path.name)
        assert result is not None
        assert result["row_count"] > 0
        assert len(result["numeric_columns"]) > 0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
