"""
API集成测试
测试所有API接口：
- 正常请求响应
- 异常参数处理
- 并发请求处理
"""
import json
import os
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor

import pytest
from fastapi.testclient import TestClient

from test_api import app


@pytest.fixture(scope="module")
def client():
    """创建测试客户端"""
    with TestClient(app) as c:
        yield c


class TestRootEndpoint:
    """测试根路径端点"""

    def test_root_endpoint(self, client: TestClient):
        """测试根路径返回API信息"""
        response = client.get("/")

        assert response.status_code == 200
        data = response.json()
        assert "name" in data
        assert "version" in data
        assert "endpoints" in data
        assert len(data["endpoints"]) > 0


class TestScanEndpoint:
    """测试扫描API端点"""

    def test_scan_valid_directory(self, client: TestClient):
        """测试扫描有效目录"""
        import tempfile
        with tempfile.TemporaryDirectory() as temp_dir:
            input_dir = Path(temp_dir)
            # 创建测试文件
            (input_dir / "test1.txt").write_text("content1")
            (input_dir / "test2.py").write_text("content2")

            response = client.post("/api/scan", json={"directory": str(input_dir)})

            assert response.status_code == 200
            data = response.json()
            assert data["success"] is True
            assert data["file_count"] == 2
            assert len(data["files"]) == 2

    def test_scan_empty_directory(self, client: TestClient):
        """测试扫描空目录"""
        import tempfile
        with tempfile.TemporaryDirectory() as temp_dir:
            response = client.post("/api/scan", json={"directory": temp_dir})

            assert response.status_code == 200
            data = response.json()
            assert data["success"] is True
            assert data["file_count"] == 0
            assert data["files"] == []

    def test_scan_nonexistent_directory(self, client: TestClient):
        """测试扫描不存在的目录"""
        response = client.post("/api/scan", json={"directory": "/nonexistent/path"})

        assert response.status_code == 404

    def test_scan_file_instead_of_directory(self, client: TestClient):
        """测试扫描文件而非目录"""
        import tempfile
        with tempfile.TemporaryDirectory() as temp_dir:
            test_file = Path(temp_dir) / "test.txt"
            test_file.write_text("content")

            response = client.post("/api/scan", json={"directory": str(test_file)})

            # 文件会被视为空目录
            assert response.status_code == 200

    def test_scan_default_directory(self, client: TestClient):
        """测试使用默认目录扫描"""
        response = client.post("/api/scan", json={})

        # 应该使用默认目录
        assert response.status_code in [200, 404]  # 取决于默认目录是否存在


class TestHashEndpoint:
    """测试哈希计算API端点"""

    def test_hash_existing_file_relative(self, client: TestClient):
        """测试计算相对路径文件的哈希"""
        import tempfile
        with tempfile.TemporaryDirectory() as temp_dir:
            input_dir = Path(temp_dir)
            (input_dir / "test.txt").write_text("Hello, World!")

            response = client.post("/api/hash", json={
                "file_path": str(input_dir / "test.txt"),
                "is_relative": False
            })

            assert response.status_code == 200
            data = response.json()
            assert data["success"] is True
            assert data["hash"] is not None
            assert len(data["hash"]) == 64

    def test_hash_existing_file_absolute(self, client: TestClient):
        """测试计算绝对路径文件的哈希"""
        import tempfile
        with tempfile.TemporaryDirectory() as temp_dir:
            test_file = Path(temp_dir) / "test.txt"
            test_file.write_text("Hello, World!")

            response = client.post("/api/hash", json={
                "file_path": str(test_file),
                "is_relative": False
            })

            assert response.status_code == 200
            data = response.json()
            assert data["success"] is True
            assert data["hash"] is not None

    def test_hash_nonexistent_file(self, client: TestClient):
        """测试计算不存在文件的哈希"""
        response = client.post("/api/hash", json={
            "file_path": "nonexistent.txt",
            "is_relative": True
        })

        assert response.status_code == 200
        data = response.json()
        assert data["success"] is False
        assert "error" in data

    def test_hash_empty_file(self, client: TestClient):
        """测试计算空文件的哈希"""
        import tempfile
        with tempfile.TemporaryDirectory() as temp_dir:
            test_file = Path(temp_dir) / "empty.txt"
            test_file.touch()

            response = client.post("/api/hash", json={
                "file_path": str(test_file),
                "is_relative": False
            })

            assert response.status_code == 200
            data = response.json()
            assert data["success"] is True
            # 空文件的SHA256哈希
            assert data["hash"] == "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"

    def test_hash_bytes_endpoint(self, client: TestClient):
        """测试字节哈希端点"""
        response = client.post("/api/hash/bytes", json={"content": "Hello, World!"})

        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["hash"] is not None
        assert data["content_length"] == 13

    def test_hash_bytes_empty(self, client: TestClient):
        """测试空字节哈希"""
        response = client.post("/api/hash/bytes", json={"content": ""})

        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["hash"] == "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"


