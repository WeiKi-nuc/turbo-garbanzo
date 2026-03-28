"""
FastAPI测试服务接口
"""
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import List, Dict, Optional, Any
import sys
import os

# 将项目根目录添加到Python路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'turbo-garbanzo - pro'))

from core.scanner import (
    scan_directory,
    get_absolute_path,
    get_relative_path,
)
from core.hasher import (
    calculate_sha256,
    calculate_sha256_from_bytes,
)
from core.backup import (
    load_backup_rules,
    should_backup,
    backup_file,
    backup_files,
)
from core.reporter import (
    create_report_data,
    generate_report,
)
from utils.file_utils import (
    safe_write_json,
    safe_read_json,
    ensure_directory_exists,
)

app = FastAPI(title="文件备份工具测试API", version="1.0")


class ScanRequest(BaseModel):
    directory: Optional[str] = None


class HashRequest(BaseModel):
    file_path: str


class BackupRequest(BaseModel):
    input_dir: Optional[str] = None
    output_dir: Optional[str] = None
    file_list: Optional[List[str]] = None


class RulesUpdateRequest(BaseModel):
    rules: Dict[str, bool]


class ReportDataRequest(BaseModel):
    all_files: List[str]
    file_hashes: Dict[str, str]
    backed_up_files: List[str]
    input_dir: Optional[str] = None


@app.post("/api/scan", summary="扫描目录获取文件列表")
async def api_scan(request: ScanRequest = ScanRequest()):
    """
    扫描指定目录，返回所有文件的相对路径列表
    """
    try:
        directory = request.directory
        if directory and not os.path.exists(directory):
            raise HTTPException(status_code=400, detail=f"目录不存在: {directory}")
        
        files = scan_directory(directory) if directory else scan_directory()
        return {
            "success": True,
            "directory": directory or "默认输入目录",
            "file_count": len(files),
            "files": files
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"扫描失败: {str(e)}")


@app.post("/api/hash", summary="计算文件哈希值")
async def api_hash(request: HashRequest):
    """
    计算指定文件的SHA-256哈希值
    """
    if not request.file_path:
        raise HTTPException(status_code=400, detail="文件路径不能为空")
    
    if not os.path.exists(request.file_path):
        raise HTTPException(status_code=404, detail=f"文件不存在: {request.file_path}")
    
    if os.path.isdir(request.file_path):
        raise HTTPException(status_code=400, detail="路径是目录，不是文件")
    
    file_hash = calculate_sha256(request.file_path)
    if file_hash is None:
        raise HTTPException(status_code=500, detail="哈希计算失败")
    
    return {
        "success": True,
        "file_path": request.file_path,
        "sha256": file_hash
    }


@app.post("/api/backup", summary="执行备份操作")
async def api_backup(request: BackupRequest = BackupRequest()):
    """
    执行文件备份操作
    """
    try:
        input_dir = request.input_dir
        output_dir = request.output_dir
        
        # 加载备份规则
        rules = load_backup_rules()
        
        # 获取文件列表
        if request.file_list:
            file_list = request.file_list
        else:
            file_list = scan_directory(input_dir) if input_dir else scan_directory()
        
        # 执行备份
        backed_up = backup_files(file_list, rules, input_dir or "", output_dir or "")
        
        return {
            "success": True,
            "total_files": len(file_list),
            "backed_up_count": len(backed_up),
            "backed_up_files": backed_up,
            "skipped_files": [f for f in file_list if f not in backed_up]
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"备份失败: {str(e)}")


@app.get("/api/report", summary="获取备份报告")
async def api_get_report():
    """
    获取最新的备份报告
    """
    from config.settings import REPORT_FILE_PATH
    
    if not os.path.exists(REPORT_FILE_PATH):
        # 生成新报告
        rules = load_backup_rules()
        all_files = scan_directory()
        file_hashes = {f: calculate_sha256(get_absolute_path(f)) or "" for f in all_files}
        backed_up_files = backup_files(all_files, rules)
        report_data = create_report_data(all_files, file_hashes, backed_up_files)
        generate_report(report_data)
    
    report = safe_read_json(REPORT_FILE_PATH, {})
    if not report:
        raise HTTPException(status_code=404, detail="报告不存在或读取失败")
    
    return {
        "success": True,
        "report": report
    }


@app.post("/api/report/create", summary="创建报告数据")
async def api_create_report(request: ReportDataRequest):
    """
    根据提供的数据创建报告
    """
    try:
        report_data = create_report_data(
            all_files=request.all_files,
            file_hashes=request.file_hashes,
            backed_up_files=request.backed_up_files,
            input_dir=request.input_dir or ""
        )
        
        return {
            "success": True,
            "report_data": report_data
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"创建报告数据失败: {str(e)}")


@app.post("/api/rules", summary="更新备份规则")
async def api_update_rules(request: RulesUpdateRequest):
    """
    更新备份规则文件
    """
    from config.settings import RULES_FILE_PATH
    
    if not request.rules:
        raise HTTPException(status_code=400, detail="规则不能为空")
    
    # 确保规则值是布尔类型
    normalized_rules = {ext: bool(value) for ext, value in request.rules.items()}
    
    success = safe_write_json(RULES_FILE_PATH, normalized_rules)
    if not success:
        raise HTTPException(status_code=500, detail="写入规则文件失败")
    
    return {
        "success": True,
        "message": "规则已更新",
        "rules": normalized_rules
    }


@app.get("/api/rules", summary="获取当前备份规则")
async def api_get_rules():
    """
    获取当前的备份规则
    """
    rules = load_backup_rules()
    return {
        "success": True,
        "rules": rules
    }


@app.post("/api/path/absolute", summary="相对路径转绝对路径")
async def api_get_absolute_path(relative_path: str, base_dir: Optional[str] = None):
    """
    将相对路径转换为绝对路径
    """
    try:
        abs_path = get_absolute_path(relative_path, base_dir or "")
        return {
            "success": True,
            "relative_path": relative_path,
            "absolute_path": abs_path
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"转换失败: {str(e)}")


@app.post("/api/path/relative", summary="绝对路径转相对路径")
async def api_get_relative_path(absolute_path: str, base_dir: Optional[str] = None):
    """
    将绝对路径转换为相对路径
    """
    if not os.path.exists(absolute_path):
        raise HTTPException(status_code=404, detail=f"路径不存在: {absolute_path}")
    
    try:
        rel_path = get_relative_path(absolute_path, base_dir or "")
        return {
            "success": True,
            "absolute_path": absolute_path,
            "relative_path": rel_path
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"转换失败: {str(e)}")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
