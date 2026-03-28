"""
备份模块单元测试
测试 load_backup_rules, should_backup, backup_file, backup_files 函数
"""
import json
import os
import shutil

import pytest

from core.backup import load_backup_rules, should_backup, backup_file, backup_files


class TestLoadBackupRules:
    """测试 load_backup_rules 函数"""
    
    @pytest.mark.unit
    def test_load_valid_rules(self, rules_file: str, sample_backup_rules: dict):
        import core.backup as backup_module
        original_path = backup_module.RULES_FILE_PATH
        backup_module.RULES_FILE_PATH = rules_file
        
        try:
            result = load_backup_rules()
            
            assert result == sample_backup_rules
            assert isinstance(result, dict)
        finally:
            backup_module.RULES_FILE_PATH = original_path
    
    @pytest.mark.unit
    def test_load_non_existent_rules(self, temp_dir: str):
        import core.backup as backup_module
        original_path = backup_module.RULES_FILE_PATH
        backup_module.RULES_FILE_PATH = os.path.join(temp_dir, "non_existent.json")
        
        try:
            result = load_backup_rules()
            
            assert result == {}
        finally:
            backup_module.RULES_FILE_PATH = original_path
    
    @pytest.mark.unit
    def test_load_invalid_json(self, temp_dir: str):
        invalid_file = os.path.join(temp_dir, "invalid.json")
        with open(invalid_file, "w") as f:
            f.write("not valid json {{{")
        
        import core.backup as backup_module
        original_path = backup_module.RULES_FILE_PATH
        backup_module.RULES_FILE_PATH = invalid_file
        
        try:
            result = load_backup_rules()
            
            assert result == {}
        finally:
            backup_module.RULES_FILE_PATH = original_path
    
    @pytest.mark.unit
    def test_load_non_dict_rules(self, temp_dir: str):
        non_dict_file = os.path.join(temp_dir, "non_dict.json")
        with open(non_dict_file, "w") as f:
            json.dump(["list", "instead", "of", "dict"], f)
        
        import core.backup as backup_module
        original_path = backup_module.RULES_FILE_PATH
        backup_module.RULES_FILE_PATH = non_dict_file
        
        try:
            result = load_backup_rules()
            
            assert result == {}
        finally:
            backup_module.RULES_FILE_PATH = original_path


class TestShouldBackup:
    """测试 should_backup 函数"""
    
    @pytest.mark.unit
    def test_extension_in_rules_true(self, sample_backup_rules: dict):
        result = should_backup("document.txt", sample_backup_rules)
        assert result is True
    
    @pytest.mark.unit
    def test_extension_in_rules_false(self, sample_backup_rules: dict):
        result = should_backup("debug.log", sample_backup_rules)
        assert result is False
    
    @pytest.mark.unit
    def test_extension_not_in_rules(self, sample_backup_rules: dict):
        result = should_backup("image.png", sample_backup_rules)
        assert result is False
    
    @pytest.mark.unit
    def test_case_insensitive_extension(self, sample_backup_rules: dict):
        result_upper = should_backup("DOCUMENT.TXT", sample_backup_rules)
        result_lower = should_backup("document.txt", sample_backup_rules)
        
        assert result_upper == result_lower
    
    @pytest.mark.unit
    def test_no_extension(self, sample_backup_rules: dict):
        result = should_backup("README", sample_backup_rules)
        assert result is False
    
    @pytest.mark.unit
    def test_multiple_dots(self, sample_backup_rules: dict):
        result = should_backup("archive.tar.gz", sample_backup_rules)
        assert result is False
    
    @pytest.mark.unit
    def test_empty_rules(self):
        result = should_backup("file.txt", {})
        assert result is False
    
    @pytest.mark.unit
    def test_nested_path(self, sample_backup_rules: dict):
        result = should_backup("subfolder/nested/document.txt", sample_backup_rules)
        assert result is True


