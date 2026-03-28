"""
报告生成模块单元测试
"""
import os
import json
import pytest
from datetime import datetime
from typing import Dict, List, Any

from core.reporter import (
    format_timestamp,
    generate_file_info,
    generate_report,
    create_report_data,
)
from utils.file_utils import safe_read_json


class TestFormatTimestamp:
    """测试format_timestamp函数"""

    def test_format_valid_timestamp(self):
        """测试格式化有效的时间戳"""
        # 使用固定的时间戳进行测试
        timestamp = 1609459200  # 2021-01-01 00:00:00 UTC
        result = format_timestamp(timestamp)
        
        # 验证格式是否正确 (YYYY-MM-DD HH:MM:SS)
        assert len(result) == 19
        assert result[4] == "-"
        assert result[7] == "-"
        assert result[10] == " "
        assert result[13] == ":"
        assert result[16] == ":"
        
        # 尝试解析回来验证
        parsed = datetime.strptime(result, "%Y-%m-%d %H:%M:%S")
        assert parsed is not None

    def test_format_current_timestamp(self):
        """测试格式化当前时间戳"""
        import time
        current_ts = time.time()
        result = format_timestamp(current_ts)
        
        assert isinstance(result, str)
        assert len(result) == 19

    def test_format_zero_timestamp(self):
        """测试格式化0时间戳"""
        result = format_timestamp(0)
        assert isinstance(result, str)
        assert len(result) == 19

    def test_format_very_old_timestamp(self):
        """测试格式化很旧的时间戳"""
        old_timestamp = 0  # Unix纪元开始
        result = format_timestamp(old_timestamp)
        assert isinstance(result, str)
        assert len(result) == 19

    def test_format_future_timestamp(self):
        """测试格式化未来的时间戳"""
        future_timestamp = 1893456000  # 2030-01-01
        result = format_timestamp(future_timestamp)
        assert isinstance(result, str)
        assert len(result) == 19


class TestGenerateFileInfo:
    """测试generate_file_info函数"""

    def test_generate_file_info_basic(self, temp_input_dir: str):
        """测试生成基本的文件信息"""
        # 创建测试文件
        test_file = "test.txt"
        file_path = os.path.join(temp_input_dir, test_file)
        content = b"test content"
        
        with open(file_path, "wb") as f:
            f.write(content)
        
        # 计算哈希
        import hashlib
        file_hash = hashlib.sha256(content).hexdigest()
        
        # 生成文件信息
        result = generate_file_info(
            test_file,
            file_hash,
            backed_up=True,
            input_dir=temp_input_dir,
        )
        
        # 验证返回的字典结构
        assert isinstance(result, dict)
        assert result["path"] == test_file
        assert result["hash"] == file_hash
        assert result["size_bytes"] == len(content)
        assert result["backed_up"] is True
        assert isinstance(result["modified_time"], str)
        assert len(result["modified_time"]) == 19

    def test_generate_file_info_not_backed_up(self, temp_input_dir: str):
        """测试生成未备份文件的信息"""
        test_file = "test.txt"
        file_path = os.path.join(temp_input_dir, test_file)
        
        with open(file_path, "w") as f:
            f.write("content")
        
        result = generate_file_info(
            test_file,
            "testhash123",
            backed_up=False,
            input_dir=temp_input_dir,
        )
        
        assert result["backed_up"] is False

    def test_generate_file_info_nonexistent_file(self):
        """测试生成不存在文件的信息"""
        result = generate_file_info(
            "nonexistent.txt",
            "testhash123",
            backed_up=False,
            input_dir="/nonexistent/path",
        )
        
        assert isinstance(result, dict)
        assert result["path"] == "nonexistent.txt"
        assert result["hash"] == "testhash123"
        assert result["size_bytes"] == 0  # 不存在的文件大小为0
        assert result["modified_time"] == ""  # 不存在的文件修改时间为空
        assert result["backed_up"] is False

    def test_generate_file_info_empty_file(self, empty_file: str, temp_input_dir: str):
        """测试生成空文件的信息"""
        rel_path = os.path.relpath(empty_file, temp_input_dir)
        
        result = generate_file_info(
            rel_path,
            "emptyhash",
            backed_up=True,
            input_dir=temp_input_dir,
        )
        
        assert result["size_bytes"] == 0
        assert result["backed_up"] is True

    def test_generate_file_info_large_file(self, large_file: str, temp_input_dir: str):
        """测试生成大文件的信息"""
        rel_path = os.path.relpath(large_file, temp_input_dir)
        
        result = generate_file_info(
            rel_path,
            "largehash",
            backed_up=True,
            input_dir=temp_input_dir,
        )
        
        assert result["size_bytes"] > 0
        assert isinstance(result["size_bytes"], int)


