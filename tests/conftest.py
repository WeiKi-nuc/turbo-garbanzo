"""
pytest配置文件：提供测试fixtures和配置
"""
import os
import sys
import json
import hashlib
import tempfile
import shutil
from pathlib import Path
from typing import Dict, List, Generator

import pytest
from fastapi.testclient import TestClient

# 添加项目根目录到Python路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from test_api import app
from core.scanner import scan_directory, get_absolute_path, get_relative_path
from core.hasher import calculate_sha256, calculate_sha256_from_bytes
from core.backup import load_backup_rules, should_backup, backup_file, backup_files
from core.reporter import create_report_data, generate_report, generate_file_info


# ============================================================================
# 路径Fixtures
# ============================================================================

@pytest.fixture(scope="session")
def project_root_path() -> Path:
    """返回项目根目录路径"""
    return project_root


@pytest.fixture(scope="function")
def temp_directory() -> Generator[Path, None, None]:
    """创建临时目录，测试结束后自动清理"""
    temp_dir = tempfile.mkdtemp(prefix="test_backup_")
    yield Path(temp_dir)
    # 清理
    shutil.rmtree(temp_dir, ignore_errors=True)


@pytest.fixture(scope="function")
def temp_input_output_dirs(temp_directory: Path) -> Generator[tuple[Path, Path], None, None]:
    """创建临时的输入和输出目录"""
    input_dir = temp_directory / "input"
    output_dir = temp_directory / "output"
    input_dir.mkdir(exist_ok=True)
    output_dir.mkdir(exist_ok=True)
    yield input_dir, output_dir


# ============================================================================
# 文件Fixtures
# ============================================================================

@pytest.fixture(scope="function")
def empty_file(temp_directory: Path) -> Path:
    """创建空文件"""
    file_path = temp_directory / "empty.txt"
    file_path.touch()
    return file_path


@pytest.fixture(scope="function")
def small_text_file(temp_directory: Path) -> Path:
    """创建小文本文件"""
    file_path = temp_directory / "small.txt"
    content = "Hello, World! This is a test file."
    file_path.write_text(content, encoding="utf-8")
    return file_path


@pytest.fixture(scope="function")
def binary_file(temp_directory: Path) -> Path:
    """创建二进制文件"""
    file_path = temp_directory / "binary.bin"
    content = bytes(range(256))
    file_path.write_bytes(content)
    return file_path


@pytest.fixture(scope="function")
def large_file(temp_directory: Path) -> Path:
    """创建大文件（用于测试分块哈希）"""
    file_path = temp_directory / "large.bin"
    # 创建约1MB的文件
    chunk = b"A" * 8192
    with open(file_path, "wb") as f:
        for _ in range(128):
            f.write(chunk)
    return file_path


@pytest.fixture(scope="function")
def special_chars_file(temp_directory: Path) -> Path:
    """创建包含特殊字符文件名的文件"""
    file_path = temp_directory / "special_字符_文件_!@#$%.txt"
    content = "File with special characters in name"
    file_path.write_text(content, encoding="utf-8")
    return file_path


@pytest.fixture(scope="function")
def nested_directory_structure(temp_directory: Path) -> Path:
    """创建嵌套目录结构"""
    # 创建多级目录
    (temp_directory / "level1" / "level2" / "level3").mkdir(parents=True)

    # 在不同层级创建文件
    (temp_directory / "root.txt").write_text("Root level file")
    (temp_directory / "level1" / "level1.txt").write_text("Level 1 file")
    (temp_directory / "level1" / "level2" / "level2.txt").write_text("Level 2 file")
    (temp_directory / "level1" / "level2" / "level3" / "level3.txt").write_text("Level 3 file")

    return temp_directory


@pytest.fixture(scope="function")
def sample_backup_rules(temp_directory: Path) -> Path:
    """创建示例备份规则文件"""
    rules = {
        ".txt": True,
        ".py": True,
        ".json": True,
        ".md": True,
        ".log": False,
        ".tmp": False,
    }
    rules_file = temp_directory / "backup_rules.json"
    rules_file.write_text(json.dumps(rules, indent=2), encoding="utf-8")
    return rules_file


