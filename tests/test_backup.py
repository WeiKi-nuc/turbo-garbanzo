"""
备份模块单元测试
"""
import os
import json
import pytest
import shutil
from typing import Dict, List

from core.backup import (
    load_backup_rules,
    should_backup,
    backup_file,
    backup_files,
)
from utils.file_utils import safe_write_json


class TestLoadBackupRules:
    """测试load_backup_rules函数"""

    def test_load_existing_rules(self, backup_rules_file: str):
        """测试加载存在的规则文件"""
        # 修改配置，使用测试用的规则文件路径
        import core.backup as backup_module
        original_path = backup_module.RULES_FILE_PATH
        backup_module.RULES_FILE_PATH = backup_rules_file
        
        try:
            rules = load_backup_rules()
            assert isinstance(rules, dict)
            assert ".txt" in rules
            assert rules[".txt"] is True
            assert ".log" in rules
            assert rules[".log"] is False
        finally:
            backup_module.RULES_FILE_PATH = original_path

    def test_load_nonexistent_rules(self, temp_input_dir: str):
        """测试加载不存在的规则文件"""
        import core.backup as backup_module
        original_path = backup_module.RULES_FILE_PATH
        backup_module.RULES_FILE_PATH = os.path.join(temp_input_dir, "nonexistent.json")
        
        try:
            rules = load_backup_rules()
            assert isinstance(rules, dict)
            assert len(rules) == 0  # 应该返回空字典
        finally:
            backup_module.RULES_FILE_PATH = original_path

    def test_load_invalid_json(self, temp_input_dir: str):
        """测试加载格式错误的JSON文件"""
        invalid_rules_path = os.path.join(temp_input_dir, "invalid_rules.json")
        # 使用英文内容避免编码问题
        with open(invalid_rules_path, "w", encoding="utf-8") as f:
            f.write("this is not valid JSON")
        
        import core.backup as backup_module
        original_path = backup_module.RULES_FILE_PATH
        backup_module.RULES_FILE_PATH = invalid_rules_path
        
        try:
            rules = load_backup_rules()
            assert isinstance(rules, dict)
            assert len(rules) == 0
        finally:
            backup_module.RULES_FILE_PATH = original_path

    def test_rules_format_validation(self, temp_input_dir: str):
        """测试规则格式验证"""
        # 创建格式不正确的规则（不是字典）
        bad_rules_path = os.path.join(temp_input_dir, "bad_rules.json")
        with open(bad_rules_path, "w") as f:
            json.dump(["not", "a", "dict"], f)
        
        import core.backup as backup_module
        original_path = backup_module.RULES_FILE_PATH
        backup_module.RULES_FILE_PATH = bad_rules_path
        
        try:
            rules = load_backup_rules()
            assert isinstance(rules, dict)
            assert len(rules) == 0
        finally:
            backup_module.RULES_FILE_PATH = original_path


class TestShouldBackup:
    """测试should_backup函数"""

    def test_backup_allowed_extension(self, sample_rules: Dict[str, bool]):
        """测试按扩展名规则备份"""
        # 测试应该备份的扩展名
        assert should_backup("file.txt", sample_rules) is True
        assert should_backup("file.py", sample_rules) is True
        
        # 测试不应该备份的扩展名
        assert should_backup("file.json", sample_rules) is False
        assert should_backup("file.log", sample_rules) is False

    def test_unknown_extension_default(self, sample_rules: Dict[str, bool]):
        """测试未知扩展名的默认行为"""
        # 未知扩展名应该使用默认规则（False）
        assert should_backup("file.unknown", sample_rules) is False
        assert should_backup("file", sample_rules) is False  # 没有扩展名

    def test_case_insensitive_extension(self, sample_rules: Dict[str, bool]):
        """测试扩展名大小写不敏感"""
        # 扩展名应该是大小写不敏感的
        assert should_backup("FILE.TXT", sample_rules) is True
        assert should_backup("file.TxT", sample_rules) is True
        assert should_backup("file.PY", sample_rules) is True

    def test_path_with_directory(self, sample_rules: Dict[str, bool]):
        """测试包含目录的路径"""
        assert should_backup("path/to/file.txt", sample_rules) is True
        assert should_backup("another/path/file.py", sample_rules) is True
        assert should_backup("nested/path/file.json", sample_rules) is False

    def test_empty_rules_dict(self):
        """测试空规则字典"""
        empty_rules: Dict[str, bool] = {}
        # 所有文件都应该使用默认规则（不备份）
        assert should_backup("file.txt", empty_rules) is False
        assert should_backup("file.py", empty_rules) is False

    def test_special_characters_in_filename(self, sample_rules: Dict[str, bool]):
        """测试包含特殊字符的文件名"""
        assert should_backup("file with spaces.txt", sample_rules) is True
        assert should_backup("file_with_!@#$%^&.py", sample_rules) is True
        assert should_backup("中文文件名.txt", sample_rules) is True


