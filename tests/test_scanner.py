"""
目录扫描模块单元测试
"""
import os
import pytest
from typing import List

from core.scanner import (
    scan_directory,
    get_absolute_path,
    get_relative_path,
)


class TestScanDirectory:
    """测试scan_directory函数"""

    def test_empty_directory(self, temp_input_dir: str):
        """测试空目录扫描"""
        result = scan_directory(temp_input_dir)
        assert isinstance(result, list)
        assert len(result) == 0

    def test_single_file_directory(self, temp_input_dir: str):
        """测试只有一个文件的目录"""
        # 创建一个测试文件
        test_file = os.path.join(temp_input_dir, "test.txt")
        with open(test_file, "w") as f:
            f.write("test")
        
        result = scan_directory(temp_input_dir)
        assert len(result) == 1
        assert "test.txt" in result

    def test_multiple_files(self, sample_test_files: dict, temp_input_dir: str):
        """测试多个文件的目录扫描"""
        result = scan_directory(temp_input_dir)
        # 应该返回所有创建的文件
        assert len(result) == len(sample_test_files)
        # 验证所有文件都在结果中（处理Windows路径分隔符）
        result_normalized = [p.replace("\\", "/") for p in result]
        for file_path in sample_test_files.keys():
            assert file_path in result_normalized

    def test_subdirectory_files(self, temp_input_dir: str):
        """测试多层级目录扫描"""
        # 创建多级目录结构
        subdir1 = os.path.join(temp_input_dir, "level1")
        subdir2 = os.path.join(subdir1, "level2")
        os.makedirs(subdir2, exist_ok=True)
        
        # 在不同层级创建文件
        file1 = os.path.join(temp_input_dir, "root.txt")
        file2 = os.path.join(subdir1, "level1.txt")
        file3 = os.path.join(subdir2, "level2.txt")
        
        for f in [file1, file2, file3]:
            with open(f, "w") as fp:
                fp.write("content")
        
        result = scan_directory(temp_input_dir)
        assert len(result) == 3
        assert "root.txt" in result
        assert os.path.join("level1", "level1.txt").replace("\\", "/") in [r.replace("\\", "/") for r in result]
        assert os.path.join("level1", "level2", "level2.txt").replace("\\", "/") in [r.replace("\\", "/") for r in result]

    def test_special_characters_filename(self, temp_input_dir: str):
        """测试包含特殊字符文件名的扫描"""
        special_files = [
            "file with spaces.txt",
            "file_with_underscores.txt",
            "file-with-dashes.txt",
            "file_with_!@#$%^&().txt",
            "中文文件名.txt",
        ]
        
        for filename in special_files:
            file_path = os.path.join(temp_input_dir, filename)
            with open(file_path, "w", encoding="utf-8") as f:
                f.write("content")
        
        result = scan_directory(temp_input_dir)
        assert len(result) == len(special_files)
        for filename in special_files:
            assert filename in result

    def test_hidden_files(self, temp_input_dir: str):
        """测试隐藏文件扫描"""
        # 创建隐藏文件（Unix风格）
        hidden_file = os.path.join(temp_input_dir, ".hidden")
        with open(hidden_file, "w") as f:
            f.write("hidden content")
        
        # 创建普通文件
        normal_file = os.path.join(temp_input_dir, "normal.txt")
        with open(normal_file, "w") as f:
            f.write("normal content")
        
        result = scan_directory(temp_input_dir)
        # 应该包含所有文件，包括隐藏文件
        assert len(result) == 2


class TestGetAbsolutePath:
    """测试get_absolute_path函数"""

    def test_relative_to_absolute(self, temp_input_dir: str):
        """测试相对路径转绝对路径"""
        relative_path = "test/file.txt"
        result = get_absolute_path(relative_path, temp_input_dir)
        
        expected = os.path.join(temp_input_dir, relative_path)
        assert result == expected

    def test_empty_relative_path(self, temp_input_dir: str):
        """测试空相对路径"""
        result = get_absolute_path("", temp_input_dir)
        # 应该只返回基础目录（处理末尾可能的路径分隔符）
        assert result.rstrip(os.path.sep) == temp_input_dir.rstrip(os.path.sep)

    def test_nested_relative_path(self, temp_input_dir: str):
        """测试多层级相对路径"""
        relative_path = os.path.join("a", "b", "c", "file.txt")
        result = get_absolute_path(relative_path, temp_input_dir)
        
        expected = os.path.join(temp_input_dir, "a", "b", "c", "file.txt")
        assert result == expected


class TestGetRelativePath:
    """测试get_relative_path函数"""

    def test_absolute_to_relative(self, temp_input_dir: str):
        """测试绝对路径转相对路径"""
        absolute_path = os.path.join(temp_input_dir, "test", "file.txt")
        # 先创建目录
        os.makedirs(os.path.dirname(absolute_path), exist_ok=True)
        # 创建文件
        with open(absolute_path, "w") as f:
            f.write("test")
        
        result = get_relative_path(absolute_path, temp_input_dir)
        expected = os.path.join("test", "file.txt")
        
        # 在Windows上可能有大小写问题，进行归一化比较
        assert result.lower().replace("\\", "/") == expected.lower().replace("\\", "/")

    def test_file_in_root_directory(self, temp_input_dir: str):
        """测试根目录中的文件"""
        absolute_path = os.path.join(temp_input_dir, "file.txt")
        with open(absolute_path, "w") as f:
            f.write("test")
        
        result = get_relative_path(absolute_path, temp_input_dir)
        assert result == "file.txt"

    def test_nested_subdirectory_file(self, temp_input_dir: str):
        """测试深层子目录文件"""
        nested_path = os.path.join(temp_input_dir, "level1", "level2", "level3", "file.txt")
        os.makedirs(os.path.dirname(nested_path), exist_ok=True)
        with open(nested_path, "w") as f:
            f.write("test")
        
        result = get_relative_path(nested_path, temp_input_dir)
        expected = os.path.join("level1", "level2", "level3", "file.txt")
        
        assert result.lower().replace("\\", "/") == expected.lower().replace("\\", "/")

    def test_path_outside_base_dir(self, temp_input_dir: str, temp_dir: str):
        """测试基础目录外的路径"""
        # 创建一个不在输入目录中的文件
        outside_dir = os.path.join(temp_dir, "outside")
        os.makedirs(outside_dir, exist_ok=True)
        outside_file = os.path.join(outside_dir, "file.txt")
        with open(outside_file, "w") as f:
            f.write("test")
        
        # 这应该返回一个带有..的相对路径
        result = get_relative_path(outside_file, temp_input_dir)
        
        # 验证结果包含相对路径跳转
        assert ".." in result or result.startswith("..")
