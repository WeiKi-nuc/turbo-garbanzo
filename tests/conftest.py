"""
测试配置和fixtures
提供测试所需的临时目录、测试数据和模拟对象
"""
import json
import os
import shutil
import tempfile
from pathlib import Path
from typing import Dict, Generator, List

import pytest
from fastapi.testclient import TestClient


@pytest.fixture
def temp_dir() -> Generator[str, None, None]:
    """
    创建临时目录用于测试
    测试结束后自动清理
    """
    temp_path = tempfile.mkdtemp(prefix="backup_test_")
    yield temp_path
    shutil.rmtree(temp_path, ignore_errors=True)


@pytest.fixture
def temp_input_dir(temp_dir: str) -> str:
    """
    创建临时输入目录
    """
    input_path = os.path.join(temp_dir, "input")
    os.makedirs(input_path, exist_ok=True)
    return input_path


@pytest.fixture
def temp_output_dir(temp_dir: str) -> str:
    """
    创建临时输出目录
    """
    output_path = os.path.join(temp_dir, "output")
    os.makedirs(output_path, exist_ok=True)
    return output_path


@pytest.fixture
def sample_backup_rules() -> Dict[str, bool]:
    """
    示例备份规则
    """
    return {
        ".txt": True,
        ".py": True,
        ".json": True,
        ".md": True,
        ".log": False,
        ".tmp": False,
    }


@pytest.fixture
def rules_file(temp_input_dir: str, sample_backup_rules: Dict[str, bool]) -> str:
    """
    创建临时备份规则文件
    """
    rules_path = os.path.join(temp_input_dir, "backup_rules.json")
    with open(rules_path, "w", encoding="utf-8") as f:
        json.dump(sample_backup_rules, f)
    return rules_path


@pytest.fixture
def empty_dir(temp_dir: str) -> str:
    """
    创建空目录用于测试
    """
    empty_path = os.path.join(temp_dir, "empty")
    os.makedirs(empty_path, exist_ok=True)
    return empty_path


@pytest.fixture
def multi_level_dir(temp_dir: str) -> str:
    """
    创建多层级目录结构用于测试
    """
    base_path = os.path.join(temp_dir, "multi_level")
    
    directories = [
        "",
        "level1",
        "level1/level2",
        "level1/level2/level3",
    ]
    
    for subdir in directories:
        dir_path = os.path.join(base_path, subdir)
        os.makedirs(dir_path, exist_ok=True)
    
    files = {
        "root.txt": b"root file content",
        "level1/file1.txt": b"level1 file content",
        "level1/level2/file2.txt": b"level2 file content",
        "level1/level2/level3/file3.txt": b"level3 file content",
        "level1/data.json": b'{"key": "value"}',
        "level1/level2/script.py": b"print('hello')",
    }
    
    for file_path, content in files.items():
        full_path = os.path.join(base_path, file_path)
        with open(full_path, "wb") as f:
            f.write(content)
    
    return base_path


@pytest.fixture
def special_chars_dir(temp_dir: str) -> str:
    """
    创建包含特殊字符文件名的目录用于测试
    """
    base_path = os.path.join(temp_dir, "special_chars")
    os.makedirs(base_path, exist_ok=True)
    
    special_files = [
        "file with spaces.txt",
        "file-with-dashes.txt",
        "file_with_underscores.txt",
        "file.multiple.dots.txt",
        "UPPERCASE.TXT",
        "MixedCase.Txt",
    ]
    
    for filename in special_files:
        file_path = os.path.join(base_path, filename)
        with open(file_path, "w", encoding="utf-8") as f:
            f.write(f"Content of {filename}")
    
    return base_path


@pytest.fixture
def small_file(temp_dir: str) -> str:
    """
    创建小文件用于哈希测试
    """
    file_path = os.path.join(temp_dir, "small_file.txt")
    content = b"Hello, World! This is a small file for testing."
    with open(file_path, "wb") as f:
        f.write(content)
    return file_path


@pytest.fixture
def large_file(temp_dir: str) -> str:
    """
    创建大文件用于分块哈希测试
    文件大小超过默认缓冲区大小(8192字节)
    """
    file_path = os.path.join(temp_dir, "large_file.bin")
    content = b"X" * 10000
    with open(file_path, "wb") as f:
        f.write(content)
    return file_path