class TestCreateReportData:
    """测试create_report_data函数"""

    def test_create_report_data_basic(self, temp_input_dir: str):
        """测试创建基本的报告数据"""
        # 创建测试文件
        files = ["file1.txt", "file2.py", "subdir/file3.txt"]
        for f in files:
            filepath = os.path.join(temp_input_dir, f)
            os.makedirs(os.path.dirname(filepath), exist_ok=True)
            with open(filepath, "w") as fp:
                fp.write(f"content of {f}")
        
        # 准备测试数据
        all_files = files
        file_hashes = {f: f"hash_{f}" for f in files}
        backed_up_files = ["file1.txt", "subdir/file3.txt"]
        
        # 创建报告数据
        result = create_report_data(
            all_files,
            file_hashes,
            backed_up_files,
            input_dir=temp_input_dir,
        )
        
        # 验证结果
        assert isinstance(result, list)
        assert len(result) == 3
        
        # 验证每个文件条目
        paths = [item["path"] for item in result]
        assert set(paths) == set(files)
        
        # 验证备份状态
        for item in result:
            if item["path"] in backed_up_files:
                assert item["backed_up"] is True
            else:
                assert item["backed_up"] is False

    def test_create_report_data_empty_lists(self):
        """测试使用空列表创建报告数据"""
        result = create_report_data(
            all_files=[],
            file_hashes={},
            backed_up_files=[],
            input_dir="/tmp",
        )
        
        assert isinstance(result, list)
        assert len(result) == 0

    def test_create_report_data_no_files_backed_up(self, temp_input_dir: str):
        """测试没有文件被备份的情况"""
        test_file = "test.txt"
        filepath = os.path.join(temp_input_dir, test_file)
        with open(filepath, "w") as f:
            f.write("content")
        
        result = create_report_data(
            all_files=[test_file],
            file_hashes={test_file: "hash123"},
            backed_up_files=[],
            input_dir=temp_input_dir,
        )
        
        assert len(result) == 1
        assert result[0]["backed_up"] is False

    def test_create_report_data_all_files_backed_up(self, temp_input_dir: str):
        """测试所有文件都被备份的情况"""
        test_file = "test.txt"
        filepath = os.path.join(temp_input_dir, test_file)
        with open(filepath, "w") as f:
            f.write("content")
        
        result = create_report_data(
            all_files=[test_file],
            file_hashes={test_file: "hash123"},
            backed_up_files=[test_file],
            input_dir=temp_input_dir,
        )
        
        assert len(result) == 1
        assert result[0]["backed_up"] is True

    def test_create_report_data_missing_hash(self, temp_input_dir: str):
        """测试哈希缺失的情况"""
        test_file = "test.txt"
        filepath = os.path.join(temp_input_dir, test_file)
        with open(filepath, "w") as f:
            f.write("content")
        
        result = create_report_data(
            all_files=[test_file],
            file_hashes={},  # 空的哈希字典
            backed_up_files=[test_file],
            input_dir=temp_input_dir,
        )
        
        assert len(result) == 1
        assert result[0]["hash"] == ""  # 哈希应该为空字符串


class TestGenerateReport:
    """测试generate_report函数"""

    def test_generate_report_basic(self, temp_output_dir: str):
        """测试生成基本报告"""
        # 准备报告数据
        report_path = os.path.join(temp_output_dir, "report.json")
        file_data = [
            {
                "path": "file1.txt",
                "hash": "hash1",
                "size_bytes": 100,
                "modified_time": "2023-01-01 12:00:00",
                "backed_up": True,
            },
            {
                "path": "file2.py",
                "hash": "hash2",
                "size_bytes": 200,
                "modified_time": "2023-01-01 12:30:00",
                "backed_up": False,
            },
        ]
        
        # 生成报告
        result = generate_report(file_data, report_path=report_path)
        
        assert result is True
        assert os.path.exists(report_path)
        
        # 验证报告内容
        saved_report = safe_read_json(report_path)
        assert saved_report is not None
        assert "generated_at" in saved_report
        assert "total_files" in saved_report
        assert "backed_up_count" in saved_report
        assert "files" in saved_report
        
        assert saved_report["total_files"] == 2
        assert saved_report["backed_up_count"] == 1
        assert len(saved_report["files"]) == 2

    def test_generate_report_empty_data(self, temp_output_dir: str):
        """测试生成空数据报告"""
        report_path = os.path.join(temp_output_dir, "empty_report.json")
        
        result = generate_report([], report_path=report_path)
        
        assert result is True
        saved_report = safe_read_json(report_path)
        
        assert saved_report["total_files"] == 0
        assert saved_report["backed_up_count"] == 0
        assert len(saved_report["files"]) == 0

    def test_generate_report_json_format(self, temp_output_dir: str):
        """测试报告的JSON格式正确性"""
        report_path = os.path.join(temp_output_dir, "format_test.json")
        file_data = [
            {
                "path": "test.txt",
                "hash": "abc123",
                "size_bytes": 50,
                "modified_time": "2023-01-01 00:00:00",
                "backed_up": True,
            }
        ]
        
        generate_report(file_data, report_path=report_path)
        
        # 读取并验证JSON格式
        with open(report_path, "r", encoding="utf-8") as f:
            content = f.read()
            parsed = json.loads(content)  # 应该能正确解析
        
        assert isinstance(parsed, dict)

    def test_generate_report_content_integrity(self, temp_output_dir: str):
        """测试报告内容的完整性"""
        report_path = os.path.join(temp_output_dir, "integrity_test.json")
        file_data = [
            {
                "path": "dir1/file1.txt",
                "hash": "def456",
                "size_bytes": 1234,
                "modified_time": "2023-05-15 10:30:00",
                "backed_up": True,
            },
            {
                "path": "dir2/file2.py",
                "hash": "ghi789",
                "size_bytes": 5678,
                "modified_time": "2023-06-20 14:45:00",
                "backed_up": False,
            },
        ]
        
        generate_report(file_data, report_path=report_path)
        saved_report = safe_read_json(report_path)
        
        # 验证所有字段都正确保存
        assert saved_report["total_files"] == 2
        assert saved_report["backed_up_count"] == 1
        
        saved_files = saved_report["files"]
        assert len(saved_files) == 2
        
        # 验证第一个文件
        assert saved_files[0]["path"] == "dir1/file1.txt"
        assert saved_files[0]["hash"] == "def456"
        assert saved_files[0]["size_bytes"] == 1234
        assert saved_files[0]["backed_up"] is True
        
        # 验证第二个文件
        assert saved_files[1]["path"] == "dir2/file2.py"
        assert saved_files[1]["hash"] == "ghi789"
        assert saved_files[1]["size_bytes"] == 5678
        assert saved_files[1]["backed_up"] is False
