"""
哈希计算模块单元测试
测试功能：
- 小文件哈希计算
- 大文件分块哈希计算
- 空文件哈希计算
- 不存在的文件（异常处理）
- 字节数据哈希计算
"""
import hashlib
import os
import pytest
from pathlib import Path

from core.hasher import calculate_sha256, calculate_sha256_from_bytes


class TestCalculateSHA256:
    """测试文件SHA256哈希计算"""

    def test_small_file_hash(self, small_text_file: Path, calculate_expected_hash):
        """测试小文件哈希计算"""
        expected_content = "Hello, World! This is a test file."
        expected_hash = calculate_expected_hash(expected_content.encode("utf-8"))

        result = calculate_sha256(str(small_text_file))

        assert result is not None
        assert result == expected_hash
        assert len(result) == 64  # SHA256哈希长度为64个十六进制字符

    def test_empty_file_hash(self, empty_file: Path):
        """测试空文件哈希计算"""
        # 空文件的SHA256哈希是固定的
        expected_hash = hashlib.sha256(b"").hexdigest()

        result = calculate_sha256(str(empty_file))

        assert result is not None
        assert result == expected_hash

    def test_binary_file_hash(self, binary_file: Path, calculate_expected_hash):
        """测试二进制文件哈希计算"""
        content = bytes(range(256))
        expected_hash = calculate_expected_hash(content)

        result = calculate_sha256(str(binary_file))

        assert result is not None
        assert result == expected_hash

    def test_large_file_hash(self, large_file: Path):
        """测试大文件分块哈希计算"""
        result = calculate_sha256(str(large_file))

        assert result is not None
        assert len(result) == 64

        # 验证哈希值的一致性（再次计算应该相同）
        result2 = calculate_sha256(str(large_file))
        assert result == result2

    def test_large_file_hash_correctness(self, temp_directory: Path):
        """测试大文件哈希计算的正确性"""
        # 创建已知内容的大文件
        file_path = temp_directory / "known_large.bin"
        content = b"A" * (1024 * 1024)  # 1MB
        file_path.write_bytes(content)

        expected_hash = hashlib.sha256(content).hexdigest()
        result = calculate_sha256(str(file_path))

        assert result == expected_hash

    def test_unicode_content_file_hash(self, temp_directory: Path):
        """测试包含Unicode内容的文件哈希"""
        file_path = temp_directory / "unicode.txt"
        content = "Hello 世界 🌍 Привет"
        file_path.write_text(content, encoding="utf-8")

        expected_hash = hashlib.sha256(content.encode("utf-8")).hexdigest()
        result = calculate_sha256(str(file_path))

        assert result == expected_hash

    def test_special_chars_filename_hash(self, special_chars_file: Path):
        """测试特殊字符文件名的哈希计算"""
        result = calculate_sha256(str(special_chars_file))

        assert result is not None
        assert len(result) == 64

    def test_hash_consistency(self, small_text_file: Path):
        """测试哈希计算的一致性（多次计算结果相同）"""
        hash1 = calculate_sha256(str(small_text_file))
        hash2 = calculate_sha256(str(small_text_file))
        hash3 = calculate_sha256(str(small_text_file))

        assert hash1 == hash2 == hash3

    def test_different_files_different_hashes(self, temp_directory: Path):
        """测试不同文件产生不同哈希值"""
        file1 = temp_directory / "file1.txt"
        file2 = temp_directory / "file2.txt"

        file1.write_text("Content A", encoding="utf-8")
        file2.write_text("Content B", encoding="utf-8")

        hash1 = calculate_sha256(str(file1))
        hash2 = calculate_sha256(str(file2))

        assert hash1 != hash2

    def test_similar_content_different_hashes(self, temp_directory: Path):
        """测试相似内容产生不同哈希值（雪崩效应）"""
        file1 = temp_directory / "file1.txt"
        file2 = temp_directory / "file2.txt"

        # 只有一个字符不同
        file1.write_text("Hello World", encoding="utf-8")
        file2.write_text("Hello world", encoding="utf-8")  # W -> w

        hash1 = calculate_sha256(str(file1))
        hash2 = calculate_sha256(str(file2))

        assert hash1 != hash2
        # 哈希值应该完全不同（不只是部分不同）
        common_prefix = 0
        for a, b in zip(hash1, hash2):
            if a == b:
                common_prefix += 1
            else:
                break
        # 期望没有或很少的共同前缀
        assert common_prefix < 5


class TestCalculateSHA256FromBytes:
    """测试字节数据SHA256哈希计算"""

    def test_empty_bytes(self):
        """测试空字节哈希"""
        result = calculate_sha256_from_bytes(b"")
        expected = hashlib.sha256(b"").hexdigest()

        assert result == expected

    def test_simple_string_bytes(self):
        """测试简单字符串字节哈希"""
        content = b"Hello, World!"
        result = calculate_sha256_from_bytes(content)
        expected = hashlib.sha256(content).hexdigest()

        assert result == expected

    def test_unicode_encoded_bytes(self):
        """测试编码后的Unicode字节哈希"""
        text = "Hello 世界 🌍"
        content = text.encode("utf-8")
        result = calculate_sha256_from_bytes(content)
        expected = hashlib.sha256(content).hexdigest()

        assert result == expected

    def test_large_bytes(self):
        """测试大字节数据哈希"""
        content = b"X" * (1024 * 1024)  # 1MB
        result = calculate_sha256_from_bytes(content)
        expected = hashlib.sha256(content).hexdigest()

        assert result == expected
        assert len(result) == 64

    def test_binary_data_bytes(self):
        """测试二进制数据字节哈希"""
        content = bytes(range(256)) * 100
        result = calculate_sha256_from_bytes(content)
        expected = hashlib.sha256(content).hexdigest()

        assert result == expected