class TestBackupEndpoint:
    """测试备份API端点"""

    def test_backup_all_files(self, client: TestClient):
        """测试备份所有文件"""
        import tempfile
        with tempfile.TemporaryDirectory() as temp_dir:
            input_dir = Path(temp_dir) / "input"
            output_dir = Path(temp_dir) / "output"
            input_dir.mkdir()
            output_dir.mkdir()

            # 创建测试文件
            (input_dir / "file1.txt").write_text("content1")
            (input_dir / "file2.txt").write_text("content2")

            # 创建规则文件
            rules = {".txt": True}
            (input_dir / "backup_rules.json").write_text(json.dumps(rules))

            response = client.post("/api/backup", json={
                "input_dir": str(input_dir),
                "output_dir": str(output_dir),
                "file_list": None
            })

            assert response.status_code == 200
            data = response.json()
            assert data["success"] is True
            assert data["total_files"] == 2
            assert data["backed_up_count"] == 2

    def test_backup_specific_files(self, client: TestClient):
        """测试备份指定文件列表"""
        import tempfile
        with tempfile.TemporaryDirectory() as temp_dir:
            input_dir = Path(temp_dir) / "input"
            output_dir = Path(temp_dir) / "output"
            input_dir.mkdir()
            output_dir.mkdir()

            # 创建测试文件
            (input_dir / "file1.txt").write_text("content1")
            (input_dir / "file2.txt").write_text("content2")

            response = client.post("/api/backup", json={
                "input_dir": str(input_dir),
                "output_dir": str(output_dir),
                "file_list": ["file1.txt"]
            })

            assert response.status_code == 200
            data = response.json()
            assert data["success"] is True
            assert data["total_files"] == 1

    def test_backup_with_exclusions(self, client: TestClient):
        """测试备份时排除某些文件"""
        import tempfile
        with tempfile.TemporaryDirectory() as temp_dir:
            input_dir = Path(temp_dir) / "input"
            output_dir = Path(temp_dir) / "output"
            input_dir.mkdir()
            output_dir.mkdir()

            # 创建测试文件
            (input_dir / "file1.txt").write_text("content1")
            (input_dir / "file2.log").write_text("content2")

            # 创建规则文件 - 排除.log
            rules = {".txt": True, ".log": False}
            (input_dir / "backup_rules.json").write_text(json.dumps(rules))

            response = client.post("/api/backup", json={
                "input_dir": str(input_dir),
                "output_dir": str(output_dir),
                "file_list": None
            })

            assert response.status_code == 200
            data = response.json()
            assert data["success"] is True
            assert data["backed_up_count"] == 1
            assert "file1.txt" in data["backed_up_files"]

    def test_backup_nonexistent_input_dir(self, client: TestClient):
        """测试备份不存在的输入目录"""
        response = client.post("/api/backup", json={
            "input_dir": "/nonexistent/input",
            "output_dir": "/nonexistent/output",
            "file_list": None
        })

        assert response.status_code == 404

    def test_backup_nested_directories(self, client: TestClient):
        """测试备份嵌套目录结构"""
        import tempfile
        with tempfile.TemporaryDirectory() as temp_dir:
            input_dir = Path(temp_dir) / "input"
            output_dir = Path(temp_dir) / "output"
            input_dir.mkdir()
            output_dir.mkdir()

            # 创建嵌套目录
            (input_dir / "level1" / "level2").mkdir(parents=True)
            (input_dir / "level1" / "file1.txt").write_text("content1")
            (input_dir / "level1" / "level2" / "file2.txt").write_text("content2")

            response = client.post("/api/backup", json={
                "input_dir": str(input_dir),
                "output_dir": str(output_dir),
                "file_list": None
            })

            assert response.status_code == 200
            data = response.json()
            assert data["success"] is True

            # 验证目录结构被保留
            assert (output_dir / "level1" / "file1.txt").exists()
            assert (output_dir / "level1" / "level2" / "file2.txt").exists()


