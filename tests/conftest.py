"""
测试配置和fixtures
"""
import pytest
import os
import sys
import tempfile
import shutil
from typing import List, Dict, Generator, Any

# 将项目根目录添加到Python路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', 'turbo-garbanzo - pro'))

import pytest
from fastapi.testclient import TestClient

# 导入测试API应用
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from test_api import app


@pytest.fixture(scope="session")
def test_client() -> TestClient:
    """
    创建FastAPI测试客户端
    """
    return TestClient(app)


@pytest.fixture(scope="function")
def temp_dir() -> Generator[str, None, None]:
    """
    创建临时目录，测试完成后自动清理
    """
    temp_path = tempfile.mkdtemp(prefix="test_backup_")
    yield temp_path
    # 清理临时目录
    if os.path.exists(temp_path):
        shutil.rmtree(temp_path, ignore_errors=True)


@pytest.fixture(scope="function")
def temp_input_dir(temp_dir: str) -> str:
    """
    创建临时输入目录
    """
    input_dir = os.path.join(temp_dir, "input")
    os.makedirs(input_dir, exist_ok=True)
    return input_dir


@pytest.fixture(scope="function")
def temp_output_dir(temp_dir: str) -> str:
    """
    创建临时输出目录
    """
    output_dir = os.path.join(temp_dir, "output")
    os.makedirs(output_dir, exist_ok=True)
    return output_dir


@pytest.fixture(scope="function")
def sample_test_files(temp_input_dir: str) -> Dict[str, str]:
    """
    创建测试用的样本文件
    返回文件路径到内容的映射
    """
    files_content = {
        "file1.txt": "这是一个测试文件内容",
        "file2.py": "print('hello world')",
        "file3.json": '{"key": "value"}',
        "subdir/file4.md": "# 标题\n内容",
        "subdir/file5.log": "log content",
        "file_with_special_!@#$.txt": "特殊字符文件名测试",
    }
    
    created_files = {}
    
    for rel_path, content in files_content.items():
        abs_path = os.path.join(temp_input_dir, rel_path)
        dir_path = os.path.dirname(abs_path)
        os.makedirs(dir_path, exist_ok=True)
        
        with open(abs_path, "w", encoding="utf-8") as f:
            f.write(content)
        
        created_files[rel_path] = content
    
    return created_files


@pytest.fixture(scope="function")
def empty_file(temp_input_dir: str) -> str:
    """
    创建一个空文件
    """
    file_path = os.path.join(temp_input_dir, "empty.txt")
    with open(file_path, "w") as f:
        pass
    return file_path


@pytest.fixture(scope="function")
def large_file(temp_input_dir: str) -> str:
    """
    创建一个大文件（约10MB）用于测试分块哈希计算
    """
    file_path = os.path.join(temp_input_dir, "large_file.bin")
    chunk_size = 1024 * 1024  # 1MB
    total_size = 10 * chunk_size  # 10MB
    
    with open(file_path, "wb") as f:
        for i in range(total_size // chunk_size):
            f.write(os.urandom(chunk_size))
    
    return file_path


@pytest.fixture(scope="function")
def backup_rules_file(temp_input_dir: str) -> str:
    """
    创建备份规则文件
    """
    import json
    rules_content = {
        ".txt": True,
        ".py": True,
        ".json": True,
        ".md": True,
        ".log": False,
        ".tmp": False,
    }
    
    rules_path = os.path.join(temp_input_dir, "backup_rules.json")
    with open(rules_path, "w", encoding="utf-8") as f:
        json.dump(rules_content, f, indent=2)
    
    return rules_path


@pytest.fixture
def sample_rules() -> Dict[str, bool]:
    """
    示例备份规则
    """
    return {
        ".txt": True,
        ".py": True,
        ".json": False,
        ".log": False,
    }


@pytest.fixture
def sample_file_list() -> List[str]:
    """
    示例文件列表
    """
    return [
        "file1.txt",
        "file2.py",
        "file3.json",
        "subdir/file4.txt",
        "file5.log",
    ]
