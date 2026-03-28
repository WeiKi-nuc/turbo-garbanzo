"""
FastAPI测试服务：提供文件备份系统的API接口
"""
import os
from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field
from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.responses import JSONResponse
from contextlib import asynccontextmanager

from core.scanner import scan_directory, get_absolute_path, get_relative_path
from core.hasher import calculate_sha256, calculate_sha256_from_bytes
from core.backup import (
    load_backup_rules,
    should_backup,
    backup_file,
    backup_files,
)
from core.reporter import (
    create_report_data,
    generate_report,
    generate_file_info,
)
from config.settings import (
    INPUT_DIR,
    OUTPUT_DIR,
    RULES_FILE_PATH,
    REPORT_FILE_PATH,
)
from utils.file_utils import safe_read_json, safe_write_json


# Pydantic模型定义
class ScanRequest(BaseModel):
    directory: str = Field(default=INPUT_DIR, description="要扫描的目录路径")


class ScanResponse(BaseModel):
    success: bool
    file_count: int
    files: List[str]
    directory: str


class HashRequest(BaseModel):
    file_path: str = Field(description="文件路径（相对或绝对）")
    is_relative: bool = Field(default=True, description="是否为相对路径")


class HashResponse(BaseModel):
    success: bool
    file_path: str
    hash: Optional[str] = None
    error: Optional[str] = None


class BackupRequest(BaseModel):
    input_dir: str = Field(default=INPUT_DIR, description="输入目录")
    output_dir: str = Field(default=OUTPUT_DIR, description="输出目录")
    file_list: Optional[List[str]] = Field(default=None, description="要备份的文件列表，None表示扫描所有文件")


class BackupResponse(BaseModel):
    success: bool
    total_files: int
    backed_up_count: int
    backed_up_files: List[str]
    skipped_files: List[str]


class ReportResponse(BaseModel):
    success: bool
    report: Optional[Dict[str, Any]] = None
    report_path: str
    error: Optional[str] = None


class RulesUpdateRequest(BaseModel):
    rules: Dict[str, bool] = Field(description="备份规则字典，键为扩展名，值为是否备份")


class RulesResponse(BaseModel):
    success: bool
    rules: Dict[str, bool]
    message: str


# 应用状态管理
class AppState:
    def __init__(self):
        self.scan_results: List[str] = []
        self.file_hashes: Dict[str, str] = {}
        self.backed_up_files: List[str] = []
        self.last_report: Optional[Dict[str, Any]] = None


app_state = AppState()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    # 启动时执行
    os.makedirs(INPUT_DIR, exist_ok=True)
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    yield
    # 关闭时执行（清理操作）


app = FastAPI(
    title="文件备份系统测试API",
    description="提供文件扫描、哈希计算、备份和报告生成的API接口",
    version="1.0.0",
    lifespan=lifespan,
)


@app.get("/")
async def root():
    """根路径，返回API信息"""
    return {
        "name": "文件备份系统测试API",
        "version": "1.0.0",
        "endpoints": [
            "POST /api/scan - 扫描目录",
            "POST /api/hash - 计算文件哈希",
            "POST /api/backup - 执行备份",
            "GET /api/report - 获取备份报告",
            "POST /api/rules - 更新备份规则",
        ],
    }


@app.post("/api/scan", response_model=ScanResponse)
async def api_scan(request: ScanRequest):
    """
    扫描目录，返回文件列表
    """
    directory = request.directory

    if not os.path.exists(directory):
        raise HTTPException(status_code=404, detail=f"目录不存在: {directory}")

    if not os.path.isdir(directory):
        raise HTTPException(status_code=400, detail=f"路径不是目录: {directory}")

    try:
        files = scan_directory(directory)
        app_state.scan_results = files

        return ScanResponse(
            success=True,
            file_count=len(files),
            files=files,
            directory=directory,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"扫描失败: {str(e)}")


@app.post("/api/hash", response_model=HashResponse)
async def api_hash(request: HashRequest):
    """
    计算指定文件的哈希值
    """
    if request.is_relative:
        file_path = get_absolute_path(request.file_path, INPUT_DIR)
    else:
        file_path = request.file_path

    if not os.path.exists(file_path):
        return HashResponse(
            success=False,
            file_path=request.file_path,
            error="文件不存在",
        )

    if not os.path.isfile(file_path):
        return HashResponse(
            success=False,
            file_path=request.file_path,
            error="路径不是文件",
        )

    try:
        file_hash = calculate_sha256(file_path)

        if file_hash is None:
            return HashResponse(
                success=False,
                file_path=request.file_path,
                error="哈希计算失败",
            )

        # 存储哈希结果
        rel_path = get_relative_path(file_path, INPUT_DIR) if not request.is_relative else request.file_path
        app_state.file_hashes[rel_path] = file_hash

        return HashResponse(
            success=True,
            file_path=request.file_path,
            hash=file_hash,
        )
    except Exception as e:
        return HashResponse(
            success=False,
            file_path=request.file_path,
            error=str(e),
        )