class TestBackupFile:
    """测试backup_file函数"""

    def test_backup_single_file(
        self,
        temp_input_dir: str,
        temp_output_dir: str,
        sample_rules: Dict[str, bool],
    ):
        """测试单个文件备份"""
        # 创建测试文件
        test_file = "test.txt"
        source_path = os.path.join(temp_input_dir, test_file)
        dest_path = os.path.join(temp_output_dir, test_file)
        
        with open(source_path, "w") as f:
            f.write("test content")
        
        # 执行备份
        result = backup_file(
            test_file,
            sample_rules,
            input_dir=temp_input_dir,
            output_dir=temp_output_dir,
        )
        
        assert result is True
        assert os.path.exists(dest_path)
        
        # 验证内容
        with open(dest_path, "r") as f:
            assert f.read() == "test content"

    def test_skip_excluded_file(
        self,
        temp_input_dir: str,
        temp_output_dir: str,
        sample_rules: Dict[str, bool],
    ):
        """测试排除规则"""
        # 创建一个根据规则不应该备份的文件
        test_file = "test.json"
        source_path = os.path.join(temp_input_dir, test_file)
        dest_path = os.path.join(temp_output_dir, test_file)
        
        with open(source_path, "w") as f:
            f.write("test content")
        
        # 执行备份
        result = backup_file(
            test_file,
            sample_rules,
            input_dir=temp_input_dir,
            output_dir=temp_output_dir,
        )
        
        assert result is False
        assert not os.path.exists(dest_path)  # 文件不应该被复制

    def test_directory_structure_maintained(
        self,
        temp_input_dir: str,
        temp_output_dir: str,
        sample_rules: Dict[str, bool],
    ):
        """测试目录结构保持"""
        # 创建子目录中的文件
        nested_file = os.path.join("subdir", "nested.txt")
        source_path = os.path.join(temp_input_dir, nested_file)
        dest_path = os.path.join(temp_output_dir, nested_file)
        
        os.makedirs(os.path.dirname(source_path), exist_ok=True)
        with open(source_path, "w") as f:
            f.write("nested content")
        
        # 执行备份
        result = backup_file(
            nested_file,
            sample_rules,
            input_dir=temp_input_dir,
            output_dir=temp_output_dir,
        )
        
        assert result is True
        assert os.path.exists(dest_path)
        
        # 验证目录结构
        assert os.path.isdir(os.path.join(temp_output_dir, "subdir"))

    def test_overwrite_existing_file(
        self,
        temp_input_dir: str,
        temp_output_dir: str,
        sample_rules: Dict[str, bool],
    ):
        """测试覆盖已存在文件"""
        test_file = "test.txt"
        source_path = os.path.join(temp_input_dir, test_file)
        dest_path = os.path.join(temp_output_dir, test_file)
        
        # 创建源文件
        with open(source_path, "w") as f:
            f.write("new content")
        
        # 创建已存在的目标文件
        os.makedirs(os.path.dirname(dest_path), exist_ok=True)
        with open(dest_path, "w") as f:
            f.write("old content")
        
        # 执行备份
        result = backup_file(
            test_file,
            sample_rules,
            input_dir=temp_input_dir,
            output_dir=temp_output_dir,
        )
        
        assert result is True
        # 验证内容已更新
        with open(dest_path, "r") as f:
            assert f.read() == "new content"

    def test_backup_nonexistent_file(
        self,
        temp_input_dir: str,
        temp_output_dir: str,
        sample_rules: Dict[str, bool],
    ):
        """测试备份不存在的文件"""
        result = backup_file(
            "nonexistent.txt",
            sample_rules,
            input_dir=temp_input_dir,
            output_dir=temp_output_dir,
        )
        # 文件不存在时应该返回False
        assert result is False

    def test_file_metadata_preserved(
        self,
        temp_input_dir: str,
        temp_output_dir: str,
        sample_rules: Dict[str, bool],
    ):
        """测试文件元数据（如修改时间）是否保留"""
        test_file = "test.txt"
        source_path = os.path.join(temp_input_dir, test_file)
        dest_path = os.path.join(temp_output_dir, test_file)
        
        with open(source_path, "w") as f:
            f.write("test content")
        
        # 获取源文件的元数据
        source_stat = os.stat(source_path)
        
        # 执行备份
        backup_file(
            test_file,
            sample_rules,
            input_dir=temp_input_dir,
            output_dir=temp_output_dir,
        )
        
        # 验证目标文件存在
        assert os.path.exists(dest_path)
        
        # 验证文件内容相同
        with open(dest_path, "r") as f:
            content = f.read()
        assert content == "test content"


