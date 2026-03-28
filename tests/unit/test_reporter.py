"""
报告模块单元测试
测试功能：
- 报告JSON格式正确性
- 报告内容完整性
- 时间戳格式化
- 文件信息生成
"""
import json
import os
import time
from datetime import datetime
from pathlib import Path
from unittest.mock import patch, MagicMock

import pytest

from core.reporter import (
    format_timestamp,
    generate_file_info,
    generate_report,
    create_report_data,
)


class TestFormatTimestamp:
    """测试时间戳格式化功能"""

    def test_format_valid_timestamp(self):
        """测试格式化有效的时间戳"""
        # 使用已知的时间戳（2024年1月1日 00:00:00 UTC）
        timestamp = 1704067200
        result = format_timestamp(timestamp)

        # 验证格式为 YYYY-MM-DD HH:MM:SS
        assert len(result) == 19
        assert result[4] == "-"
        assert result[7] == "-"
        assert result[10] == " "
        assert result[13] == ":"
        assert result[16] == ":"

    def test_format_current_timestamp(self):
        """测试格式化当前时间戳"""
        current_time = time.time()
        result = format_timestamp(current_time)

        # 验证返回的是字符串
        assert isinstance(result, str)
        # 验证格式
        assert len(result) == 19

    def test_format_zero_timestamp(self):
        """测试格式化零时间戳（Unix纪元）"""
        result = format_timestamp(0)

        assert isinstance(result, str)
        assert "1970" in result

    def test_format_parsable_result(self):
        """测试格式化结果可以被解析"""
        timestamp = time.time()
        result = format_timestamp(timestamp)

        # 应该能被strptime解析
        parsed = datetime.strptime(result, "%Y-%m-%d %H:%M:%S")
        assert isinstance(parsed, datetime)


class TestGenerateFileInfo:
    """测试文件信息生成功能"""

    def test_generate_info_for_existing_file(self, temp_directory: Path):
        """测试为存在的文件生成信息"""
        # 创建测试文件
        test_file = temp_directory / "test.txt"
        test_file.write_text("test content", encoding="utf-8")

        # 等待一小段时间确保修改时间稳定
        time.sleep(0.1)

        file_hash = "abc123" * 8
        backed_up = True

        result = generate_file_info("test.txt", file_hash, backed_up, str(temp_directory))

        assert result["path"] == "test.txt"
        assert result["hash"] == file_hash
        assert result["backed_up"] is True
        assert result["size_bytes"] == len("test content")
        assert "modified_time" in result
        assert result["modified_time"] != ""

    def test_generate_info_for_nonexistent_file(self, temp_directory: Path):
        """测试为不存在的文件生成信息"""
        file_hash = "def456" * 8
        backed_up = False

        result = generate_file_info("nonexistent.txt", file_hash, backed_up, str(temp_directory))

        assert result["path"] == "nonexistent.txt"
        assert result["hash"] == file_hash
        assert result["backed_up"] is False
        assert result["size_bytes"] == 0
        assert result["modified_time"] == ""

    def test_generate_info_with_nested_path(self, temp_directory: Path):
        """测试为嵌套路径的文件生成信息"""
        nested_dir = temp_directory / "level1" / "level2"
        nested_dir.mkdir(parents=True)
        test_file = nested_dir / "deep.txt"
        test_file.write_text("deep content", encoding="utf-8")

        file_hash = "ghi789" * 8
        backed_up = True

        result = generate_file_info("level1/level2/deep.txt", file_hash, backed_up, str(temp_directory))

        assert result["path"] == "level1/level2/deep.txt"
        assert result["hash"] == file_hash
        assert result["backed_up"] is True
        assert result["size_bytes"] == len("deep content")

    def test_generate_info_empty_file(self, temp_directory: Path):
        """测试为空文件生成信息"""
        test_file = temp_directory / "empty.txt"
        test_file.touch()

        file_hash = "jkl012" * 8
        backed_up = True

        result = generate_file_info("empty.txt", file_hash, backed_up, str(temp_directory))

        assert result["size_bytes"] == 0
        assert result["hash"] == file_hash

    def test_generate_info_large_file(self, temp_directory: Path):
        """测试为大文件生成信息"""
        test_file = temp_directory / "large.bin"
        content = b"X" * (1024 * 1024)  # 1MB
        test_file.write_bytes(content)

        file_hash = "mno345" * 8
        backed_up = True

        result = generate_file_info("large.bin", file_hash, backed_up, str(temp_directory))

        assert result["size_bytes"] == len(content)
        assert result["hash"] == file_hash


