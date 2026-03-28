"""
目录扫描模块单元测试
测试功能：
- 空目录扫描
- 多层级目录扫描
- 包含特殊字符文件名的扫描
- 路径转换功能
"""
import os
import pytest
from pathlib import Path

from core.scanner import scan_directory, get_absolute_path, get_relative_path


class TestScanDirectory:
    """测试目录扫描功能"""

    def test_scan_empty_directory(self, temp_directory: Path):
        """测试空目录扫描 - 应该返回空列表"""
        result = scan_directory(str(temp_directory))

        assert isinstance(result, list)
        assert len(result) == 0

    def test_scan_single_file(self, temp_directory: Path, create_test_file):
        """测试扫描包含单个文件的目录"""
        create_test_file("single.txt", "content")

        result = scan_directory(str(temp_directory))

        assert len(result) == 1
        assert "single.txt" in result

    def test_scan_multiple_files(self, temp_directory: Path, create_test_file):
        """测试扫描包含多个文件的目录"""
        create_test_file("file1.txt", "content1")
        create_test_file("file2.txt", "content2")
        create_test_file("file3.py", "content3")

        result = scan_directory(str(temp_directory))

        assert len(result) == 3
        assert sorted(result) == sorted(["file1.txt", "file2.txt", "file3.py"])

    def test_scan_nested_directory(self, nested_directory_structure: Path):
        """测试多层级目录扫描"""
        result = scan_directory(str(nested_directory_structure))

        # 应该找到所有层级的文件
        assert len(result) == 4
        expected_files = [
            "root.txt",
            "level1/level1.txt",
            "level1/level2/level2.txt",
            "level1/level2/level3/level3.txt",
        ]

        # 使用正斜杠进行路径比较（跨平台兼容）
        normalized_result = [p.replace("\\", "/") for p in result]
        assert sorted(normalized_result) == sorted(expected_files)

    def test_scan_special_characters_filename(self, temp_directory: Path, special_chars_file: Path):
        """测试包含特殊字符文件名的扫描"""
        result = scan_directory(str(temp_directory))

        assert len(result) == 1
        # 验证文件名包含特殊字符
        assert "special_" in result[0]
        assert ".txt" in result[0]

    def test_scan_with_unicode_filenames(self, temp_directory: Path, create_test_file):
        """测试包含Unicode文件名的扫描"""
        create_test_file("中文文件.txt", "中文内容")
        create_test_file("日本語ファイル.txt", "日本語内容")
        create_test_file("emoji_😀_test.txt", "emoji content")

        result = scan_directory(str(temp_directory))

        assert len(result) == 3
        assert any("中文" in f for f in result)
        assert any("日本語" in f for f in result)
        assert any("emoji" in f for f in result)

    def test_scan_returns_relative_paths(self, temp_directory: Path, create_test_file):
        """测试扫描返回的是相对路径"""
        create_test_file("subdir/test.txt", "content")

        result = scan_directory(str(temp_directory))

        # 所有路径应该是相对于temp_directory的
        assert len(result) == 1
        assert not os.path.isabs(result[0])
        assert result[0] in ["subdir/test.txt", "subdir\\test.txt"]

    def test_scan_ignores_directories(self, nested_directory_structure: Path):
        """测试扫描只返回文件，不返回目录"""
        result = scan_directory(str(nested_directory_structure))

        # 所有结果应该都是文件路径
        for path in result:
            full_path = nested_directory_structure / path
            assert full_path.is_file()
            assert not full_path.is_dir()

    def test_scan_hidden_files(self, temp_directory: Path, create_test_file):
        """测试扫描包含隐藏文件（以.开头的文件）"""
        create_test_file(".hidden_file", "hidden content")
        create_test_file("visible.txt", "visible content")
        create_test_file(".gitignore", "*.pyc")

        result = scan_directory(str(temp_directory))

        # 应该包含隐藏文件
        assert len(result) == 3
        assert any(f.startswith(".") for f in result)


