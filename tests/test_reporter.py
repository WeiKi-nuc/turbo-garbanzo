"""
报告模块单元测试
测试 format_timestamp, generate_file_info, generate_report, create_report_data 函数
"""
import json
import os
import time
from datetime import datetime

import pytest

from core.reporter import (
    format_timestamp,
    generate_file_info,
    generate_report,
    create_report_data,
)


class TestFormatTimestamp:
    """测试 format_timestamp 函数"""
    
    @pytest.mark.unit
    def test_format_valid_timestamp(self):
        timestamp = 1704067200.0
        result = format_timestamp(timestamp)
        
        assert isinstance(result, str)
        assert len(result) == 19
        assert "-" in result
        assert ":" in result
    
    @pytest.mark.unit
    def test_format_current_time(self):
        now = time.time()
        result = format_timestamp(now)
        
        dt = datetime.fromtimestamp(now)
        expected = dt.strftime("%Y-%m-%d %H:%M:%S")
        
        assert result == expected
    
    @pytest.mark.unit
    def test_format_zero_timestamp(self):
        result = format_timestamp(0)
        
        assert isinstance(result, str)
        assert len(result) == 19
    
    @pytest.mark.unit
    def test_format_consistency(self):
        timestamp = 1234567890.123
        result1 = format_timestamp(timestamp)
        result2 = format_timestamp(timestamp)
        
        assert result1 == result2


class TestGenerateFileInfo:
    """测试 generate_file_info 函数"""
    
    @pytest.mark.unit
    def test_generate_info_for_existing_file(self, temp_dir: str):
        test_file = os.path.join(temp_dir, "test.txt")
        content = b"test content for info"
        with open(test_file, "wb") as f:
            f.write(content)
        
        result = generate_file_info("test.txt", "abc123", True, temp_dir)
        
        assert isinstance(result, dict)
        assert result["path"] == "test.txt"
        assert result["hash"] == "abc123"
        assert result["backed_up"] is True
        assert result["size_bytes"] == len(content)
        assert "modified_time" in result
        assert len(result["modified_time"]) == 19
    
    @pytest.mark.unit
    def test_generate_info_for_non_existent_file(self, temp_dir: str):
        result = generate_file_info("non_existent.txt", "hash123", False, temp_dir)
        
        assert result["path"] == "non_existent.txt"
        assert result["hash"] == "hash123"
        assert result["backed_up"] is False
        assert result["size_bytes"] == 0
        assert result["modified_time"] == ""
    
    @pytest.mark.unit
    def test_generate_info_backed_up_true(self, temp_dir: str):
        test_file = os.path.join(temp_dir, "backed.txt")
        with open(test_file, "w") as f:
            f.write("content")
        
        result = generate_file_info("backed.txt", "hash", True, temp_dir)
        
        assert result["backed_up"] is True
    
    @pytest.mark.unit
    def test_generate_info_backed_up_false(self, temp_dir: str):
        test_file = os.path.join(temp_dir, "not_backed.txt")
        with open(test_file, "w") as f:
            f.write("content")
        
        result = generate_file_info("not_backed.txt", "hash", False, temp_dir)
        
        assert result["backed_up"] is False
    
    @pytest.mark.unit
    def test_generate_info_empty_file(self, temp_dir: str):
        test_file = os.path.join(temp_dir, "empty.txt")
        with open(test_file, "wb") as f:
            pass
        
        result = generate_file_info("empty.txt", "empty_hash", True, temp_dir)
        
        assert result["size_bytes"] == 0
    
    @pytest.mark.unit
    def test_generate_info_nested_path(self, temp_dir: str):
        nested_file = os.path.join(temp_dir, "subfolder", "nested.txt")
        os.makedirs(os.path.dirname(nested_file), exist_ok=True)
        with open(nested_file, "w") as f:
            f.write("nested content")
        
        result = generate_file_info(
            os.path.join("subfolder", "nested.txt"),
            "nested_hash",
            True,
            temp_dir,
        )
        
        assert "subfolder" in result["path"]
        assert "nested.txt" in result["path"]