@pytest.fixture
def empty_file(temp_dir: str) -> str:
    """
    创建空文件用于测试
    """
    file_path = os.path.join(temp_dir, "empty_file.txt")
    with open(file_path, "wb") as f:
        pass
    return file_path


@pytest.fixture
def non_existent_file(temp_dir: str) -> str:
    """
    返回不存在的文件路径
    """
    return os.path.join(temp_dir, "non_existent_file.txt")


@pytest.fixture
def test_files_for_backup(temp_input_dir: str) -> Dict[str, bytes]:
    """
    创建用于备份测试的文件集合
    """
    files = {
        "document.txt": b"This is a text document.",
        "script.py": b"print('Hello, World!')",
        "data.json": b'{"name": "test", "value": 123}',
        "readme.md": b"# Test Readme\n\nThis is a test file.",
        "debug.log": b"Debug log content",
        "temp.tmp": b"Temporary file content",
    }
    
    for filename, content in files.items():
        file_path = os.path.join(temp_input_dir, filename)
        with open(file_path, "wb") as f:
            f.write(content)
    
    subdir_path = os.path.join(temp_input_dir, "subfolder")
    os.makedirs(subdir_path, exist_ok=True)
    
    subfolder_files = {
        "nested.txt": b"Nested file content",
        "config.json": b'{"nested": true}',
    }
    
    for filename, content in subfolder_files.items():
        file_path = os.path.join(subdir_path, filename)
        with open(file_path, "wb") as f:
            f.write(content)
    
    return files


@pytest.fixture
def mock_settings(
    temp_input_dir: str,
    temp_output_dir: str,
    rules_file: str,
    monkeypatch: pytest.MonkeyPatch,
) -> Dict[str, str]:
    """
    模拟配置设置
    """
    settings = {
        "INPUT_DIR": temp_input_dir,
        "OUTPUT_DIR": temp_output_dir,
        "RULES_FILE_PATH": rules_file,
        "DEFAULT_BACKUP_RULE": False,
        "JSON_INDENT": 2,
        "HASH_BUFFER_SIZE": 8192,
        "REPORT_FILE_PATH": os.path.join(temp_output_dir, "backup_report.json"),
    }
    
    for key, value in settings.items():
        monkeypatch.setenv(f"TEST_{key}", str(value) if not isinstance(value, str) else value)
    
    return settings


@pytest.fixture
def client() -> TestClient:
    """
    创建FastAPI测试客户端
    """
    from test_api import app
    return TestClient(app)


@pytest.fixture
def api_test_dirs(temp_dir: str) -> Dict[str, str]:
    """
    为API测试创建目录结构
    """
    input_dir = os.path.join(temp_dir, "api_input")
    output_dir = os.path.join(temp_dir, "api_output")
    
    os.makedirs(input_dir, exist_ok=True)
    os.makedirs(output_dir, exist_ok=True)
    
    test_files = {
        "test1.txt": b"Test file 1 content",
        "test2.py": b"print('test')",
        "test3.json": b'{"test": true}',
    }
    
    for filename, content in test_files.items():
        file_path = os.path.join(input_dir, filename)
        with open(file_path, "wb") as f:
            f.write(content)
    
    rules = {
        ".txt": True,
        ".py": True,
        ".json": True,
    }
    
    rules_path = os.path.join(input_dir, "backup_rules.json")
    with open(rules_path, "w", encoding="utf-8") as f:
        json.dump(rules, f)
    
    return {
        "input_dir": input_dir,
        "output_dir": output_dir,
        "rules_path": rules_path,
    }


@pytest.fixture
def sample_report_data() -> List[Dict]:
    """
    示例报告数据
    """
    return [
        {
            "path": "file1.txt",
            "hash": "abc123",
            "size_bytes": 100,
            "modified_time": "2024-01-01 12:00:00",
            "backed_up": True,
        },
        {
            "path": "file2.log",
            "hash": "def456",
            "size_bytes": 200,
            "modified_time": "2024-01-01 12:01:00",
            "backed_up": False,
        },
    ]
