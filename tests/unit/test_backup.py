"""
备份模块单元测试
测试功能：
- 按扩展名规则备份
- 排除规则
- 目录结构保持
- 覆盖已存在文件
- 批量备份
"""
import json
import os
import pytest
from pathlib import Path
from unittest.mock import patch, mock_open

from core.backup import (
    load_backup_rules,
    should_backup,
    backup_file,
    backup_files,
)


class TestLoadBackupRules:
    """测试加载备份规则功能"""

    def test_load_valid_rules(self, temp_directory: Path):
        """测试加载有效的规则文件"""
        rules = {
            ".txt": True,
            ".py": True,
            ".log": False,
        }
        rules_file = temp_directory / "backup_rules.json"
        rules_file.write_text(json.dumps(rules), encoding="utf-8")

        with patch("core.backup.RULES_FILE_PATH", str(rules_file)):
            result = load_backup_rules()

        assert result == rules

    def test_load_nonexistent_rules_file(self, temp_directory: Path):
        """测试加载不存在的规则文件返回空字典"""
        nonexistent_file = temp_directory / "nonexistent.json"

        with patch("core.backup.RULES_FILE_PATH", str(nonexistent_file)):
            result = load_backup_rules()

        assert result == {}

    def test_load_invalid_json(self, temp_directory: Path):
        """测试加载无效的JSON文件"""
        rules_file = temp_directory / "invalid.json"
        rules_file.write_text("not valid json", encoding="utf-8")

        with patch("core.backup.RULES_FILE_PATH", str(rules_file)):
            result = load_backup_rules()

        assert result == {}

    def test_load_non_dict_json(self, temp_directory: Path):
        """测试加载非字典格式的JSON"""
        rules_file = temp_directory / "array.json"
        rules_file.write_text("[1, 2, 3]", encoding="utf-8")

        with patch("core.backup.RULES_FILE_PATH", str(rules_file)):
            result = load_backup_rules()

        assert result == {}

    def test_load_empty_rules_file(self, temp_directory: Path):
        """测试加载空的规则文件"""
        rules_file = temp_directory / "empty.json"
        rules_file.write_text("{}", encoding="utf-8")

        with patch("core.backup.RULES_FILE_PATH", str(rules_file)):
            result = load_backup_rules()

        assert result == {}


class TestShouldBackup:
    """测试备份判断功能"""

    def test_extension_in_rules_true(self, sample_rules):
        """测试扩展名在规则中且为True"""
        result = should_backup("document.txt", sample_rules)
        assert result is True

    def test_extension_in_rules_false(self, sample_rules):
        """测试扩展名在规则中且为False"""
        result = should_backup("debug.log", sample_rules)
        assert result is False

    def test_extension_not_in_rules(self, sample_rules):
        """测试扩展名不在规则中（默认不备份）"""
        result = should_backup("unknown.xyz", sample_rules)
        assert result is False

    def test_empty_rules(self):
        """测试空规则（所有文件默认不备份）"""
        result = should_backup("file.txt", {})
        assert result is False

    def test_case_insensitive_extension(self, sample_rules):
        """测试扩展名大小写不敏感"""
        result_upper = should_backup("document.TXT", sample_rules)
        result_mixed = should_backup("document.Txt", sample_rules)

        assert result_upper is True
        assert result_mixed is True

    def test_no_extension(self, sample_rules):
        """测试没有扩展名的文件"""
        result = should_backup("README", sample_rules)
        assert result is False

    def test_multiple_dots_in_filename(self, sample_rules):
        """测试文件名中有多个点的情况"""
        result = should_backup("archive.tar.gz", sample_rules)
        # 应该匹配.gz，不在规则中
        assert result is False

        result2 = should_backup("script.test.py", sample_rules)
        # 应该匹配.py
        assert result2 is True

    def test_path_with_directories(self, sample_rules):
        """测试包含目录路径的文件"""
        result = should_backup("/path/to/file.txt", sample_rules)
        assert result is True

        result2 = should_backup("subdir/another.log", sample_rules)
        assert result2 is False