class TestGenerateReport:
    """测试 generate_report 函数"""
    
    @pytest.mark.unit
    def test_generate_valid_report(self, temp_dir: str, sample_report_data: list):
        report_path = os.path.join(temp_dir, "report.json")
        
        result = generate_report(sample_report_data, report_path)
        
        assert result is True
        assert os.path.exists(report_path)
        
        with open(report_path, "r", encoding="utf-8") as f:
            report = json.load(f)
        
        assert "generated_at" in report
        assert "total_files" in report
        assert "backed_up_count" in report
        assert "files" in report
    
    @pytest.mark.unit
    def test_report_json_format(self, temp_dir: str, sample_report_data: list):
        report_path = os.path.join(temp_dir, "format_test.json")
        
        generate_report(sample_report_data, report_path, indent=4)
        
        with open(report_path, "r") as f:
            content = f.read()
        
        assert content.startswith("{")
        assert content.endswith("}")
        
        report = json.loads(content)
        assert isinstance(report, dict)
    
    @pytest.mark.unit
    def test_report_counts_correct(self, temp_dir: str):
        file_data = [
            {"path": "file1.txt", "hash": "h1", "size_bytes": 100, "modified_time": "2024-01-01 12:00:00", "backed_up": True},
            {"path": "file2.txt", "hash": "h2", "size_bytes": 200, "modified_time": "2024-01-01 12:01:00", "backed_up": False},
            {"path": "file3.txt", "hash": "h3", "size_bytes": 300, "modified_time": "2024-01-01 12:02:00", "backed_up": True},
        ]
        
        report_path = os.path.join(temp_dir, "count_test.json")
        generate_report(file_data, report_path)
        
        with open(report_path, "r") as f:
            report = json.load(f)
        
        assert report["total_files"] == 3
        assert report["backed_up_count"] == 2
    
    @pytest.mark.unit
    def test_report_empty_file_list(self, temp_dir: str):
        report_path = os.path.join(temp_dir, "empty_report.json")
        
        result = generate_report([], report_path)
        
        assert result is True
        
        with open(report_path, "r") as f:
            report = json.load(f)
        
        assert report["total_files"] == 0
        assert report["backed_up_count"] == 0
        assert report["files"] == []
    
    @pytest.mark.unit
    def test_report_creates_directory(self, temp_dir: str, sample_report_data: list):
        nested_path = os.path.join(temp_dir, "nested", "dir", "report.json")
        
        result = generate_report(sample_report_data, nested_path)
        
        assert result is True
        assert os.path.exists(nested_path)
    
    @pytest.mark.unit
    def test_report_overwrites_existing(self, temp_dir: str, sample_report_data: list):
        report_path = os.path.join(temp_dir, "overwrite.json")
        
        with open(report_path, "w") as f:
            f.write('{"old": "data"}')
        
        generate_report(sample_report_data, report_path)
        
        with open(report_path, "r") as f:
            report = json.load(f)
        
        assert "old" not in report
        assert "files" in report


