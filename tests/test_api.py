"""
API集成测试
使用TestClient测试所有API接口
"""
import json
import os
import tempfile
import shutil

import pytest
from fastapi.testclient import TestClient

from test_api import app


class TestRootEndpoint:
    """测试根端点"""
    
    @pytest.mark.api
    def test_root_endpoint(self, client: TestClient):
        response = client.get("/")
        
        assert response.status_code == 200
        data = response.json()
        assert "message" in data
        assert "version" in data
    
    @pytest.mark.api
    def test_health_check(self, client: TestClient):
        response = client.get("/health")
        
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"


class TestScanAPI:
    """测试扫描API"""
    
    @pytest.mark.api
    def test_scan_valid_directory(self, client: TestClient, temp_dir: str):
        test_file = os.path.join(temp_dir, "test.txt")
        with open(test_file, "w") as f:
            f.write("test content")
        
        response = client.post("/api/scan", json={
            "directory": temp_dir,
            "recursive": True,
        })
        
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["count"] == 1
        assert "test.txt" in data["files"]
    
    @pytest.mark.api
    def test_scan_empty_directory(self, client: TestClient, empty_dir: str):
        response = client.post("/api/scan", json={
            "directory": empty_dir,
            "recursive": True,
        })
        
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["count"] == 0
        assert data["files"] == []
    
    @pytest.mark.api
    def test_scan_non_existent_directory(self, client: TestClient):
        response = client.post("/api/scan", json={
            "directory": "/non/existent/directory",
            "recursive": True,
        })
        
        assert response.status_code == 404
    
    @pytest.mark.api
    def test_scan_file_instead_of_directory(self, client: TestClient, temp_dir: str):
        test_file = os.path.join(temp_dir, "file.txt")
        with open(test_file, "w") as f:
            f.write("content")
        
        response = client.post("/api/scan", json={
            "directory": test_file,
            "recursive": True,
        })
        
        assert response.status_code == 400
    
    @pytest.mark.api
    def test_scan_multi_level_directory(self, client: TestClient, multi_level_dir: str):
        response = client.post("/api/scan", json={
            "directory": multi_level_dir,
            "recursive": True,
        })
        
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["count"] == 6


class TestHashAPI:
    """测试哈希API"""
    
    @pytest.mark.api
    def test_hash_valid_file(self, client: TestClient, small_file: str):
        response = client.post("/api/hash", json={
            "file_path": small_file,
        })
        
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["hash_value"] is not None
        assert len(data["hash_value"]) == 64
    
    @pytest.mark.api
    def test_hash_non_existent_file(self, client: TestClient, non_existent_file: str):
        response = client.post("/api/hash", json={
            "file_path": non_existent_file,
        })
        
        assert response.status_code == 404
    
    @pytest.mark.api
    def test_hash_empty_file(self, client: TestClient, empty_file: str):
        response = client.post("/api/hash", json={
            "file_path": empty_file,
        })
        
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["hash_value"] is not None
    
    @pytest.mark.api
    def test_hash_with_base_dir(self, client: TestClient, temp_dir: str):
        test_file = os.path.join(temp_dir, "relative_test.txt")
        with open(test_file, "w") as f:
            f.write("relative test")
        
        response = client.post("/api/hash", json={
            "file_path": "relative_test.txt",
            "base_dir": temp_dir,
        })
        
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True


