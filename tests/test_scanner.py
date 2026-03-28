"""
目录扫描模块单元测试
测试 scan_directory, get_absolute_path, get_relative_path 函数
"""
import os

import pytest

from core.scanner import scan_directory, get_absolute_path, get_relative_path


class TestScanDirectory:
    """测试 scan_directory 函数"""
    
    @pytest.mark.unit
    def test_scan_empty_directory(self, empty_dir: str):
        result = scan_directory(empty_dir)
        assert result == []
        assert isinstance(result, list)
    
    @pytest.mark.unit
    def test_scan_single_file(self, temp_dir: str):
        test_file = os.path.join(temp_dir, "test.txt")
        with open(test_file, "w") as f:
            f.write("test content")
        
        result = scan_directory(temp_dir)
        
        assert len(result) == 1
        assert "test.txt" in result
    
    @pytest.mark.unit
    def test_scan_multiple_files(self, temp_dir: str):
        files = ["file1.txt", "file2.py", "file3.json"]
        for filename in files:
            file_path = os.path.join(temp_dir, filename)
            with open(file_path, "w") as f:
                f.write(f"content of {filename}")
        
        result = scan_directory(temp_dir)
        
        assert len(result) == 3
        for filename in files:
            assert filename in result
    
    @pytest.mark.unit
    def test_scan_multi_level_directory(self, multi_level_dir: str):
        result = scan_directory(multi_level_dir)
        
        assert len(result) == 6
        
        expected_files = [
            "root.txt",
            "level1/file1.txt",
            "level1/level2/file2.txt",
            "level1/level2/level3/file3.txt",
            "level1/data.json",
            "level1/level2/script.py",
        ]
        
        for expected in expected_files:
            normalized_expected = expected.replace("/", os.sep)
            assert any(
                f.replace("/", os.sep) == normalized_expected for f in result
            ), f"Expected file {expected} not found in result"
    
    @pytest.mark.unit
    def test_scan_special_characters_filenames(self, special_chars_dir: str):
        result = scan_directory(special_chars_dir)
        
        assert len(result) == 6
        
        expected_names = [
            "file with spaces.txt",
            "file-with-dashes.txt",
            "file_with_underscores.txt",
            "file.multiple.dots.txt",
            "UPPERCASE.TXT",
            "MixedCase.Txt",
        ]
        
        for expected in expected_names:
            assert expected in result, f"Expected file {expected} not found"
    
    @pytest.mark.unit
    def test_scan_returns_relative_paths(self, temp_dir: str):
        test_file = os.path.join(temp_dir, "test.txt")
        with open(test_file, "w") as f:
            f.write("test")
        
        result = scan_directory(temp_dir)
        
        for file_path in result:
            assert not os.path.isabs(file_path), f"Path {file_path} should be relative"
    
    @pytest.mark.unit
    def test_scan_non_existent_directory(self):
        result = scan_directory("/non/existent/directory/path")
        assert result == []
    
    @pytest.mark.unit
    def test_scan_with_subdirectories(self, temp_dir: str):
        subdir1 = os.path.join(temp_dir, "subdir1")
        subdir2 = os.path.join(temp_dir, "subdir2")
        os.makedirs(subdir1)
        os.makedirs(subdir2)
        
        files = {
            "root.txt": temp_dir,
            "sub1.txt": subdir1,
            "sub2.txt": subdir2,
        }
        
        for filename, directory in files.items():
            with open(os.path.join(directory, filename), "w") as f:
                f.write("content")
        
        result = scan_directory(temp_dir)
        
        assert len(result) == 3
        assert "root.txt" in result
        assert any("subdir1" in f and "sub1.txt" in f for f in result)
        assert any("subdir2" in f and "sub2.txt" in f for f in result)