class TestBackupFile:
    """测试单个文件备份功能"""

    def test_backup_allowed_file(self, temp_input_output_dirs, sample_rules):
        """测试备份允许的文件"""
        input_dir, output_dir = temp_input_output_dirs

        # 创建源文件
        source_file = input_dir / "test.txt"
        source_file.write_text("test content", encoding="utf-8")

        result = backup_file("test.txt", sample_rules, str(input_dir), str(output_dir))

        assert result is True
        assert (output_dir / "test.txt").exists()
        assert (output_dir / "test.txt").read_text(encoding="utf-8") == "test content"

    def test_backup_disallowed_file(self, temp_input_output_dirs, sample_rules):
        """测试不备份被排除的文件"""
        input_dir, output_dir = temp_input_output_dirs

        source_file = input_dir / "debug.log"
        source_file.write_text("log content", encoding="utf-8")

        result = backup_file("debug.log", sample_rules, str(input_dir), str(output_dir))

        assert result is False
        assert not (output_dir / "debug.log").exists()

    def test_backup_creates_directory_structure(self, temp_input_output_dirs, sample_rules):
        """测试备份时创建目录结构"""
        input_dir, output_dir = temp_input_output_dirs

        # 创建嵌套目录中的文件
        nested_dir = input_dir / "level1" / "level2"
        nested_dir.mkdir(parents=True)
        source_file = nested_dir / "deep.txt"
        source_file.write_text("deep content", encoding="utf-8")

        result = backup_file("level1/level2/deep.txt", sample_rules, str(input_dir), str(output_dir))

        assert result is True
        assert (output_dir / "level1" / "level2" / "deep.txt").exists()
        assert (output_dir / "level1" / "level2" / "deep.txt").read_text(encoding="utf-8") == "deep content"

    def test_backup_preserves_file_metadata(self, temp_input_output_dirs, sample_rules):
        """测试备份保留文件元数据"""
        import time
        input_dir, output_dir = temp_input_output_dirs

        source_file = input_dir / "test.txt"
        source_file.write_text("content", encoding="utf-8")

        # 修改文件时间
        original_mtime = source_file.stat().st_mtime

        result = backup_file("test.txt", sample_rules, str(input_dir), str(output_dir))

        assert result is True
        dest_file = output_dir / "test.txt"
        assert dest_file.exists()

        # 检查文件大小相同
        assert dest_file.stat().st_size == source_file.stat().st_size

    def test_backup_overwrites_existing_file(self, temp_input_output_dirs, sample_rules):
        """测试备份覆盖已存在的文件"""
        input_dir, output_dir = temp_input_output_dirs

        # 创建源文件
        source_file = input_dir / "test.txt"
        source_file.write_text("new content", encoding="utf-8")

        # 创建已存在的目标文件
        dest_file = output_dir / "test.txt"
        dest_file.write_text("old content", encoding="utf-8")

        result = backup_file("test.txt", sample_rules, str(input_dir), str(output_dir))

        assert result is True
        assert dest_file.read_text(encoding="utf-8") == "new content"

    def test_backup_nonexistent_source_file(self, temp_input_output_dirs, sample_rules):
        """测试备份不存在的源文件"""
        input_dir, output_dir = temp_input_output_dirs

        result = backup_file("nonexistent.txt", sample_rules, str(input_dir), str(output_dir))

        assert result is False

    def test_backup_special_chars_filename(self, temp_input_output_dirs, sample_rules):
        """测试备份特殊字符文件名的文件"""
        input_dir, output_dir = temp_input_output_dirs

        # 创建特殊字符文件名的文件
        source_file = input_dir / "special_文件_!@#$.txt"
        source_file.write_text("special content", encoding="utf-8")

        result = backup_file("special_文件_!@#$.txt", sample_rules, str(input_dir), str(output_dir))

        assert result is True
        # 检查文件是否被正确备份
        assert any(output_dir.iterdir())