class TestBackupAPI:
    """测试备份API"""
    
    @pytest.mark.api
    def test_backup_files_success(self, client: TestClient, temp_dir: str):
        input_dir = os.path.join(temp_dir, "backup_input")
        output_dir = os.path.join(temp_dir, "backup_output")
        os.makedirs(input_dir)
        os.makedirs(output_dir)
        
        files = {
            "doc.txt": "text content",
            "script.py": "print('hello')",
        }
        
        for filename, content in files.items():
            with open(os.path.join(input_dir, filename), "w") as f:
                f.write(content)
        
        response = client.post("/api/backup", json={
            "input_dir": input_dir,
            "output_dir": output_dir,
            "rules": {".txt": True, ".py": True},
        })
        
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["backed_up_count"] == 2
    
    @pytest.mark.api
    def test_backup_with_exclusion_rules(self, client: TestClient, temp_dir: str):
        input_dir = os.path.join(temp_dir, "exclude_input")
        output_dir = os.path.join(temp_dir, "exclude_output")
        os.makedirs(input_dir)
        os.makedirs(output_dir)
        
        files = {
            "include.txt": "should backup",
            "exclude.log": "should not backup",
        }
        
        for filename, content in files.items():
            with open(os.path.join(input_dir, filename), "w") as f:
                f.write(content)
        
        response = client.post("/api/backup", json={
            "input_dir": input_dir,
            "output_dir": output_dir,
            "rules": {".txt": True, ".log": False},
        })
        
        assert response.status_code == 200
        data = response.json()
        assert data["backed_up_count"] == 1
        assert "include.txt" in data["backed_up_files"]
        assert "exclude.log" not in data["backed_up_files"]
    
    @pytest.mark.api
    def test_backup_non_existent_input(self, client: TestClient):
        response = client.post("/api/backup", json={
            "input_dir": "/non/existent/input",
            "output_dir": "/tmp/output",
        })
        
        assert response.status_code == 404
    
    @pytest.mark.api
    def test_backup_creates_output_directory(self, client: TestClient, temp_dir: str):
        input_dir = os.path.join(temp_dir, "auto_create_input")
        output_dir = os.path.join(temp_dir, "auto_create_output")
        os.makedirs(input_dir)
        
        with open(os.path.join(input_dir, "test.txt"), "w") as f:
            f.write("content")
        
        response = client.post("/api/backup", json={
            "input_dir": input_dir,
            "output_dir": output_dir,
            "rules": {".txt": True},
        })
        
        assert response.status_code == 200
        assert os.path.exists(output_dir)
    
    @pytest.mark.api
    def test_backup_specific_files(self, client: TestClient, temp_dir: str):
        input_dir = os.path.join(temp_dir, "specific_input")
        output_dir = os.path.join(temp_dir, "specific_output")
        os.makedirs(input_dir)
        os.makedirs(output_dir)
        
        files = ["file1.txt", "file2.txt", "file3.txt"]
        for filename in files:
            with open(os.path.join(input_dir, filename), "w") as f:
                f.write(f"content of {filename}")
        
        response = client.post("/api/backup", json={
            "input_dir": input_dir,
            "output_dir": output_dir,
            "rules": {".txt": True},
            "files": ["file1.txt", "file2.txt"],
        })
        
        assert response.status_code == 200
        data = response.json()
        assert data["total_files"] == 2
        assert data["backed_up_count"] == 2


class TestReportAPI:
    """测试报告API"""
    
    @pytest.mark.api
    def test_get_report_success(self, client: TestClient, temp_dir: str):
        report_path = os.path.join(temp_dir, "test_report.json")
        report_data = {
            "generated_at": "2024-01-01 12:00:00",
            "total_files": 2,
            "backed_up_count": 1,
            "files": [
                {"path": "file1.txt", "hash": "hash1", "backed_up": True},
                {"path": "file2.log", "hash": "hash2", "backed_up": False},
            ],
        }
        
        with open(report_path, "w") as f:
            json.dump(report_data, f)
        
        response = client.get("/api/report", params={"report_path": report_path})
        
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["report"]["total_files"] == 2
    
    @pytest.mark.api
    def test_get_report_not_found(self, client: TestClient):
        response = client.get("/api/report", params={
            "report_path": "/non/existent/report.json"
        })
        
        assert response.status_code == 404
    
    @pytest.mark.api
    def test_generate_report(self, client: TestClient, temp_dir: str):
        input_dir = os.path.join(temp_dir, "gen_report_input")
        output_dir = os.path.join(temp_dir, "gen_report_output")
        os.makedirs(input_dir)
        os.makedirs(output_dir)
        
        with open(os.path.join(input_dir, "test.txt"), "w") as f:
            f.write("test content")
        
        rules = {".txt": True}
        with open(os.path.join(input_dir, "backup_rules.json"), "w") as f:
            json.dump(rules, f)
        
        response = client.post("/api/generate-report", params={
            "input_dir": input_dir,
            "output_dir": output_dir,
        })
        
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert os.path.exists(data["report_path"])


class TestRulesAPI:
    """测试规则API"""
    
    @pytest.mark.api
    def test_get_rules_success(self, client: TestClient, temp_dir: str):
        rules_path = os.path.join(temp_dir, "rules.json")
        rules = {".txt": True, ".log": False}
        
        with open(rules_path, "w") as f:
            json.dump(rules, f)
        
        response = client.get("/api/rules", params={"rules_path": rules_path})
        
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["rules"] == rules
    
    @pytest.mark.api
    def test_get_rules_not_found(self, client: TestClient):
        response = client.get("/api/rules", params={
            "rules_path": "/non/existent/rules.json"
        })
        
        assert response.status_code == 404
    
    @pytest.mark.api
    def test_update_rules(self, client: TestClient, temp_dir: str):
        rules_path = os.path.join(temp_dir, "new_rules.json")
        new_rules = {".txt": True, ".py": True, ".log": False}
        
        response = client.post("/api/rules", json={
            "rules": new_rules,
            "rules_path": rules_path,
        })
        
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["rules"] == new_rules
        
        assert os.path.exists(rules_path)
        with open(rules_path, "r") as f:
            saved_rules = json.load(f)
        assert saved_rules == new_rules


