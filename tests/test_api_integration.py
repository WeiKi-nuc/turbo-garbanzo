"""
API集成测试
"""
import os
import json
import pytest
from fastapi.testclient import TestClient
from typing import Dict, List


class TestScanAPI:
    """测试扫描目录API"""

    def test_scan_default_directory(self, test_client: TestClient):
        """测试扫描默认目录"""
        response = test_client.post("/api/scan", json={})
        
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert "file_count" in data
        assert "files" in data
        assert isinstance(data["files"], list)

    def test_scan_specific_directory(
        self,
        test_client: TestClient,
        temp_input_dir: str,
        sample_test_files: Dict[str, str],
    ):
        """测试扫描指定目录"""
        response = test_client.post("/api/scan", json={"directory": temp_input_dir})
        
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["file_count"] == len(sample_test_files)
        assert len(data["files"]) == len(sample_test_files)

    def test_scan_nonexistent_directory(self, test_client: TestClient):
        """测试扫描不存在的目录"""
        # 使用Windows格式的不存在路径
        response = test_client.post(
            "/api/scan",
            json={"directory": "C:\\path\\that\\does\\not\\exist"}
        )
        
        # 应该返回400或500，取决于具体实现
        assert response.status_code in [400, 500]
        data = response.json()
        assert "detail" in data or response.status_code == 500

    def test_scan_empty_directory(
        self,
        test_client: TestClient,
        temp_input_dir: str,
    ):
        """测试扫描空目录"""
        response = test_client.post("/api/scan", json={"directory": temp_input_dir})
        
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["file_count"] == 0
        assert len(data["files"]) == 0


class TestHashAPI:
    """测试哈希计算API"""

    def test_hash_existing_file(
        self,
        test_client: TestClient,
        temp_input_dir: str,
    ):
        """测试计算存在文件的哈希值"""
        # 创建测试文件
        test_file = os.path.join(temp_input_dir, "test.txt")
        with open(test_file, "w") as f:
            f.write("test content for hashing")
        
        response = test_client.post("/api/hash", json={"file_path": test_file})
        
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert "sha256" in data
        assert len(data["sha256"]) == 64  # SHA-256哈希长度

    def test_hash_nonexistent_file(self, test_client: TestClient):
        """测试计算不存在文件的哈希值"""
        response = test_client.post(
            "/api/hash",
            json={"file_path": "/nonexistent/path/file.txt"}
        )
        
        assert response.status_code == 404
        data = response.json()
        assert "detail" in data

    def test_hash_directory_path(
        self,
        test_client: TestClient,
        temp_input_dir: str,
    ):
        """测试传入目录而不是文件"""
        response = test_client.post(
            "/api/hash",
            json={"file_path": temp_input_dir}
        )
        
        assert response.status_code == 400
        data = response.json()
        assert "detail" in data

    def test_hash_empty_file(
        self,
        test_client: TestClient,
        empty_file: str,
    ):
        """测试计算空文件的哈希值"""
        response = test_client.post("/api/hash", json={"file_path": empty_file})
        
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        # 空文件的SHA-256哈希
        assert data["sha256"] == "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"

    def test_hash_without_filepath(self, test_client: TestClient):
        """测试未提供文件路径"""
        response = test_client.post("/api/hash", json={"file_path": ""})
        
        assert response.status_code == 400

    def test_hash_invalid_payload(self, test_client: TestClient):
        """测试无效的请求payload"""
        response = test_client.post("/api/hash", json={"wrong_key": "value"})
        
        assert response.status_code == 422  # Unprocessable Entity


