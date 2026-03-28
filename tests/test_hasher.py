"""
哈希计算模块单元测试
测试 calculate_sha256 和 calculate_sha256_from_bytes 函数
"""
import hashlib
import os

import pytest

from core.hasher import calculate_sha256, calculate_sha256_from_bytes


class TestCalculateSha256:
    """测试 calculate_sha256 函数"""
    
    @pytest.mark.unit
    def test_small_file_hash(self, small_file: str):
        result = calculate_sha256(small_file)
        
        assert result is not None
        assert isinstance(result, str)
        assert len(result) == 64
        
        with open(small_file, "rb") as f:
            expected = hashlib.sha256(f.read()).hexdigest()
        assert result == expected
    
    @pytest.mark.unit
    def test_large_file_chunked_hash(self, large_file: str):
        result = calculate_sha256(large_file)
        
        assert result is not None
        assert isinstance(result, str)
        assert len(result) == 64
        
        with open(large_file, "rb") as f:
            expected = hashlib.sha256(f.read()).hexdigest()
        assert result == expected
    
    @pytest.mark.unit
    def test_empty_file_hash(self, empty_file: str):
        result = calculate_sha256(empty_file)
        
        assert result is not None
        assert isinstance(result, str)
        assert len(result) == 64
        
        expected = hashlib.sha256(b"").hexdigest()
        assert result == expected
    
    @pytest.mark.unit
    def test_non_existent_file(self, non_existent_file: str):
        result = calculate_sha256(non_existent_file)
        
        assert result is None
    
    @pytest.mark.unit
    def test_hash_consistency(self, small_file: str):
        result1 = calculate_sha256(small_file)
        result2 = calculate_sha256(small_file)
        
        assert result1 == result2
    
    @pytest.mark.unit
    def test_hash_format(self, small_file: str):
        result = calculate_sha256(small_file)
        
        assert result is not None
        assert all(c in "0123456789abcdef" for c in result)
    
    @pytest.mark.unit
    def test_different_files_different_hashes(self, temp_dir: str):
        file1 = os.path.join(temp_dir, "file1.txt")
        file2 = os.path.join(temp_dir, "file2.txt")
        
        with open(file1, "w") as f:
            f.write("content 1")
        with open(file2, "w") as f:
            f.write("content 2")
        
        hash1 = calculate_sha256(file1)
        hash2 = calculate_sha256(file2)
        
        assert hash1 != hash2
    
    @pytest.mark.unit
    def test_same_content_same_hash(self, temp_dir: str):
        file1 = os.path.join(temp_dir, "file1.txt")
        file2 = os.path.join(temp_dir, "file2.txt")
        
        content = "identical content"
        with open(file1, "w") as f:
            f.write(content)
        with open(file2, "w") as f:
            f.write(content)
        
        hash1 = calculate_sha256(file1)
        hash2 = calculate_sha256(file2)
        
        assert hash1 == hash2
    
    @pytest.mark.unit
    def test_file_with_special_characters(self, temp_dir: str):
        special_file = os.path.join(temp_dir, "file with special chars !@#.txt")
        with open(special_file, "wb") as f:
            f.write(b"special content")
        
        result = calculate_sha256(special_file)
        
        assert result is not None
        assert len(result) == 64
    
    @pytest.mark.unit
    def test_binary_file_hash(self, temp_dir: str):
        binary_file = os.path.join(temp_dir, "binary.bin")
        binary_content = bytes(range(256))
        with open(binary_file, "wb") as f:
            f.write(binary_content)
        
        result = calculate_sha256(binary_file)
        expected = hashlib.sha256(binary_content).hexdigest()
        
        assert result == expected
    
    @pytest.mark.unit
    def test_unicode_content_file(self, temp_dir: str):
        unicode_file = os.path.join(temp_dir, "unicode.txt")
        unicode_content = "你好世界 Hello World 🌍"
        with open(unicode_file, "w", encoding="utf-8") as f:
            f.write(unicode_content)
        
        result = calculate_sha256(unicode_file)
        
        assert result is not None
        assert len(result) == 64
        
        with open(unicode_file, "rb") as f:
            expected = hashlib.sha256(f.read()).hexdigest()
        assert result == expected


class TestCalculateSha256FromBytes:
    """测试 calculate_sha256_from_bytes 函数"""
    
    @pytest.mark.unit
    def test_simple_bytes(self):
        data = b"Hello, World!"
        result = calculate_sha256_from_bytes(data)
        expected = hashlib.sha256(data).hexdigest()
        
        assert result == expected
        assert len(result) == 64
    
    @pytest.mark.unit
    def test_empty_bytes(self):
        data = b""
        result = calculate_sha256_from_bytes(data)
        expected = hashlib.sha256(data).hexdigest()
        
        assert result == expected
        assert len(result) == 64
    
    @pytest.mark.unit
    def test_large_bytes(self):
        data = b"X" * 100000
        result = calculate_sha256_from_bytes(data)
        expected = hashlib.sha256(data).hexdigest()
        
        assert result == expected
    
    @pytest.mark.unit
    def test_binary_bytes(self):
        data = bytes(range(256))
        result = calculate_sha256_from_bytes(data)
        expected = hashlib.sha256(data).hexdigest()
        
        assert result == expected
    
    @pytest.mark.unit
    def test_consistency(self):
        data = b"test data for consistency check"
        result1 = calculate_sha256_from_bytes(data)
        result2 = calculate_sha256_from_bytes(data)
        
        assert result1 == result2
    
    @pytest.mark.unit
    def test_different_data_different_hash(self):
        data1 = b"data 1"
        data2 = b"data 2"
        
        hash1 = calculate_sha256_from_bytes(data1)
        hash2 = calculate_sha256_from_bytes(data2)
        
        assert hash1 != hash2
    
    @pytest.mark.unit
    def test_unicode_bytes(self):
        data = "你好世界".encode("utf-8")
        result = calculate_sha256_from_bytes(data)
        expected = hashlib.sha256(data).hexdigest()
        
        assert result == expected


class TestHashIntegration:
    """测试哈希计算的集成场景"""
    
    @pytest.mark.unit
    def test_file_and_bytes_consistency(self, temp_dir: str):
        content = b"Test content for consistency"
        file_path = os.path.join(temp_dir, "test.txt")
        
        with open(file_path, "wb") as f:
            f.write(content)
        
        file_hash = calculate_sha256(file_path)
        bytes_hash = calculate_sha256_from_bytes(content)
        
        assert file_hash == bytes_hash
    
    @pytest.mark.unit
    def test_modified_file_different_hash(self, temp_dir: str):
        file_path = os.path.join(temp_dir, "mutable.txt")
        
        with open(file_path, "w") as f:
            f.write("original content")
        
        original_hash = calculate_sha256(file_path)
        
        with open(file_path, "w") as f:
            f.write("modified content")
        
        modified_hash = calculate_sha256(file_path)
        
        assert original_hash != modified_hash
    
    @pytest.mark.unit
    def test_multiple_file_types(self, temp_dir: str):
        test_cases = [
            ("text.txt", b"text content"),
            ("script.py", b"print('hello')"),
            ("data.json", b'{"key": "value"}'),
            ("binary.bin", bytes(range(100))),
        ]
        
        for filename, content in test_cases:
            file_path = os.path.join(temp_dir, filename)
            with open(file_path, "wb") as f:
                f.write(content)
            
            file_hash = calculate_sha256(file_path)
            bytes_hash = calculate_sha256_from_bytes(content)
            
            assert file_hash == bytes_hash, f"Hash mismatch for {filename}"