class TestPathConversion:
    """测试路径转换功能"""

    def test_get_absolute_path(self, temp_directory: Path, create_test_file):
        """测试相对路径转绝对路径"""
        create_test_file("subdir/test.txt", "content")
        relative_path = "subdir/test.txt"

        result = get_absolute_path(relative_path, str(temp_directory))

        expected = str(temp_directory / "subdir" / "test.txt")
        # 使用正斜杠比较路径（跨平台兼容）
        assert result.replace("\\", "/") == expected.replace("\\", "/")
        assert os.path.isabs(result)

    def test_get_absolute_path_root_level(self, temp_directory: Path, create_test_file):
        """测试根级文件的绝对路径转换"""
        create_test_file("root.txt", "content")
        relative_path = "root.txt"

        result = get_absolute_path(relative_path, str(temp_directory))

        expected = str(temp_directory / "root.txt")
        assert result == expected

    def test_get_relative_path(self, temp_directory: Path, create_test_file):
        """测试绝对路径转相对路径"""
        create_test_file("subdir/test.txt", "content")
        absolute_path = str(temp_directory / "subdir" / "test.txt")

        result = get_relative_path(absolute_path, str(temp_directory))

        expected = "subdir/test.txt"
        assert result.replace("\\", "/") == expected
        assert not os.path.isabs(result)

    def test_get_relative_path_root_level(self, temp_directory: Path, create_test_file):
        """测试根级文件的相对路径转换"""
        create_test_file("root.txt", "content")
        absolute_path = str(temp_directory / "root.txt")

        result = get_relative_path(absolute_path, str(temp_directory))

        assert result == "root.txt"

    def test_path_conversion_roundtrip(self, temp_directory: Path):
        """测试路径转换的往返一致性"""
        original_relative = "level1/level2/file.txt"

        # 相对 -> 绝对
        absolute = get_absolute_path(original_relative, str(temp_directory))
        # 绝对 -> 相对
        result_relative = get_relative_path(absolute, str(temp_directory))

        # 使用正斜杠比较
        assert result_relative.replace("\\", "/") == original_relative

    def test_get_relative_path_with_different_separators(self, temp_directory: Path):
        """测试处理不同路径分隔符"""
        # 使用反斜杠
        abs_path_backslash = str(temp_directory) + "\\subdir\\file.txt"
        result = get_relative_path(abs_path_backslash, str(temp_directory))

        assert "subdir" in result
        assert "file.txt" in result

    def test_get_absolute_path_with_nested_directories(self, temp_directory: Path):
        """测试嵌套目录的绝对路径转换"""
        relative = "a/b/c/d/deep_file.txt"

        result = get_absolute_path(relative, str(temp_directory))

        expected = str(temp_directory / "a" / "b" / "c" / "d" / "deep_file.txt")
        # 使用正斜杠比较路径（跨平台兼容）
        assert result.replace("\\", "/") == expected.replace("\\", "/")


class TestScanEdgeCases:
    """测试边界条件和异常情况"""

    def test_scan_nonexistent_directory(self):
        """测试扫描不存在的目录"""
        nonexistent_path = "/path/that/does/not/exist"

        # os.walk会正常处理不存在的目录，返回空迭代器
        result = scan_directory(nonexistent_path)
        assert result == []

    def test_scan_file_instead_of_directory(self, temp_directory: Path, small_text_file: Path):
        """测试将文件路径作为目录参数传入"""
        # os.walk应该能处理文件路径，将其视为空目录
        result = scan_directory(str(small_text_file))
        assert isinstance(result, list)

    def test_scan_directory_with_only_subdirs(self, temp_directory: Path):
        """测试扫描只包含子目录（没有文件）的目录"""
        # 创建只有子目录的结构
        (temp_directory / "empty_subdir1").mkdir()
        (temp_directory / "empty_subdir2" / "nested_empty").mkdir(parents=True)

        result = scan_directory(str(temp_directory))

        assert result == []

    def test_scan_very_deep_nesting(self, temp_directory: Path, create_test_file):
        """测试非常深的嵌套目录"""
        deep_path = "/".join([f"level{i}" for i in range(20)]) + "/deep_file.txt"
        create_test_file(deep_path, "deep content")

        result = scan_directory(str(temp_directory))

        assert len(result) == 1
        assert "deep_file.txt" in result[0]

    def test_scan_with_empty_filename(self, temp_directory: Path):
        """测试处理空文件名的情况（系统通常不允许）"""
        # 大多数系统不允许空文件名，此测试验证系统行为
        # 创建一个正常文件确保扫描功能正常
        (temp_directory / "normal.txt").write_text("content")

        result = scan_directory(str(temp_directory))

        assert len(result) == 1
        assert result[0] == "normal.txt"


class TestScanPerformance:
    """测试扫描性能相关场景"""

    def test_scan_many_files(self, temp_directory: Path):
        """测试扫描大量文件"""
        # 创建100个文件
        for i in range(100):
            (temp_directory / f"file_{i:03d}.txt").write_text(f"content {i}")

        result = scan_directory(str(temp_directory))

        assert len(result) == 100
        # 验证所有文件都被找到
        for i in range(100):
            assert any(f"file_{i:03d}.txt" in f for f in result)

    def test_scan_with_mixed_file_types(self, temp_directory: Path, create_test_file):
        """测试扫描混合文件类型"""
        extensions = [".txt", ".py", ".json", ".md", ".csv", ".xml", ".yaml", ".ini"]

        for i, ext in enumerate(extensions):
            create_test_file(f"file{i}{ext}", f"content {i}")

        result = scan_directory(str(temp_directory))

        assert len(result) == len(extensions)
        for ext in extensions:
            assert any(f.endswith(ext) for f in result)