class TestHashErrorHandling:
    """测试哈希计算的异常处理"""

    def test_nonexistent_file(self):
        """测试不存在的文件返回None"""
        nonexistent_path = "/path/that/does/not/exist/file.txt"

        result = calculate_sha256(nonexistent_path)

        assert result is None

    def test_directory_instead_of_file(self, temp_directory: Path):
        """测试将目录作为文件传入"""
        result = calculate_sha256(str(temp_directory))

        # 在大多数系统上，尝试读取目录会失败
        assert result is None

    def test_permission_denied(self, temp_directory: Path, monkeypatch):
        """测试权限被拒绝的情况"""
        test_file = temp_directory / "no_permission.txt"
        test_file.write_text("secret content")

        # 模拟权限错误 - 使用mock.patch
        import unittest.mock as mock
        with mock.patch('builtins.open', side_effect=PermissionError("Permission denied")):
            result = calculate_sha256(str(test_file))
            assert result is None

    def test_io_error_during_read(self, temp_directory: Path, monkeypatch):
        """测试读取过程中发生IO错误"""
        test_file = temp_directory / "corrupt.txt"
        test_file.write_text("content")

        # 模拟IO错误 - 使用mock.patch
        import unittest.mock as mock
        with mock.patch('builtins.open', side_effect=IOError("Read error")):
            result = calculate_sha256(str(test_file))
            assert result is None


class TestHashEdgeCases:
    """测试边界条件"""

    def test_exact_buffer_size_multiple(self, temp_directory: Path):
        """测试文件大小正好是缓冲区大小的倍数"""
        from config.settings import HASH_BUFFER_SIZE

        file_path = temp_directory / "exact_buffer.bin"
        # 创建正好是缓冲区大小2倍的文件
        content = b"B" * (HASH_BUFFER_SIZE * 2)
        file_path.write_bytes(content)

        expected_hash = hashlib.sha256(content).hexdigest()
        result = calculate_sha256(str(file_path))

        assert result == expected_hash

    def test_one_byte_over_buffer_size(self, temp_directory: Path):
        """测试文件大小比缓冲区大小多1字节"""
        from config.settings import HASH_BUFFER_SIZE

        file_path = temp_directory / "one_over.bin"
        content = b"C" * (HASH_BUFFER_SIZE + 1)
        file_path.write_bytes(content)

        expected_hash = hashlib.sha256(content).hexdigest()
        result = calculate_sha256(str(file_path))

        assert result == expected_hash

    def test_very_small_file(self, temp_directory: Path):
        """测试非常小的文件（1字节）"""
        file_path = temp_directory / "tiny.bin"
        content = b"X"
        file_path.write_bytes(content)

        expected_hash = hashlib.sha256(content).hexdigest()
        result = calculate_sha256(str(file_path))

        assert result == expected_hash

    def test_file_with_null_bytes(self, temp_directory: Path):
        """测试包含空字节的文件"""
        file_path = temp_directory / "null_bytes.bin"
        content = b"Hello\x00World\x00\x00\x00End"
        file_path.write_bytes(content)

        expected_hash = hashlib.sha256(content).hexdigest()
        result = calculate_sha256(str(file_path))

        assert result == expected_hash

    def test_file_with_newlines(self, temp_directory: Path):
        """测试包含各种换行符的文件"""
        file_path = temp_directory / "newlines.txt"
        content = b"Line1\nLine2\r\nLine3\rLine4\n"
        file_path.write_bytes(content)

        expected_hash = hashlib.sha256(content).hexdigest()
        result = calculate_sha256(str(file_path))

        assert result == expected_hash


class TestHashOutputFormat:
    """测试哈希输出格式"""

    def test_hash_is_lowercase_hex(self, small_text_file: Path):
        """测试哈希值是小写十六进制"""
        result = calculate_sha256(str(small_text_file))

        assert result.islower()
        assert all(c in "0123456789abcdef" for c in result)

    def test_hash_length(self, small_text_file: Path):
        """测试哈希值长度"""
        result = calculate_sha256(str(small_text_file))

        # SHA256产生256位 = 32字节 = 64个十六进制字符
        assert len(result) == 64

    def test_bytes_hash_is_lowercase_hex(self):
        """测试字节哈希值是小写十六进制"""
        result = calculate_sha256_from_bytes(b"test")

        assert result.islower()
        assert all(c in "0123456789abcdef" for c in result)

    def test_bytes_hash_length(self):
        """测试字节哈希值长度"""
        result = calculate_sha256_from_bytes(b"test")

        assert len(result) == 64