class TestReportEndpoint:
    """测试报告API端点"""

    def test_get_report_after_backup(self, client: TestClient):
        """测试备份后获取报告"""
        import tempfile
        import time
        with tempfile.TemporaryDirectory() as temp_dir:
            input_dir = Path(temp_dir) / "input"
            output_dir = Path(temp_dir) / "output"
            input_dir.mkdir()
            output_dir.mkdir()

            # 创建测试文件和规则
            (input_dir / "test.txt").write_text("content")
            rules = {".txt": True}
            (input_dir / "backup_rules.json").write_text(json.dumps(rules))

            # 执行备份
            client.post("/api/backup", json={
                "input_dir": str(input_dir),
                "output_dir": str(output_dir),
                "file_list": None
            })

            # 等待报告生成
            time.sleep(0.5)

            # 获取报告
            response = client.get("/api/report")

            assert response.status_code == 200
            data = response.json()
            # 报告可能成功也可能失败，取决于后台任务完成情况
            assert "success" in data

    def test_get_report_without_backup(self, client: TestClient):
        """测试未备份时获取报告"""
        response = client.get("/api/report")

        # 应该返回失败，因为没有报告文件
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is False or data.get("report") is None


class TestRulesEndpoint:
    """测试规则API端点"""

    def test_get_rules(self, client: TestClient):
        """测试获取当前规则"""
        response = client.get("/api/rules")

        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert "rules" in data

    def test_update_rules(self, client: TestClient):
        """测试更新规则"""
        import tempfile
        with tempfile.TemporaryDirectory() as temp_dir:
            input_dir = Path(temp_dir) / "input"
            input_dir.mkdir()

            # 先修补配置
            import config.settings
            original_rules_path = config.settings.RULES_FILE_PATH
            config.settings.RULES_FILE_PATH = str(input_dir / "backup_rules.json")

            try:
                new_rules = {
                    ".txt": True,
                    ".py": False,
                    ".csv": True,
                }

                response = client.post("/api/rules", json={"rules": new_rules})

                assert response.status_code == 200
                data = response.json()
                assert data["success"] is True
                assert data["message"] == "规则更新成功"
            finally:
                config.settings.RULES_FILE_PATH = original_rules_path

    def test_update_invalid_rules_format(self, client: TestClient):
        """测试更新无效格式的规则"""
        response = client.post("/api/rules", json={"rules": "not a dict"})

        # FastAPI会自动验证并返回422
        assert response.status_code == 422

    def test_update_rules_empty(self, client: TestClient):
        """测试更新为空规则"""
        import tempfile
        with tempfile.TemporaryDirectory() as temp_dir:
            input_dir = Path(temp_dir) / "input"
            input_dir.mkdir()

            import config.settings
            original_rules_path = config.settings.RULES_FILE_PATH
            config.settings.RULES_FILE_PATH = str(input_dir / "backup_rules.json")

            try:
                response = client.post("/api/rules", json={"rules": {}})

                assert response.status_code == 200
                data = response.json()
                assert data["success"] is True
            finally:
                config.settings.RULES_FILE_PATH = original_rules_path


class TestStatusEndpoint:
    """测试状态API端点"""

    def test_get_status(self, client: TestClient):
        """测试获取应用状态"""
        response = client.get("/api/status")

        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert "input_dir" in data
        assert "output_dir" in data
        assert "rules_file" in data
        assert "report_file" in data