class TestBackupFile:
    """测试 backup_file 函数"""
    
    @pytest.mark.unit
    def test_backup_single_file_success(
        self,
        temp_input_dir: str,
        temp_output_dir: str,
        sample_backup_rules: dict,
    ):
        test_file = "test.txt"
        source_path = os.path.join(temp_input_dir, test_file)
        with open(source_path, "w") as f:
            f.write("test content")
        
        result = backup_file(
            test_file,
            sample_backup_rules,
            temp_input_dir,
            temp_output_dir,
        )
        
        assert result is True
        
        dest_path = os.path.join(temp_output_dir, test_file)
        assert os.path.exists(dest_path)
        
        with open(dest_path, "r") as f:
            assert f.read() == "test content"
    
    @pytest.mark.unit
    def test_backup_excluded_file(
        self,
        temp_input_dir: str,
        temp_output_dir: str,
        sample_backup_rules: dict,
    ):
        test_file = "debug.log"
        source_path = os.path.join(temp_input_dir, test_file)
        with open(source_path, "w") as f:
            f.write("log content")
        
        result = backup_file(
            test_file,
            sample_backup_rules,
            temp_input_dir,
            temp_output_dir,
        )
        
        assert result is False
        
        dest_path = os.path.join(temp_output_dir, test_file)
        assert not os.path.exists(dest_path)
    
    @pytest.mark.unit
    def test_backup_creates_directory_structure(
        self,
        temp_input_dir: str,
        temp_output_dir: str,
        sample_backup_rules: dict,
    ):
        nested_file = "subfolder/nested/deep.txt"
        source_path = os.path.join(temp_input_dir, nested_file)
        os.makedirs(os.path.dirname(source_path), exist_ok=True)
        with open(source_path, "w") as f:
            f.write("nested content")
        
        result = backup_file(
            nested_file,
            sample_backup_rules,
            temp_input_dir,
            temp_output_dir,
        )
        
        assert result is True
        
        dest_path = os.path.join(temp_output_dir, nested_file)
        assert os.path.exists(dest_path)
    
    @pytest.mark.unit
    def test_backup_overwrites_existing_file(
        self,
        temp_input_dir: str,
        temp_output_dir: str,
        sample_backup_rules: dict,
    ):
        test_file = "overwrite.txt"
        
        source_path = os.path.join(temp_input_dir, test_file)
        with open(source_path, "w") as f:
            f.write("new content")
        
        dest_path = os.path.join(temp_output_dir, test_file)
        os.makedirs(os.path.dirname(dest_path), exist_ok=True)
        with open(dest_path, "w") as f:
            f.write("old content")
        
        result = backup_file(
            test_file,
            sample_backup_rules,
            temp_input_dir,
            temp_output_dir,
        )
        
        assert result is True
        
        with open(dest_path, "r") as f:
            assert f.read() == "new content"
    
    @pytest.mark.unit
    def test_backup_non_existent_source(
        self,
        temp_input_dir: str,
        temp_output_dir: str,
        sample_backup_rules: dict,
    ):
        result = backup_file(
            "non_existent.txt",
            sample_backup_rules,
            temp_input_dir,
            temp_output_dir,
        )
        
        assert result is False
    
    @pytest.mark.unit
    def test_backup_preserves_metadata(
        self,
        temp_input_dir: str,
        temp_output_dir: str,
        sample_backup_rules: dict,
    ):
        test_file = "metadata.txt"
        source_path = os.path.join(temp_input_dir, test_file)
        with open(source_path, "w") as f:
            f.write("content with metadata")
        
        import time
        time.sleep(0.1)
        
        result = backup_file(
            test_file,
            sample_backup_rules,
            temp_input_dir,
            temp_output_dir,
        )
        
        assert result is True
        
        dest_path = os.path.join(temp_output_dir, test_file)
        source_stat = os.stat(source_path)
        dest_stat = os.stat(dest_path)
        
        assert source_stat.st_size == dest_stat.st_size