class TestConfigAPI:
    """测试配置API"""
    
    @pytest.mark.api
    def test_get_config(self, client: TestClient):
        response = client.get("/api/config")
        
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert "config" in data
        assert "input_dir" in data["config"]
        assert "output_dir" in data["config"]
    
    @pytest.mark.api
    def test_update_config(self, client: TestClient, temp_dir: str):
        new_input = os.path.join(temp_dir, "new_input")
        new_output = os.path.join(temp_dir, "new_output")
        
        response = client.post("/api/config", params={
            "input_dir": new_input,
            "output_dir": new_output,
        })
        
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["config"]["input_dir"] == new_input
        assert data["config"]["output_dir"] == new_output


class TestAPIErrorHandling:
    """测试API错误处理"""
    
    @pytest.mark.api
    def test_invalid_json_request(self, client: TestClient):
        response = client.post(
            "/api/scan",
            content="invalid json",
            headers={"Content-Type": "application/json"},
        )
        
        assert response.status_code == 422
    
    @pytest.mark.api
    def test_missing_required_field(self, client: TestClient):
        response = client.post("/api/scan", json={})
        
        assert response.status_code == 422
    
    @pytest.mark.api
    def test_invalid_field_type(self, client: TestClient):
        response = client.post("/api/scan", json={
            "directory": 12345,
            "recursive": "not a boolean",
        })
        
        assert response.status_code == 422


class TestAPIConcurrency:
    """测试API并发处理"""
    
    @pytest.mark.api
    @pytest.mark.slow
    def test_concurrent_scan_requests(self, client: TestClient, multi_level_dir: str):
        import concurrent.futures
        
        def make_scan_request():
            response = client.post("/api/scan", json={
                "directory": multi_level_dir,
                "recursive": True,
            })
            return response.status_code
        
        with concurrent.futures.ThreadPoolExecutor(max_workers=5) as executor:
            futures = [executor.submit(make_scan_request) for _ in range(10)]
            results = [f.result() for f in concurrent.futures.as_completed(futures)]
        
        assert all(status == 200 for status in results)
    
    @pytest.mark.api
    @pytest.mark.slow
    def test_concurrent_hash_requests(self, client: TestClient, temp_dir: str):
        import concurrent.futures
        
        files = []
        for i in range(5):
            file_path = os.path.join(temp_dir, f"concurrent_{i}.txt")
            with open(file_path, "w") as f:
                f.write(f"content {i}")
            files.append(file_path)
        
        def make_hash_request(file_path):
            response = client.post("/api/hash", json={
                "file_path": file_path,
            })
            return response.status_code
        
        with concurrent.futures.ThreadPoolExecutor(max_workers=5) as executor:
            futures = [executor.submit(make_hash_request, f) for f in files]
            results = [f.result() for f in concurrent.futures.as_completed(futures)]
        
        assert all(status == 200 for status in results)


class TestAPIIntegration:
    """测试API端到端集成"""
    
    @pytest.mark.integration
    def test_full_workflow_via_api(self, client: TestClient, temp_dir: str):
        input_dir = os.path.join(temp_dir, "workflow_input")
        output_dir = os.path.join(temp_dir, "workflow_output")
        os.makedirs(input_dir)
        
        test_files = {
            "document.txt": "document content",
            "script.py": "print('hello')",
            "data.json": '{"key": "value"}',
            "debug.log": "log content",
        }
        
        for filename, content in test_files.items():
            with open(os.path.join(input_dir, filename), "w") as f:
                f.write(content)
        
        rules = {".txt": True, ".py": True, ".json": True, ".log": False}
        rules_path = os.path.join(input_dir, "backup_rules.json")
        with open(rules_path, "w") as f:
            json.dump(rules, f)
        
        scan_response = client.post("/api/scan", json={
            "directory": input_dir,
            "recursive": True,
        })
        assert scan_response.status_code == 200
        scanned_files = scan_response.json()["files"]
        assert len(scanned_files) == 5
        
        hash_response = client.post("/api/hash", json={
            "file_path": os.path.join(input_dir, "document.txt"),
        })
        assert hash_response.status_code == 200
        assert hash_response.json()["success"] is True
        
        backup_response = client.post("/api/backup", json={
            "input_dir": input_dir,
            "output_dir": output_dir,
        })
        assert backup_response.status_code == 200
        backup_data = backup_response.json()
        assert backup_data["backed_up_count"] >= 3
        
        report_response = client.post("/api/generate-report", params={
            "input_dir": input_dir,
            "output_dir": output_dir,
        })
        assert report_response.status_code == 200
        assert report_response.json()["success"] is True
        
        get_report_response = client.get("/api/report", params={
            "report_path": os.path.join(output_dir, "backup_report.json")
        })
        assert get_report_response.status_code == 200
        report = get_report_response.json()["report"]
        assert report["total_files"] == 5
        assert report["backed_up_count"] >= 3