class TestGenerateReport:
    """测试报告生成功能"""

    def test_generate_report_with_files(self, temp_directory: Path):
        """测试生成包含文件的报告"""
        report_path = temp_directory / "report.json"

        file_data = [
            {"path": "file1.txt", "hash": "hash1" * 8, "size_bytes": 100, "modified_time": "2024-01-01 00:00:00", "backed_up": True},
            {"path": "file2.py", "hash": "hash2" * 8, "size_bytes": 200, "modified_time": "2024-01-02 00:00:00", "backed_up": False},
        ]

        result = generate_report(file_data, str(report_path))

        assert result is True
        assert report_path.exists()

        # 验证JSON内容
        with open(report_path, "r", encoding="utf-8") as f:
            report = json.load(f)

        assert "generated_at" in report
        assert report["total_files"] == 2
        assert report["backed_up_count"] == 1
        assert len(report["files"]) == 2

    def test_generate_report_empty(self, temp_directory: Path):
        """测试生成空报告"""
        report_path = temp_directory / "empty_report.json"

        result = generate_report([], str(report_path))

        assert result is True
        assert report_path.exists()

        with open(report_path, "r", encoding="utf-8") as f:
            report = json.load(f)

        assert report["total_files"] == 0
        assert report["backed_up_count"] == 0
        assert report["files"] == []

    def test_generate_report_all_backed_up(self, temp_directory: Path):
        """测试所有文件都已备份的报告"""
        report_path = temp_directory / "full_report.json"

        file_data = [
            {"path": "file1.txt", "hash": "hash1" * 8, "size_bytes": 100, "modified_time": "2024-01-01 00:00:00", "backed_up": True},
            {"path": "file2.txt", "hash": "hash2" * 8, "size_bytes": 200, "modified_time": "2024-01-02 00:00:00", "backed_up": True},
        ]

        result = generate_report(file_data, str(report_path))

        assert result is True

        with open(report_path, "r", encoding="utf-8") as f:
            report = json.load(f)

        assert report["total_files"] == 2
        assert report["backed_up_count"] == 2

    def test_generate_report_none_backed_up(self, temp_directory: Path):
        """测试没有文件被备份的报告"""
        report_path = temp_directory / "none_report.json"

        file_data = [
            {"path": "file1.txt", "hash": "hash1" * 8, "size_bytes": 100, "modified_time": "2024-01-01 00:00:00", "backed_up": False},
            {"path": "file2.txt", "hash": "hash2" * 8, "size_bytes": 200, "modified_time": "2024-01-02 00:00:00", "backed_up": False},
        ]

        result = generate_report(file_data, str(report_path))

        assert result is True

        with open(report_path, "r", encoding="utf-8") as f:
            report = json.load(f)

        assert report["total_files"] == 2
        assert report["backed_up_count"] == 0

    def test_generate_report_creates_directories(self, temp_directory: Path):
        """测试生成报告时创建目录"""
        report_path = temp_directory / "nested" / "dir" / "report.json"

        file_data = [{"path": "file.txt", "hash": "hash" * 8, "size_bytes": 100, "modified_time": "2024-01-01 00:00:00", "backed_up": True}]

        result = generate_report(file_data, str(report_path))

        assert result is True
        assert report_path.exists()

    def test_generate_report_json_format(self, temp_directory: Path):
        """测试报告JSON格式正确性"""
        report_path = temp_directory / "format_report.json"

        file_data = [
            {"path": "test.txt", "hash": "a" * 64, "size_bytes": 100, "modified_time": "2024-01-01 12:00:00", "backed_up": True},
        ]

        generate_report(file_data, str(report_path), indent=2)

        # 读取原始内容
        with open(report_path, "r", encoding="utf-8") as f:
            content = f.read()

        # 验证是有效的JSON
        parsed = json.loads(content)
        assert isinstance(parsed, dict)

        # 验证缩进（应该包含换行符）
        assert "\n" in content

    def test_generate_report_unicode_content(self, temp_directory: Path):
        """测试报告包含Unicode内容"""
        report_path = temp_directory / "unicode_report.json"

        file_data = [
            {"path": "中文文件.txt", "hash": "hash" * 8, "size_bytes": 100, "modified_time": "2024-01-01 00:00:00", "backed_up": True},
            {"path": "emoji_😀.txt", "hash": "hash2" * 8, "size_bytes": 200, "modified_time": "2024-01-02 00:00:00", "backed_up": True},
        ]

        result = generate_report(file_data, str(report_path))

        assert result is True

        with open(report_path, "r", encoding="utf-8") as f:
            report = json.load(f)

        # 验证Unicode内容被正确保存
        paths = [f["path"] for f in report["files"]]
        assert any("中文" in p for p in paths)
        assert any("emoji" in p for p in paths)