class TestBackupFiles:
    """测试 backup_files 函数"""
    
    @pytest.mark.unit
    def test_backup_multiple_files(
        self,
        temp_input_dir: str,
        temp_output_dir: str,
        sample_backup_rules: dict,
    ):
        files = {
            "doc1.txt": "content 1",
            "doc2.txt": "content 2",
            "script.py": "print('hello')",
        }
        
        for filename, content in files.items():
            with open(os.path.join(temp_input_dir, filename), "w") as f:
                f.write(content)
        
        file_list = list(files.keys())
        result = backup_files(
            file_list,
            sample_backup_rules,
            temp_input_dir,
            temp_output_dir,
        )
        
        assert len(result) == 3
        assert "doc1.txt" in result
        assert "doc2.txt" in result
        assert "script.py" in result
    
    @pytest.mark.unit
    def test_backup_mixed_rules(
        self,
        temp_input_dir: str,
        temp_output_dir: str,
        sample_backup_rules: dict,
    ):
        files = {
            "include.txt": "should be backed up",
            "exclude.log": "should not be backed up",
            "include.py": "should be backed up",
            "exclude.tmp": "should not be backed up",
        }
        
        for filename, content in files.items():
            with open(os.path.join(temp_input_dir, filename), "w") as f:
                f.write(content)
        
        file_list = list(files.keys())
        result = backup_files(
            file_list,
            sample_backup_rules,
            temp_input_dir,
            temp_output_dir,
        )
        
        assert len(result) == 2
        assert "include.txt" in result
        assert "include.py" in result
        assert "exclude.log" not in result
        assert "exclude.tmp" not in result
    
    @pytest.mark.unit
    def test_backup_empty_file_list(
        self,
        temp_input_dir: str,
        temp_output_dir: str,
        sample_backup_rules: dict,
    ):
        result = backup_files(
            [],
            sample_backup_rules,
            temp_input_dir,
            temp_output_dir,
        )
        
        assert result == []
    
    @pytest.mark.unit
    def test_backup_preserves_directory_structure(
        self,
        temp_input_dir: str,
        temp_output_dir: str,
        sample_backup_rules: dict,
    ):
        files = {
            "root.txt": "root content",
            "level1/file1.txt": "level1 content",
            "level1/level2/file2.txt": "level2 content",
        }
        
        for file_path, content in files.items():
            full_path = os.path.join(temp_input_dir, file_path)
            os.makedirs(os.path.dirname(full_path), exist_ok=True)
            with open(full_path, "w") as f:
                f.write(content)
        
        file_list = list(files.keys())
        result = backup_files(
            file_list,
            sample_backup_rules,
            temp_input_dir,
            temp_output_dir,
        )
        
        assert len(result) == 3
        
        for file_path in files.keys():
            dest_path = os.path.join(temp_output_dir, file_path)
            assert os.path.exists(dest_path), f"File {file_path} should exist in output"
    
    @pytest.mark.unit
    def test_backup_with_special_characters(
        self,
        temp_input_dir: str,
        temp_output_dir: str,
        sample_backup_rules: dict,
    ):
        files = {
            "file with spaces.txt": "spaces content",
            "file-with-dashes.txt": "dashes content",
        }
        
        for filename, content in files.items():
            with open(os.path.join(temp_input_dir, filename), "w") as f:
                f.write(content)
        
        file_list = list(files.keys())
        result = backup_files(
            file_list,
            sample_backup_rules,
            temp_input_dir,
            temp_output_dir,
        )
        
        assert len(result) == 2


class TestBackupIntegration:
    """测试备份功能的集成场景"""
    
    @pytest.mark.integration
    def test_full_backup_workflow(
        self,
        test_files_for_backup: dict,
        temp_input_dir: str,
        temp_output_dir: str,
        sample_backup_rules: dict,
    ):
        from core.scanner import scan_directory
        
        all_files = scan_directory(temp_input_dir)
        
        backed_up = backup_files(
            all_files,
            sample_backup_rules,
            temp_input_dir,
            temp_output_dir,
        )
        
        expected_backups = [
            "document.txt",
            "script.py",
            "data.json",
            "readme.md",
            "subfolder/nested.txt",
            "subfolder/config.json",
        ]
        
        assert len(backed_up) == len(expected_backups)
        
        for file_path in expected_backups:
            dest_path = os.path.join(temp_output_dir, file_path)
            assert os.path.exists(dest_path), f"File {file_path} should be backed up"
    
    @pytest.mark.integration
    def test_backup_with_rules_file(
        self,
        temp_input_dir: str,
        temp_output_dir: str,
        rules_file: str,
    ):
        test_files = {
            "test.txt": "text content",
            "test.log": "log content",
        }
        
        for filename, content in test_files.items():
            with open(os.path.join(temp_input_dir, filename), "w") as f:
                f.write(content)
        
        import core.backup as backup_module
        original_path = backup_module.RULES_FILE_PATH
        backup_module.RULES_FILE_PATH = rules_file
        
        try:
            rules = load_backup_rules()
            result = backup_files(
                list(test_files.keys()),
                rules,
                temp_input_dir,
                temp_output_dir,
            )
            
            assert "test.txt" in result
            assert "test.log" not in result
        finally:
            backup_module.RULES_FILE_PATH = original_path
