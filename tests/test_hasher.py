"""
哈希计算模块单元测试
"""
import os
import hashlib
import pytest

from core.hasher import (
    calculate_sha256,
    calculate_sha256_from_bytes,
)


class TestCalculateSHA256:
    """测试calculate_sha256函数"""

    def test_small_file_hash(self, temp_input_dir: str):
        """测试小文件哈希计算"""
        content = b"Hello, World!"
        expected_hash = hashlib.sha256(content).hexdigest()
        
        test_file = os.path.join(temp_input_dir, "small.txt")
        with open(test_file, "wb") as f:
            f.write(content)
        
        result = calculate_sha256(test_file)
        assert result == expected_hash
        assert len(result) == 64  # SHA-256哈希长度为64个十六进制字符

    def test_empty_file_hash(self, empty_file: str):
        """测试空文件哈希计算"""
        # 空字符串的SHA-256哈希
        expected_hash = hashlib.sha256(b"").hexdigest()
        
        result = calculate_sha256(empty_file)
        assert result == expected_hash
        assert result == "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"

    def test_large_file_hash(self, large_file: str):
        """测试大文件分块哈希计算"""
        # 手动计算哈希用于验证
        from config.settings import HASH_BUFFER_SIZE
        
        sha256 = hashlib.sha256()
        with open(large_file, "rb") as f:
            while True:
                data = f.read(HASH_BUFFER_SIZE)
                if not data:
                    break
                sha256.update(data)
        expected_hash = sha256.hexdigest()
        
        result = calculate_sha256(large_file)
        assert result == expected_hash
        assert len(result) == 64

    def test_nonexistent_file(self):
        """测试不存在的文件（异常处理）"""
        nonexistent_path = "/path/to/nonexistent/file.txt"
        result = calculate_sha256(nonexistent_path)
        assert result is None

    def test_directory_instead_of_file(self, temp_input_dir: str):
        """测试传入目录而不是文件"""
        result = calculate_sha256(temp_input_dir)
        assert result is None

    def test_binary_content_file(self, temp_input_dir: str):
        """测试二进制内容文件"""
        binary_data = bytes(range(256)) * 100  # 重复的二进制数据
        expected_hash = hashlib.sha256(binary_data).hexdigest()
        
        test_file = os.path.join(temp_input_dir, "binary.bin")
        with open(test_file, "wb") as f:
            f.write(binary_data)
        
        result = calculate_sha256(test_file)
        assert result == expected_hash

    def test_unicode_content(self, temp_input_dir: str):
        """测试包含Unicode内容的文件"""
        unicode_content = "你好，世界！Hello, World! 🌍"
        content_bytes = unicode_content.encode("utf-8")
        expected_hash = hashlib.sha256(content_bytes).hexdigest()
        
        test_file = os.path.join(temp_input_dir, "unicode.txt")
        with open(test_file, "w", encoding="utf-8") as f:
            f.write(unicode_content)
        
        result = calculate_sha256(test_file)
        assert result == expected_hash

    def test_same_content_same_hash(self, temp_input_dir: str):
        """测试相同内容的文件应该有相同的哈希值"""
        content = b"Test content for hash consistency"
        
        file1 = os.path.join(temp_input_dir, "file1.txt")
        file2 = os.path.join(temp_input_dir, "file2.txt")
        
        with open(file1, "wb") as f:
            f.write(content)
        with open(file2, "wb") as f:
            f.write(content)
        
        hash1 = calculate_sha256(file1)
        hash2 = calculate_sha256(file2)
        
        assert hash1 == hash2

    def test_different_content_different_hash(self, temp_input_dir: str):
        """测试不同内容的文件应该有不同的哈希值"""
        file1 = os.path.join(temp_input_dir, "file1.txt")
        file2 = os.path.join(temp_input_dir, "file2.txt")
        
        with open(file1, "wb") as f:
            f.write(b"Content A")
        with open(file2, "wb") as f:
            f.write(b"Content B")
        
        hash1 = calculate_sha256(file1)
        hash2 = calculate_sha256(file2)
        
        assert hash1 != hash2


class TestCalculateSHA256FromBytes:
    """测试calculate_sha256_from_bytes函数"""

    def test_hash_from_bytes_data(self):
        """测试从字节数据计算哈希值"""
        data = b"Test byte data"
        expected_hash = hashlib.sha256(data).hexdigest()
        
        result = calculate_sha256_from_bytes(data)
        assert result == expected_hash
        assert len(result) == 64

    def test_hash_from_empty_bytes(self):
        """测试从空字节计算哈希"""
        result = calculate_sha256_from_bytes(b"")
        expected_hash = "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
        assert result == expected_hash

    def test_hash_from_large_bytes(self):
        """测试从大量字节数据计算哈希"""
        large_data = b"x" * 1000000  # 1MB数据
        expected_hash = hashlib.sha256(large_data).hexdigest()
        
        result = calculate_sha256_from_bytes(large_data)
        assert result == expected_hash

    def test_hash_consistency(self):
        """测试哈希计算的一致性"""
        data = b"Consistency test data"
        
        hash1 = calculate_sha256_from_bytes(data)
        hash2 = calculate_sha256_from_bytes(data)
        
        assert hash1 == hash2

    def test_different_bytes_different_hash(self):
        """测试不同字节数据的哈希差异"""
        data1 = b"Data one"
        data2 = b"Data two"
        
        hash1 = calculate_sha256_from_bytes(data1)
        hash2 = calculate_sha256_from_bytes(data2)
        
        assert hash1 != hash2

    def test_hash_with_special_bytes(self):
        """测试包含特殊字节值的哈希计算"""
        # 测试包含null字节和特殊值的情况
        special_data = b"\x00\x01\x02\x03\xff\xfe\xfd"
        expected_hash = hashlib.sha256(special_data).hexdigest()
        
        result = calculate_sha256_from_bytes(special_data)
        assert result == expected_hash

    def test_hash_unicode_encoded(self):
        """测试Unicode编码后的字节哈希"""
        unicode_str = "测试Unicode字符串"
        encoded = unicode_str.encode("utf-8")
        expected_hash = hashlib.sha256(encoded).hexdigest()
        
        result = calculate_sha256_from_bytes(encoded)
        assert result == expected_hash