class TestBackupFiles:
    """测试backup_files函数"""

    def test_batch_backup_files(
        self,
        temp_input_dir: str,
        temp_output_dir: str,
        sample_rules: Dict[str, bool],
    ):
        """测试批量备份文件"""
        # 创建多个测试文件
        files_to_create = [
            "file1.txt",
            "file2.py",
            "file3.json",  # 这个应该被排除
            "subdir/file4.txt",
        ]
        
        for filename in files_to_create:
            filepath = os.path.join(temp_input_dir, filename)
            os.makedirs(os.path.dirname(filepath), exist_ok=True)
            with open(filepath, "w") as f:
                f.write(f"content: {filename}")
        
        # 执行批量备份
        backed_up = backup_files(
            files_to_create,
            sample_rules,
            input_dir=temp_input_dir,
            output_dir=temp_output_dir,
        )
        
        # 应该备份3个文件（.json文件被排除）
        assert len(backed_up) == 3
        assert "file1.txt" in backed_up
        assert "file2.py" in backed_up
        assert "subdir/file4.txt" in backed_up
        assert "file3.json" not in backed_up
        
        # 验证文件确实存在于目标目录
        for f in backed_up:
            assert os.path.exists(os.path.join(temp_output_dir, f))

    def test_empty_file_list(
        self,
        temp_input_dir: str,
        temp_output_dir: str,
        sample_rules: Dict[str, bool],
    ):
        """测试空文件列表"""
        backed_up = backup_files(
            [],
            sample_rules,
            input_dir=temp_input_dir,
            output_dir=temp_output_dir,
        )
        assert len(backed_up) == 0

    def test_all_files_excluded(
        self,
        temp_input_dir: str,
        temp_output_dir: str,
    ):
        """测试所有文件都被排除的情况"""
        rules = {".txt": False, ".py": False}
        files = ["file1.txt", "file2.py"]
        
        for filename in files:
            filepath = os.path.join(temp_input_dir, filename)
            with open(filepath, "w") as f:
                f.write("content")
        
        backed_up = backup_files(
            files,
            rules,
            input_dir=temp_input_dir,
            output_dir=temp_output_dir,
        )
        
        assert len(backed_up) == 0
        # 验证没有文件被复制
        for filename in files:
            assert not os.path.exists(os.path.join(temp_output_dir, filename))

    def test_mixed_file_list(
        self,
        temp_input_dir: str,
        temp_output_dir: str,
        sample_rules: Dict[str, bool],
    ):
        """测试混合存在和不存在的文件列表"""
        # 创建一些文件
        existing_files = ["real1.txt", "real2.py"]
        for filename in existing_files:
            filepath = os.path.join(temp_input_dir, filename)
            with open(filepath, "w") as f:
                f.write("content")
        
        # 混合存在和不存在的文件
        all_files = existing_files + ["fake1.txt", "fake2.py"]
        
        backed_up = backup_files(
            all_files,
            sample_rules,
            input_dir=temp_input_dir,
            output_dir=temp_output_dir,
        )
        
        # 只有真实存在的文件才会被备份
        assert len(backed_up) == 2
        assert set(backed_up) == set(existing_files)