class TestCreateReportData:
    """测试 create_report_data 函数"""
    
    @pytest.mark.unit
    def test_create_report_data_basic(self, temp_dir: str):
        test_file = os.path.join(temp_dir, "test.txt")
        with open(test_file, "w") as f:
            f.write("test content")
        
        all_files = ["test.txt"]
        file_hashes = {"test.txt": "abc123"}
        backed_up_files = ["test.txt"]
        
        result = create_report_data(all_files, file_hashes, backed_up_files, temp_dir)
        
        assert len(result) == 1
        assert result[0]["path"] == "test.txt"
        assert result[0]["hash"] == "abc123"
        assert result[0]["backed_up"] is True
    
    @pytest.mark.unit
    def test_create_report_data_multiple_files(self, temp_dir: str):
        files = ["file1.txt", "file2.txt", "file3.txt"]
        for filename in files:
            with open(os.path.join(temp_dir, filename), "w") as f:
                f.write(f"content of {filename}")
        
        file_hashes = {
            "file1.txt": "hash1",
            "file2.txt": "hash2",
            "file3.txt": "hash3",
        }
        backed_up_files = ["file1.txt", "file3.txt"]
        
        result = create_report_data(files, file_hashes, backed_up_files, temp_dir)
        
        assert len(result) == 3
        
        for item in result:
            if item["path"] == "file1.txt":
                assert item["backed_up"] is True
            elif item["path"] == "file2.txt":
                assert item["backed_up"] is False
            elif item["path"] == "file3.txt":
                assert item["backed_up"] is True
    
    @pytest.mark.unit
    def test_create_report_data_missing_hash(self, temp_dir: str):
        test_file = os.path.join(temp_dir, "nohash.txt")
        with open(test_file, "w") as f:
            f.write("content")
        
        result = create_report_data(["nohash.txt"], {}, [], temp_dir)
        
        assert len(result) == 1
        assert result[0]["hash"] == ""
    
    @pytest.mark.unit
    def test_create_report_data_empty_lists(self, temp_dir: str):
        result = create_report_data([], {}, [], temp_dir)
        
        assert result == []
    
    @pytest.mark.unit
    def test_create_report_data_preserves_order(self, temp_dir: str):
        files = ["a.txt", "b.txt", "c.txt"]
        for filename in files:
            with open(os.path.join(temp_dir, filename), "w") as f:
                f.write("content")
        
        result = create_report_data(files, {}, [], temp_dir)
        
        paths = [item["path"] for item in result]
        assert paths == files


class TestReporterIntegration:
    """测试报告生成的集成场景"""
    
    @pytest.mark.integration
    def test_full_report_workflow(self, temp_dir: str):
        input_dir = os.path.join(temp_dir, "input")
        output_dir = os.path.join(temp_dir, "output")
        os.makedirs(input_dir)
        os.makedirs(output_dir)
        
        files = {
            "doc1.txt": "content 1",
            "doc2.txt": "content 2",
            "script.py": "print('hello')",
        }
        
        for filename, content in files.items():
            with open(os.path.join(input_dir, filename), "w") as f:
                f.write(content)
        
        from core.scanner import scan_directory
        from core.hasher import calculate_sha256
        
        all_files = scan_directory(input_dir)
        
        file_hashes = {}
        for file_path in all_files:
            abs_path = os.path.join(input_dir, file_path)
            hash_value = calculate_sha256(abs_path)
            if hash_value:
                file_hashes[file_path] = hash_value
        
        backed_up_files = ["doc1.txt", "script.py"]
        
        report_data = create_report_data(all_files, file_hashes, backed_up_files, input_dir)
        
        report_path = os.path.join(output_dir, "report.json")
        success = generate_report(report_data, report_path)
        
        assert success is True
        assert os.path.exists(report_path)
        
        with open(report_path, "r") as f:
            report = json.load(f)
        
        assert report["total_files"] == 3
        assert report["backed_up_count"] == 2
        assert len(report["files"]) == 3
    
    @pytest.mark.integration
    def test_report_with_nested_files(self, temp_dir: str):
        input_dir = os.path.join(temp_dir, "nested_input")
        os.makedirs(input_dir)
        
        nested_files = {
            "root.txt": "root",
            "level1/file1.txt": "level1",
            "level1/level2/file2.txt": "level2",
        }
        
        for file_path, content in nested_files.items():
            full_path = os.path.join(input_dir, file_path)
            os.makedirs(os.path.dirname(full_path), exist_ok=True)
            with open(full_path, "w") as f:
                f.write(content)
        
        from core.scanner import scan_directory
        
        all_files = scan_directory(input_dir)
        
        file_hashes = {f: f"hash_{f}" for f in all_files}
        backed_up = [all_files[0], all_files[2]]
        
        report_data = create_report_data(all_files, file_hashes, backed_up, input_dir)
        
        assert len(report_data) == 3
        
        report_path = os.path.join(temp_dir, "nested_report.json")
        generate_report(report_data, report_path)
        
        with open(report_path, "r") as f:
            report = json.load(f)
        
        assert report["total_files"] == 3
        assert report["backed_up_count"] == 2