class TestGetAbsolutePath:
    """测试 get_absolute_path 函数"""
    
    @pytest.mark.unit
    def test_simple_relative_path(self, temp_dir: str):
        relative = "file.txt"
        result = get_absolute_path(relative, temp_dir)
        expected = os.path.join(temp_dir, "file.txt")
        assert result == expected
    
    @pytest.mark.unit
    def test_nested_relative_path(self, temp_dir: str):
        relative = "subdir/nested/file.txt"
        result = get_absolute_path(relative, temp_dir)
        expected = os.path.join(temp_dir, "subdir", "nested", "file.txt")
        assert os.path.normpath(result) == os.path.normpath(expected)
    
    @pytest.mark.unit
    def test_path_with_backslashes(self, temp_dir: str):
        relative = "folder\\file.txt"
        result = get_absolute_path(relative, temp_dir)
        assert temp_dir in result
        assert "file.txt" in result
    
    @pytest.mark.unit
    def test_empty_relative_path(self, temp_dir: str):
        relative = ""
        result = get_absolute_path(relative, temp_dir)
        assert result == temp_dir + os.sep or result == temp_dir
    
    @pytest.mark.unit
    def test_result_is_absolute(self, temp_dir: str):
        relative = "some/file.txt"
        result = get_absolute_path(relative, temp_dir)
        assert os.path.isabs(result)


class TestGetRelativePath:
    """测试 get_relative_path 函数"""
    
    @pytest.mark.unit
    def test_simple_absolute_path(self, temp_dir: str):
        absolute = os.path.join(temp_dir, "file.txt")
        result = get_relative_path(absolute, temp_dir)
        assert result == "file.txt"
    
    @pytest.mark.unit
    def test_nested_absolute_path(self, temp_dir: str):
        absolute = os.path.join(temp_dir, "subdir", "nested", "file.txt")
        result = get_relative_path(absolute, temp_dir)
        expected = os.path.join("subdir", "nested", "file.txt")
        assert result == expected
    
    @pytest.mark.unit
    def test_path_at_base_dir(self, temp_dir: str):
        result = get_relative_path(temp_dir, temp_dir)
        assert result == "."
    
    @pytest.mark.unit
    def test_roundtrip_conversion(self, temp_dir: str):
        original_relative = "subdir/file.txt"
        absolute = get_absolute_path(original_relative, temp_dir)
        back_to_relative = get_relative_path(absolute, temp_dir)
        
        assert os.path.normpath(back_to_relative) == os.path.normpath(original_relative)
    
    @pytest.mark.unit
    def test_result_is_relative(self, temp_dir: str):
        absolute = os.path.join(temp_dir, "some", "file.txt")
        result = get_relative_path(absolute, temp_dir)
        assert not os.path.isabs(result)


class TestPathConversionIntegration:
    """测试路径转换的集成场景"""
    
    @pytest.mark.unit
    def test_scan_and_convert_paths(self, multi_level_dir: str):
        files = scan_directory(multi_level_dir)
        
        for relative_path in files:
            absolute = get_absolute_path(relative_path, multi_level_dir)
            assert os.path.isabs(absolute)
            assert os.path.exists(absolute)
            
            back_to_relative = get_relative_path(absolute, multi_level_dir)
            assert back_to_relative == relative_path
    
    @pytest.mark.unit
    def test_cross_platform_paths(self, temp_dir: str):
        test_paths = [
            "file.txt",
            "folder/file.txt",
            "deep/nested/path/file.txt",
        ]
        
        for rel_path in test_paths:
            normalized = rel_path.replace("/", os.sep)
            abs_path = get_absolute_path(normalized, temp_dir)
            
            file_dir = os.path.dirname(abs_path)
            if file_dir:
                os.makedirs(file_dir, exist_ok=True)
            
            with open(abs_path, "w") as f:
                f.write("test")
            
            assert os.path.exists(abs_path)
            
            back_to_rel = get_relative_path(abs_path, temp_dir)
            assert back_to_rel.replace("/", os.sep) == normalized