@app.post("/api/backup", response_model=BackupResponse)
async def api_backup(request: BackupRequest, background_tasks: BackgroundTasks):
    """
    执行备份操作
    """
    input_dir = request.input_dir
    output_dir = request.output_dir

    if not os.path.exists(input_dir):
        raise HTTPException(status_code=404, detail=f"输入目录不存在: {input_dir}")

    # 确保输出目录存在
    os.makedirs(output_dir, exist_ok=True)

    try:
        # 加载备份规则
        rules = load_backup_rules()

        # 获取文件列表
        if request.file_list:
            file_list = request.file_list
        else:
            file_list = scan_directory(input_dir)

        # 执行备份
        backed_up = backup_files(file_list, rules, input_dir, output_dir)

        # 计算跳过的文件
        skipped = [f for f in file_list if f not in backed_up]

        # 更新应用状态
        app_state.backed_up_files = backed_up

        # 计算所有文件的哈希值用于报告
        for file_path in file_list:
            abs_path = os.path.join(input_dir, file_path)
            if os.path.exists(abs_path):
                file_hash = calculate_sha256(abs_path)
                if file_hash:
                    app_state.file_hashes[file_path] = file_hash

        # 在后台生成报告
        background_tasks.add_task(generate_backup_report, file_list, backed_up, input_dir)

        return BackupResponse(
            success=True,
            total_files=len(file_list),
            backed_up_count=len(backed_up),
            backed_up_files=backed_up,
            skipped_files=skipped,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"备份失败: {str(e)}")


def generate_backup_report(all_files: List[str], backed_up_files: List[str], input_dir: str):
    """后台任务：生成备份报告"""
    try:
        report_data = create_report_data(
            all_files,
            app_state.file_hashes,
            backed_up_files,
            input_dir,
        )
        generate_report(report_data)
    except Exception as e:
        print(f"生成报告失败: {e}")


@app.get("/api/report", response_model=ReportResponse)
async def api_report():
    """
    获取备份报告
    """
    try:
        # 尝试读取现有报告
        report = safe_read_json(REPORT_FILE_PATH, default=None)

        if report is None:
            return ReportResponse(
                success=False,
                report_path=REPORT_FILE_PATH,
                error="报告文件不存在",
            )

        app_state.last_report = report

        return ReportResponse(
            success=True,
            report=report,
            report_path=REPORT_FILE_PATH,
        )
    except Exception as e:
        return ReportResponse(
            success=False,
            report_path=REPORT_FILE_PATH,
            error=str(e),
        )


@app.post("/api/rules", response_model=RulesResponse)
async def api_update_rules(request: RulesUpdateRequest):
    """
    更新备份规则
    """
    try:
        # 验证规则格式
        if not isinstance(request.rules, dict):
            raise HTTPException(status_code=400, detail="规则必须是字典格式")

        # 保存规则
        success = safe_write_json(RULES_FILE_PATH, request.rules)

        if not success:
            return RulesResponse(
                success=False,
                rules=request.rules,
                message="规则保存失败",
            )

        return RulesResponse(
            success=True,
            rules=request.rules,
            message="规则更新成功",
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"更新规则失败: {str(e)}")


@app.get("/api/rules")
async def api_get_rules():
    """
    获取当前备份规则
    """
    try:
        rules = load_backup_rules()
        return {
            "success": True,
            "rules": rules,
            "rules_file": RULES_FILE_PATH,
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"加载规则失败: {str(e)}")


@app.get("/api/status")
async def api_status():
    """
    获取应用状态
    """
    return {
        "success": True,
        "input_dir": INPUT_DIR,
        "output_dir": OUTPUT_DIR,
        "rules_file": RULES_FILE_PATH,
        "report_file": REPORT_FILE_PATH,
        "last_scan_count": len(app_state.scan_results),
        "last_backup_count": len(app_state.backed_up_files),
        "hashes_computed": len(app_state.file_hashes),
    }


@app.post("/api/hash/bytes")
async def api_hash_bytes(data: Dict[str, Any]):
    """
    从字节数据计算哈希值（用于测试）
    """
    try:
        content = data.get("content", "")
        if isinstance(content, str):
            content = content.encode("utf-8")

        hash_value = calculate_sha256_from_bytes(content)

        return {
            "success": True,
            "hash": hash_value,
            "content_length": len(content),
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"哈希计算失败: {str(e)}")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