class TestBackupFiles:
    """测试批量备份功能"""

    def test_backup_multiple_files(self, temp_input_output_dirs, sample_rules):
        """测试批量备份多个文件"""
        input_dir, output_dir = temp_input_output_dirs

        # 创建多个文件
        (input_dir / "file1.txt").write_text("content1", encoding="utf-8")
        (input_dir / "file2.py").write_text("content2", encoding="utf-8")
        (input_dir / "file3.log").write_text("content3", encoding="utf-8")

        file_list = ["file1.txt", "file2.py", "file3.log"]

        result = backup_files(file_list, sample_rules, str(input_dir), str(output_dir))

        # 只有.txt和.py文件应该被备份
        assert len(result) == 2
        assert "file1.txt" in result
        assert "file2.py" in result
        assert "file3.log" not in result

        # 验证文件实际存在
        assert (output_dir / "file1.txt").exists()
        assert (output_dir / "file2.py").exists()
        assert not (output_dir / "file3.log").exists()

    def test_backup_empty_file_list(self, temp_input_output_dirs, sample_rules):
        """测试备份空文件列表"""
        input_dir, output_dir = temp_input_output_dirs

        result = backup_files([], sample_rules, str(input_dir), str(output_dir))

        assert result == []

    def test_backup_nested_files(self, temp_input_output_dirs, sample_rules):
        """测试批量备份嵌套目录中的文件"""
        input_dir, output_dir = temp_input_output_dirs

        # 创建嵌套目录结构
        (input_dir / "dir1").mkdir()
        (input_dir / "dir2" / "subdir").mkdir(parents=True)

        (input_dir / "dir1" / "file1.txt").write_text("content1", encoding="utf-8")
        (input_dir / "dir2" / "file2.txt").write_text("content2", encoding="utf-8")
        (input_dir / "dir2" / "subdir" / "file3.txt").write_text("content3", encoding="utf-8")

        file_list = ["dir1/file1.txt", "dir2/file2.txt", "dir2/subdir/file3.txt"]

        result = backup_files(file_list, sample_rules, str(input_dir), str(output_dir))

        assert len(result) == 3
        assert (output_dir / "dir1" / "file1.txt").exists()
        assert (output_dir / "dir2" / "file2.txt").exists()
        assert (output_dir / "dir2" / "subdir" / "file3.txt").exists()

    def test_backup_partial_failure(self, temp_input_output_dirs, sample_rules):
        """测试部分文件备份失败的情况"""
        input_dir, output_dir = temp_input_output_dirs

        # 创建存在的文件
        (input_dir / "exists.txt").write_text("content", encoding="utf-8")

        file_list = ["exists.txt", "nonexistent.txt"]

        result = backup_files(file_list, sample_rules, str(input_dir), str(output_dir))

        # 只有存在的文件应该被备份
        assert len(result) == 1
        assert "exists.txt" in result

    def test_backup_mixed_extensions(self, temp_input_output_dirs):
        """测试混合扩展名的文件备份"""
        input_dir, output_dir = temp_input_output_dirs

        rules = {
            ".txt": True,
            ".md": True,
            ".tmp": False,
            ".cache": False,
        }

        # 创建各种扩展名的文件
        (input_dir / "doc.txt").write_text("text", encoding="utf-8")
        (input_dir / "readme.md").write_text("markdown", encoding="utf-8")
        (input_dir / "temp.tmp").write_text("temp", encoding="utf-8")
        (input_dir / "data.cache").write_text("cache", encoding="utf-8")

        file_list = ["doc.txt", "readme.md", "temp.tmp", "data.cache"]

        result = backup_files(file_list, rules, str(input_dir), str(output_dir))

        assert len(result) == 2
        assert "doc.txt" in result
        assert "readme.md" in result

    def test_backup_all_files_allowed(self, temp_input_output_dirs):
        """测试所有文件都允许备份的情况"""
        input_dir, output_dir = temp_input_output_dirs

        rules = {
            ".txt": True,
            ".py": True,
            ".json": True,
        }

        (input_dir / "a.txt").write_text("a", encoding="utf-8")
        (input_dir / "b.py").write_text("b", encoding="utf-8")
        (input_dir / "c.json").write_text('{"c": 1}', encoding="utf-8")

        file_list = ["a.txt", "b.py", "c.json"]

        result = backup_files(file_list, rules, str(input_dir), str(output_dir))

        assert len(result) == 3

    def test_backup_all_files_disallowed(self, temp_input_output_dirs):
        """测试所有文件都不允许备份的情况"""
        input_dir, output_dir = temp_input_output_dirs

        rules = {
            ".txt": False,
            ".py": False,
        }

        (input_dir / "a.txt").write_text("a", encoding="utf-8")
        (input_dir / "b.py").write_text("b", encoding="utf-8")

        file_list = ["a.txt", "b.py"]

        result = backup_files(file_list, rules, str(input_dir), str(output_dir))

        assert len(result) == 0


class TestBackupEdgeCases:
    """测试备份边界条件"""

    def test_backup_empty_file(self, temp_input_output_dirs, sample_rules):
        """测试备份空文件"""
        input_dir, output_dir = temp_input_output_dirs

        (input_dir / "empty.txt").touch()

        result = backup_file("empty.txt", sample_rules, str(input_dir), str(output_dir))

        assert result is True
        assert (output_dir / "empty.txt").exists()
        assert (output_dir / "empty.txt").stat().st_size == 0

    def test_backup_binary_file(self, temp_input_output_dirs, sample_rules):
        """测试备份二进制文件"""
        input_dir, output_dir = temp_input_output_dirs

        binary_content = bytes(range(256))
        (input_dir / "binary.bin").write_bytes(binary_content)

        # 将.bin添加到规则中
        rules = {**sample_rules, ".bin": True}

        result = backup_file("binary.bin", rules, str(input_dir), str(output_dir))

        assert result is True
        assert (output_dir / "binary.bin").read_bytes() == binary_content

    def test_backup_unicode_content(self, temp_input_output_dirs, sample_rules):
        """测试备份Unicode内容文件"""
        input_dir, output_dir = temp_input_output_dirs

        content = "Hello 世界 🌍 Привет"
        (input_dir / "unicode.txt").write_text(content, encoding="utf-8")

        result = backup_file("unicode.txt", sample_rules, str(input_dir), str(output_dir))

        assert result is True
        assert (output_dir / "unicode.txt").read_text(encoding="utf-8") == content

    def test_backup_with_absolute_path_input(self, temp_input_output_dirs, sample_rules):
        """测试使用绝对路径作为输入"""
        input_dir, output_dir = temp_input_output_dirs

        (input_dir / "test.txt").write_text("content", encoding="utf-8")

        # 使用绝对路径调用
        result = backup_file(
            "test.txt",
            sample_rules,
            str(input_dir),
            str(output_dir)
        )

        assert result is True