class TestCreateReportData:
    """测试报告数据创建功能"""

    def test_create_report_with_all_data(self, temp_directory: Path):
        """测试使用完整数据创建报告"""
        # 创建测试文件
        (temp_directory / "file1.txt").write_text("content1", encoding="utf-8")
        (temp_directory / "file2.py").write_text("content2", encoding="utf-8")

        all_files = ["file1.txt", "file2.py"]
        file_hashes = {"file1.txt": "hash1" * 8, "file2.py": "hash2" * 8}
        backed_up_files = ["file1.txt"]

        result = create_report_data(all_files, file_hashes, backed_up_files, str(temp_directory))

        assert len(result) == 2

        # 验证第一个文件（已备份）
        file1_info = next(f for f in result if f["path"] == "file1.txt")
        assert file1_info["hash"] == "hash1" * 8
        assert file1_info["backed_up"] is True

        # 验证第二个文件（未备份）
        file2_info = next(f for f in result if f["path"] == "file2.py")
        assert file2_info["hash"] == "hash2" * 8
        assert file2_info["backed_up"] is False

    def test_create_report_missing_hash(self, temp_directory: Path):
        """测试创建报告时缺少某些文件的哈希"""
        (temp_directory / "file1.txt").write_text("content1", encoding="utf-8")

        all_files = ["file1.txt"]
        file_hashes = {}  # 空哈希表
        backed_up_files = []

        result = create_report_data(all_files, file_hashes, backed_up_files, str(temp_directory))

        assert len(result) == 1
        assert result[0]["path"] == "file1.txt"
        assert result[0]["hash"] == ""  # 缺失的哈希应该是空字符串

    def test_create_report_empty_lists(self, temp_directory: Path):
        """测试使用空列表创建报告"""
        result = create_report_data([], {}, [], str(temp_directory))

        assert result == []

    def test_create_report_all_backed_up(self, temp_directory: Path):
        """测试所有文件都已备份的情况"""
        (temp_directory / "a.txt").write_text("a", encoding="utf-8")
        (temp_directory / "b.txt").write_text("b", encoding="utf-8")

        all_files = ["a.txt", "b.txt"]
        file_hashes = {"a.txt": "hash_a" * 8, "b.txt": "hash_b" * 8}
        backed_up_files = ["a.txt", "b.txt"]

        result = create_report_data(all_files, file_hashes, backed_up_files, str(temp_directory))

        assert all(f["backed_up"] for f in result)

    def test_create_report_none_backed_up(self, temp_directory: Path):
        """测试没有文件被备份的情况"""
        (temp_directory / "a.txt").write_text("a", encoding="utf-8")
        (temp_directory / "b.txt").write_text("b", encoding="utf-8")

        all_files = ["a.txt", "b.txt"]
        file_hashes = {"a.txt": "hash_a" * 8, "b.txt": "hash_b" * 8}
        backed_up_files = []

        result = create_report_data(all_files, file_hashes, backed_up_files, str(temp_directory))

        assert not any(f["backed_up"] for f in result)

    def test_create_report_preserves_file_order(self, temp_directory: Path):
        """测试报告数据保持文件顺序"""
        for i in range(5):
            (temp_directory / f"file{i}.txt").write_text(f"content{i}", encoding="utf-8")

        all_files = ["file0.txt", "file1.txt", "file2.txt", "file3.txt", "file4.txt"]
        file_hashes = {f"file{i}.txt": f"hash{i}" * 8 for i in range(5)}
        backed_up_files = ["file1.txt", "file3.txt"]

        result = create_report_data(all_files, file_hashes, backed_up_files, str(temp_directory))

        result_paths = [f["path"] for f in result]
        assert result_paths == all_files