class TestBackupAPI:
    """测试备份API"""

    def test_backup_with_temp_directory(
        self,
        test_client: TestClient,
        temp_input_dir: str,
        temp_output_dir: str,
    ):
        """测试使用临时目录执行备份"""
        # 创建测试文件
        test_files = ["file1.txt", "file2.py", "file3.json"]
        for f in test_files:
            with open(os.path.join(temp_input_dir, f), "w") as fp:
                fp.write(f"content: {f}")
        
        # 首先更新规则确保有文件被备份
        test_client.post("/api/rules", json={
            "rules": {
                ".txt": True,
                ".py": True,
                ".json": True,
                ".md": True,
            }
        })
        
        response = test_client.post("/api/backup", json={
            "input_dir": temp_input_dir,
            "output_dir": temp_output_dir,
        })
        
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert "total_files" in data
        assert "backed_up_count" in data
        assert "backed_up_files" in data

    def test_backup_specific_directory(
        self,
        test_client: TestClient,
        temp_input_dir: str,
        temp_output_dir: str,
        sample_test_files: Dict[str, str],
    ):
        """测试备份指定目录"""
        # 先设置规则
        test_client.post("/api/rules", json={
            "rules": {
                ".txt": True,
                ".py": True,
                ".json": True,
                ".md": True,
            }
        })
        
        response = test_client.post(
            "/api/backup",
            json={
                "input_dir": temp_input_dir,
                "output_dir": temp_output_dir,
            }
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["total_files"] == len(sample_test_files)

    def test_backup_with_file_list(
        self,
        test_client: TestClient,
        temp_input_dir: str,
        temp_output_dir: str,
    ):
        """测试使用指定文件列表进行备份"""
        # 创建测试文件
        test_files = ["file1.txt", "file2.py", "file3.log"]
        for f in test_files:
            with open(os.path.join(temp_input_dir, f), "w") as fp:
                fp.write(f"content: {f}")
        
        # 设置规则
        test_client.post("/api/rules", json={
            "rules": {
                ".txt": True,
                ".py": True,
                ".log": False,
            }
        })
        
        response = test_client.post(
            "/api/backup",
            json={
                "input_dir": temp_input_dir,
                "output_dir": temp_output_dir,
                "file_list": test_files,
            }
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["total_files"] == 3
        assert data["backed_up_count"] == 2  # .log文件被排除


class TestReportAPI:
    """测试报告API"""

    def test_get_report(self, test_client: TestClient):
        """测试获取备份报告"""
        # 先执行一次备份确保有报告
        test_client.post("/api/backup", json={})
        
        response = test_client.get("/api/report")
        
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert "report" in data
        report = data["report"]
        assert "generated_at" in report
        assert "total_files" in report
        assert "backed_up_count" in report
        assert "files" in report

    def test_create_report_data(self, test_client: TestClient):
        """测试创建报告数据"""
        response = test_client.post(
            "/api/report/create",
            json={
                "all_files": ["file1.txt", "file2.py"],
                "file_hashes": {
                    "file1.txt": "hash1",
                    "file2.py": "hash2",
                },
                "backed_up_files": ["file1.txt"],
            }
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert "report_data" in data
        assert len(data["report_data"]) == 2
        
        # 验证备份状态
        backed_up_status = {f["path"]: f["backed_up"] for f in data["report_data"]}
        assert backed_up_status["file1.txt"] is True
        assert backed_up_status["file2.py"] is False


class TestRulesAPI:
    """测试规则API"""

    def test_get_rules(self, test_client: TestClient):
        """测试获取当前规则"""
        response = test_client.get("/api/rules")
        
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert "rules" in data
        assert isinstance(data["rules"], dict)

    def test_update_rules(self, test_client: TestClient):
        """测试更新备份规则"""
        new_rules = {
            ".txt": True,
            ".pdf": False,
            ".doc": True,
            ".zip": False,
        }
        
        response = test_client.post("/api/rules", json={"rules": new_rules})
        
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["rules"] == new_rules
        
        # 验证规则确实被更新
        get_response = test_client.get("/api/rules")
        assert get_response.status_code == 200
        get_data = get_response.json()
        assert get_data["rules"] == new_rules

    def test_update_empty_rules(self, test_client: TestClient):
        """测试更新为空规则"""
        response = test_client.post("/api/rules", json={"rules": {}})
        
        assert response.status_code == 400

    def test_update_rules_with_invalid_types(self, test_client: TestClient):
        """测试使用无效类型更新规则"""
        # 这些值应该被转换为布尔值
        invalid_rules = {
            ".txt": 1,
            ".pdf": 0,
            ".doc": "true",
        }
        
        response = test_client.post("/api/rules", json={"rules": invalid_rules})
        
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        # 验证值已被转换为布尔类型
        assert isinstance(data["rules"][".txt"], bool)
        assert isinstance(data["rules"][".pdf"], bool)


class TestPathConversionAPI:
    """测试路径转换API"""

    def test_get_absolute_path(
        self,
        test_client: TestClient,
        temp_input_dir: str,
    ):
        """测试相对路径转绝对路径"""
        response = test_client.post(
            "/api/path/absolute",
            params={
                "relative_path": "subdir/file.txt",
                "base_dir": temp_input_dir,
            }
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert "absolute_path" in data
        assert data["relative_path"] == "subdir/file.txt"

    def test_get_relative_path(
        self,
        test_client: TestClient,
        temp_input_dir: str,
    ):
        """测试绝对路径转相对路径"""
        # 创建测试文件
        abs_path = os.path.join(temp_input_dir, "test.txt")
        with open(abs_path, "w") as f:
            f.write("test")
        
        response = test_client.post(
            "/api/path/relative",
            params={
                "absolute_path": abs_path,
                "base_dir": temp_input_dir,
            }
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["relative_path"] == "test.txt"
        assert data["absolute_path"] == abs_path

    def test_get_relative_path_nonexistent(
        self,
        test_client: TestClient,
        temp_input_dir: str,
    ):
        """测试获取不存在文件的相对路径"""
        response = test_client.post(
            "/api/path/relative",
            params={
                "absolute_path": "/nonexistent/file.txt",
                "base_dir": temp_input_dir,
            }
        )
        
        assert response.status_code == 404


class TestAPIRoot:
    """测试API根路径"""

    def test_api_root(self, test_client: TestClient):
        """测试API根路径访问"""
        # 访问根路径，应该返回404或重定向到docs
        response = test_client.get("/")
        # FastAPI默认根路径返回404，或者可能重定向到/docs
        assert response.status_code in [404, 307, 301]

    def test_openapi_docs(self, test_client: TestClient):
        """测试OpenAPI文档可访问"""
        response = test_client.get("/docs")
        assert response.status_code == 200
        assert "text/html" in response.headers.get("content-type", "")

    def test_openapi_json(self, test_client: TestClient):
        """测试OpenAPI JSON规范"""
        response = test_client.get("/openapi.json")
        assert response.status_code == 200
        spec = response.json()
        assert "openapi" in spec
        assert "info" in spec
        assert "paths" in spec