class TestErrorHandling:
    """测试错误处理"""

    def test_invalid_json_body(self, client: TestClient):
        """测试无效的JSON请求体"""
        response = client.post(
            "/api/scan",
            data="invalid json",
            headers={"Content-Type": "application/json"}
        )

        assert response.status_code == 422

    def test_missing_required_field(self, client: TestClient):
        """测试缺少必需字段"""
        response = client.post("/api/hash", json={})

        assert response.status_code == 422

    def test_invalid_method(self, client: TestClient):
        """测试无效的HTTP方法"""
        response = client.get("/api/scan")  # GET而不是POST

        assert response.status_code == 405

    def test_nonexistent_endpoint(self, client: TestClient):
        """测试不存在的端点"""
        response = client.get("/api/nonexistent")

        assert response.status_code == 404


class TestConcurrentRequests:
    """测试并发请求处理"""

    def test_concurrent_hash_requests(self, client: TestClient):
        """测试并发哈希计算请求"""
        import tempfile
        with tempfile.TemporaryDirectory() as temp_dir:
            # 创建多个文件
            for i in range(5):
                (Path(temp_dir) / f"file{i}.txt").write_text(f"content{i}")

            # 并发发送多个哈希请求
            def hash_request(i):
                return client.post("/api/hash", json={
                    "file_path": str(Path(temp_dir) / f"file{i}.txt"),
                    "is_relative": False
                })

            with ThreadPoolExecutor(max_workers=5) as executor:
                futures = [executor.submit(hash_request, i) for i in range(5)]
                results = [f.result() for f in futures]

            # 所有请求都应该成功
            for response in results:
                assert response.status_code == 200
                data = response.json()
                assert data["success"] is True
                assert data["hash"] is not None

    def test_rapid_successive_requests(self, client: TestClient):
        """测试快速连续请求"""
        import tempfile
        with tempfile.TemporaryDirectory() as temp_dir:
            test_file = Path(temp_dir) / "test.txt"
            test_file.write_text("content")

            # 快速连续发送10个请求
            responses = []
            for _ in range(10):
                response = client.post("/api/hash", json={
                    "file_path": str(test_file),
                    "is_relative": False
                })
                responses.append(response)

            # 所有请求都应该成功
            for response in responses:
                assert response.status_code == 200
                assert response.json()["success"] is True


class TestEndToEndWorkflow:
    """测试端到端工作流"""

    def test_complete_backup_workflow(self, client: TestClient):
        """测试完整的备份工作流"""
        import tempfile
        import time
        with tempfile.TemporaryDirectory() as temp_dir:
            input_dir = Path(temp_dir) / "input"
            output_dir = Path(temp_dir) / "output"
            input_dir.mkdir()
            output_dir.mkdir()

            # 创建测试文件
            (input_dir / "doc1.txt").write_text("Document 1")
            (input_dir / "doc2.txt").write_text("Document 2")

            # 创建规则文件
            rules = {".txt": True}
            (input_dir / "backup_rules.json").write_text(json.dumps(rules))

            # 1. 扫描目录
            scan_response = client.post("/api/scan", json={"directory": str(input_dir)})
            assert scan_response.status_code == 200
            scan_data = scan_response.json()
            assert scan_data["success"] is True

            # 2. 计算哈希
            hash_response = client.post("/api/hash", json={
                "file_path": str(input_dir / "doc1.txt"),
                "is_relative": False
            })
            assert hash_response.status_code == 200
            assert hash_response.json()["success"] is True

            # 3. 执行备份
            backup_response = client.post("/api/backup", json={
                "input_dir": str(input_dir),
                "output_dir": str(output_dir),
                "file_list": None
            })
            assert backup_response.status_code == 200
            backup_data = backup_response.json()
            assert backup_data["success"] is True

            # 4. 获取状态
            status_response = client.get("/api/status")
            assert status_response.status_code == 200
            status_data = status_response.json()
            assert status_data["success"] is True

            # 验证文件被备份
            assert (output_dir / "doc1.txt").exists()
            assert (output_dir / "doc2.txt").exists()