class TestReportEdgeCases:
    """测试报告边界条件"""

    def test_report_with_very_long_path(self, temp_directory: Path):
        """测试包含很长路径的报告"""
        report_path = temp_directory / "report.json"

        long_path = "/".join([f"dir{i}" for i in range(50)]) + "/file.txt"
        file_data = [
            {"path": long_path, "hash": "hash" * 8, "size_bytes": 100, "modified_time": "2024-01-01 00:00:00", "backed_up": True},
        ]

        result = generate_report(file_data, str(report_path))

        assert result is True

        with open(report_path, "r", encoding="utf-8") as f:
            report = json.load(f)

        assert report["files"][0]["path"] == long_path

    def test_report_with_special_characters_in_path(self, temp_directory: Path):
        """测试路径中包含特殊字符的报告"""
        report_path = temp_directory / "report.json"

        special_paths = [
            "file with spaces.txt",
            "file-with-dashes.txt",
            "file_with_underscores.txt",
            "file.multiple.dots.txt",
        ]

        file_data = [
            {"path": p, "hash": f"hash{i}" * 8, "size_bytes": 100, "modified_time": "2024-01-01 00:00:00", "backed_up": True}
            for i, p in enumerate(special_paths)
        ]

        result = generate_report(file_data, str(report_path))

        assert result is True

        with open(report_path, "r", encoding="utf-8") as f:
            report = json.load(f)

        assert len(report["files"]) == 4

    def test_report_with_zero_size_file(self, temp_directory: Path):
        """测试包含零大小文件的报告"""
        report_path = temp_directory / "report.json"

        file_data = [
            {"path": "empty.txt", "hash": "hash" * 8, "size_bytes": 0, "modified_time": "2024-01-01 00:00:00", "backed_up": True},
        ]

        result = generate_report(file_data, str(report_path))

        assert result is True

        with open(report_path, "r", encoding="utf-8") as f:
            report = json.load(f)

        assert report["files"][0]["size_bytes"] == 0

    def test_report_timestamp_format(self, temp_directory: Path):
        """测试报告中的时间戳格式"""
        report_path = temp_directory / "report.json"

        file_data = [
            {"path": "file.txt", "hash": "hash" * 8, "size_bytes": 100, "modified_time": "2024-12-31 23:59:59", "backed_up": True},
        ]

        generate_report(file_data, str(report_path))

        with open(report_path, "r", encoding="utf-8") as f:
            report = json.load(f)

        # 验证 generated_at 字段存在且格式正确
        generated_at = report["generated_at"]
        assert len(generated_at) == 19
        assert generated_at[4] == "-"
        assert generated_at[10] == " "


class TestReportContentIntegrity:
    """测试报告内容完整性"""

    def test_report_contains_all_required_fields(self, temp_directory: Path):
        """测试报告包含所有必需字段"""
        report_path = temp_directory / "report.json"

        file_data = [
            {"path": "file.txt", "hash": "a" * 64, "size_bytes": 100, "modified_time": "2024-01-01 00:00:00", "backed_up": True},
        ]

        generate_report(file_data, str(report_path))

        with open(report_path, "r", encoding="utf-8") as f:
            report = json.load(f)

        # 检查顶层字段
        required_top_fields = ["generated_at", "total_files", "backed_up_count", "files"]
        for field in required_top_fields:
            assert field in report, f"Missing field: {field}"

        # 检查文件字段
        required_file_fields = ["path", "hash", "size_bytes", "modified_time", "backed_up"]
        for field in required_file_fields:
            assert field in report["files"][0], f"Missing file field: {field}"

    def test_report_counts_consistency(self, temp_directory: Path):
        """测试报告计数的一致性"""
        report_path = temp_directory / "report.json"

        file_data = [
            {"path": "file1.txt", "hash": "hash1" * 8, "size_bytes": 100, "modified_time": "2024-01-01 00:00:00", "backed_up": True},
            {"path": "file2.txt", "hash": "hash2" * 8, "size_bytes": 200, "modified_time": "2024-01-02 00:00:00", "backed_up": False},
            {"path": "file3.txt", "hash": "hash3" * 8, "size_bytes": 300, "modified_time": "2024-01-03 00:00:00", "backed_up": True},
        ]

        generate_report(file_data, str(report_path))

        with open(report_path, "r", encoding="utf-8") as f:
            report = json.load(f)

        # 验证计数
        assert report["total_files"] == len(file_data)
        assert report["backed_up_count"] == sum(1 for f in file_data if f["backed_up"])
        assert len(report["files"]) == report["total_files"]