# ============================================================================
# 数据Fixtures
# ============================================================================

@pytest.fixture(scope="function")
def sample_rules() -> Dict[str, bool]:
    """返回示例备份规则"""
    return {
        ".txt": True,
        ".py": True,
        ".json": True,
        ".md": True,
        ".log": False,
        ".tmp": False,
    }


@pytest.fixture(scope="function")
def empty_rules() -> Dict[str, bool]:
    """返回空规则"""
    return {}


@pytest.fixture(scope="function")
def mock_file_hashes() -> Dict[str, str]:
    """返回模拟的文件哈希数据"""
    return {
        "file1.txt": "abc123" * 8,
        "file2.py": "def456" * 8,
        "file3.json": "ghi789" * 8,
    }


# ============================================================================
# FastAPI TestClient Fixtures
# ============================================================================

@pytest.fixture(scope="function")
def test_client() -> Generator[TestClient, None, None]:
    """创建FastAPI测试客户端"""
    with TestClient(app) as client:
        yield client


@pytest.fixture(scope="function")
def api_base_url() -> str:
    """返回API基础URL"""
    return "/api"


# ============================================================================
# 辅助函数Fixtures
# ============================================================================

@pytest.fixture(scope="function")
def create_test_file(temp_directory: Path):
    """返回一个函数，用于创建测试文件"""
    def _create(relative_path: str, content: str = "", binary: bool = False) -> Path:
        file_path = temp_directory / relative_path
        file_path.parent.mkdir(parents=True, exist_ok=True)

        if binary:
            file_path.write_bytes(content if isinstance(content, bytes) else content.encode())
        else:
            file_path.write_text(content, encoding="utf-8")

        return file_path

    return _create


@pytest.fixture(scope="function")
def calculate_expected_hash():
    """返回一个函数，用于计算预期的SHA256哈希值"""
    def _calculate(content: bytes) -> str:
        return hashlib.sha256(content).hexdigest()
    return _calculate


@pytest.fixture(scope="function")
def mock_directory_with_files(temp_directory: Path, create_test_file):
    """创建包含多种类型文件的目录"""
    # 创建各种扩展名的文件
    create_test_file("docs/readme.md", "# README")
    create_test_file("docs/guide.txt", "Guide content")
    create_test_file("src/main.py", "print('hello')")
    create_test_file("src/utils.py", "def util(): pass")
    create_test_file("config/settings.json", '{"key": "value"}')
    create_test_file("logs/app.log", "Log entry")
    create_test_file("temp/cache.tmp", "Temporary data")

    return temp_directory


# ============================================================================
# 配置Fixtures
# ============================================================================

@pytest.fixture(scope="function", autouse=True)
def reset_app_state():
    """每个测试前重置应用状态"""
    from test_api import app_state
    app_state.scan_results = []
    app_state.file_hashes = {}
    app_state.backed_up_files = []
    app_state.last_report = None
    yield


@pytest.fixture(scope="function")
def patched_settings(monkeypatch, temp_directory: Path):
    """修补配置设置以使用临时目录"""
    input_dir = temp_directory / "input"
    output_dir = temp_directory / "output"
    input_dir.mkdir(exist_ok=True)
    output_dir.mkdir(exist_ok=True)

    # 修补设置模块
    monkeypatch.setattr("config.settings.INPUT_DIR", str(input_dir))
    monkeypatch.setattr("config.settings.OUTPUT_DIR", str(output_dir))
    monkeypatch.setattr("config.settings.RULES_FILE_PATH", str(input_dir / "backup_rules.json"))
    monkeypatch.setattr("config.settings.REPORT_FILE_PATH", str(output_dir / "backup_report.json"))

    return input_dir, output_dir


# ============================================================================
# 并发测试Fixtures
# ============================================================================

@pytest.fixture(scope="function")
def concurrent_test_files(temp_directory: Path) -> List[Path]:
    """创建用于并发测试的多个文件"""
    files = []
    for i in range(10):
        file_path = temp_directory / f"concurrent_test_{i}.txt"
        file_path.write_text(f"Content {i}", encoding="utf-8")
        files.append(file_path)
    return files
