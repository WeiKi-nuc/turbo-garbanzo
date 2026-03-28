"""
FastAPI测试服务
提供文件元数据备份工具的API接口
"""
import json
import os
import tempfile
import shutil
from typing import Any, Dict, List, Optional

from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from core.scanner import scan_directory, get_absolute_path, get_relative_path
from core.hasher import calculate_sha256, calculate_sha256_from_bytes
from core.backup import load_backup_rules, should_backup, backup_file, backup_files
from core.reporter import generate_report, create_report_data, generate_file_info

app = FastAPI(
    title="文件元数据备份工具API",
    description="提供文件扫描、哈希计算、备份和报告生成功能",
    version="1.0.0",
)

app.state.input_dir = os.path.join(os.path.dirname(__file__), "data", "input")
app.state.output_dir = os.path.join(os.path.dirname(__file__), "data", "output")
app.state.rules_path = os.path.join(app.state.input_dir, "backup_rules.json")
app.state.report_path = os.path.join(app.state.output_dir, "backup_report.json")


class ScanRequest(BaseModel):
    directory: str = Field(..., description="要扫描的目录路径")
    recursive: bool = Field(True, description="是否递归扫描子目录")


class ScanResponse(BaseModel):
    success: bool
    files: List[str]
    count: int
    message: str


class HashRequest(BaseModel):
    file_path: str = Field(..., description="文件路径（相对或绝对）")
    base_dir: Optional[str] = Field(None, description="基础目录（用于相对路径转换）")


class HashResponse(BaseModel):
    success: bool
    file_path: str
    hash_value: Optional[str]
    message: str


class BackupRequest(BaseModel):
    input_dir: str = Field(..., description="输入目录路径")
    output_dir: str = Field(..., description="输出目录路径")
    rules: Optional[Dict[str, bool]] = Field(None, description="备份规则（可选，不提供则从文件加载）")
    files: Optional[List[str]] = Field(None, description="要备份的文件列表（可选，不提供则扫描所有文件）")


class BackupResponse(BaseModel):
    success: bool
    backed_up_files: List[str]
    total_files: int
    backed_up_count: int
    message: str


class RulesRequest(BaseModel):
    rules: Dict[str, bool] = Field(..., description="新的备份规则")
    rules_path: Optional[str] = Field(None, description="规则文件保存路径（可选）")


class RulesResponse(BaseModel):
    success: bool
    rules: Dict[str, bool]
    message: str


class ReportResponse(BaseModel):
    success: bool
    report: Optional[Dict[str, Any]]
    message: str


@app.get("/")
async def root():
    return {"message": "文件元数据备份工具API", "version": "1.0.0"}


@app.get("/health")
async def health_check():
    return {"status": "healthy"}


@app.post("/api/scan", response_model=ScanResponse)
async def api_scan_directory(request: ScanRequest):
    try:
        if not os.path.exists(request.directory):
            raise HTTPException(status_code=404, detail=f"目录不存在: {request.directory}")
        
        if not os.path.isdir(request.directory):
            raise HTTPException(status_code=400, detail=f"路径不是目录: {request.directory}")
        
        files = scan_directory(request.directory)
        
        return ScanResponse(
            success=True,
            files=files,
            count=len(files),
            message=f"成功扫描目录，找到 {len(files)} 个文件",
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"扫描目录失败: {str(e)}")


@app.post("/api/hash", response_model=HashResponse)
async def api_calculate_hash(request: HashRequest):
    try:
        file_path = request.file_path
        
        if not os.path.isabs(file_path) and request.base_dir:
            file_path = get_absolute_path(file_path, request.base_dir)
        elif not os.path.isabs(file_path):
            file_path = get_absolute_path(file_path, app.state.input_dir)
        
        if not os.path.exists(file_path):
            raise HTTPException(status_code=404, detail=f"文件不存在: {file_path}")
        
        hash_value = calculate_sha256(file_path)
        
        if hash_value is None:
            return HashResponse(
                success=False,
                file_path=request.file_path,
                hash_value=None,
                message="计算哈希值失败",
            )
        
        return HashResponse(
            success=True,
            file_path=request.file_path,
            hash_value=hash_value,
            message="成功计算哈希值",
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"计算哈希值失败: {str(e)}")


@app.post("/api/backup", response_model=BackupResponse)
async def api_backup_files(request: BackupRequest):
    try:
        if not os.path.exists(request.input_dir):
            raise HTTPException(status_code=404, detail=f"输入目录不存在: {request.input_dir}")
        
        if not os.path.isdir(request.input_dir):
            raise HTTPException(status_code=400, detail=f"输入路径不是目录: {request.input_dir}")
        
        os.makedirs(request.output_dir, exist_ok=True)
        
        if request.rules:
            rules = request.rules
        else:
            rules_path = os.path.join(request.input_dir, "backup_rules.json")
            if os.path.exists(rules_path):
                with open(rules_path, "r", encoding="utf-8") as f:
                    rules = json.load(f)
            else:
                rules = {}
        
        if request.files:
            files_to_backup = request.files
        else:
            files_to_backup = scan_directory(request.input_dir)
        
        backed_up_files = backup_files(
            files_to_backup,
            rules,
            request.input_dir,
            request.output_dir,
        )
        
        return BackupResponse(
            success=True,
            backed_up_files=backed_up_files,
            total_files=len(files_to_backup),
            backed_up_count=len(backed_up_files),
            message=f"备份完成，共处理 {len(files_to_backup)} 个文件，成功备份 {len(backed_up_files)} 个",
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"备份失败: {str(e)}")


@app.get("/api/report", response_model=ReportResponse)
async def api_get_report(report_path: Optional[str] = None):
    try:
        path = report_path or app.state.report_path
        
        if not os.path.exists(path):
            raise HTTPException(status_code=404, detail=f"报告文件不存在: {path}")
        
        with open(path, "r", encoding="utf-8") as f:
            report = json.load(f)
        
        return ReportResponse(
            success=True,
            report=report,
            message="成功获取报告",
        )
    except HTTPException:
        raise
    except json.JSONDecodeError:
        raise HTTPException(status_code=500, detail="报告文件格式错误")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取报告失败: {str(e)}")


@app.post("/api/rules", response_model=RulesResponse)
async def api_update_rules(request: RulesRequest):
    try:
        rules_path = request.rules_path or os.path.join(
            app.state.input_dir, "backup_rules.json"
        )
        
        rules_dir = os.path.dirname(rules_path)
        if rules_dir:
            os.makedirs(rules_dir, exist_ok=True)
        
        with open(rules_path, "w", encoding="utf-8") as f:
            json.dump(request.rules, f, indent=2, ensure_ascii=False)
        
        return RulesResponse(
            success=True,
            rules=request.rules,
            message=f"成功更新备份规则，保存到: {rules_path}",
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"更新规则失败: {str(e)}")


@app.get("/api/rules", response_model=RulesResponse)
async def api_get_rules(rules_path: Optional[str] = None):
    try:
        path = rules_path or os.path.join(app.state.input_dir, "backup_rules.json")
        
        if not os.path.exists(path):
            raise HTTPException(status_code=404, detail=f"规则文件不存在: {path}")
        
        with open(path, "r", encoding="utf-8") as f:
            rules = json.load(f)
        
        return RulesResponse(
            success=True,
            rules=rules,
            message="成功获取备份规则",
        )
    except HTTPException:
        raise
    except json.JSONDecodeError:
        raise HTTPException(status_code=500, detail="规则文件格式错误")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取规则失败: {str(e)}")


@app.post("/api/generate-report")
async def api_generate_report(
    input_dir: str,
    output_dir: str,
    report_path: Optional[str] = None,
):
    try:
        if not os.path.exists(input_dir):
            raise HTTPException(status_code=404, detail=f"输入目录不存在: {input_dir}")
        
        os.makedirs(output_dir, exist_ok=True)
        
        all_files = scan_directory(input_dir)
        
        file_hashes = {}
        for file_path in all_files:
            abs_path = get_absolute_path(file_path, input_dir)
            hash_value = calculate_sha256(abs_path)
            if hash_value:
                file_hashes[file_path] = hash_value
        
        rules_path = os.path.join(input_dir, "backup_rules.json")
        if os.path.exists(rules_path):
            with open(rules_path, "r", encoding="utf-8") as f:
                rules = json.load(f)
        else:
            rules = {}
        
        backed_up_files = backup_files(all_files, rules, input_dir, output_dir)
        
        report_data = create_report_data(all_files, file_hashes, backed_up_files, input_dir)
        
        final_report_path = report_path or os.path.join(output_dir, "backup_report.json")
        success = generate_report(report_data, final_report_path)
        
        if not success:
            raise HTTPException(status_code=500, detail="生成报告失败")
        
        return {
            "success": True,
            "report_path": final_report_path,
            "total_files": len(all_files),
            "backed_up_count": len(backed_up_files),
            "message": "成功生成报告",
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"生成报告失败: {str(e)}")


@app.post("/api/config")
async def api_update_config(
    input_dir: Optional[str] = None,
    output_dir: Optional[str] = None,
    rules_path: Optional[str] = None,
    report_path: Optional[str] = None,
):
    if input_dir:
        app.state.input_dir = input_dir
    if output_dir:
        app.state.output_dir = output_dir
    if rules_path:
        app.state.rules_path = rules_path
    if report_path:
        app.state.report_path = report_path
    
    return {
        "success": True,
        "config": {
            "input_dir": app.state.input_dir,
            "output_dir": app.state.output_dir,
            "rules_path": app.state.rules_path,
            "report_path": app.state.report_path,
        },
        "message": "配置更新成功",
    }


@app.get("/api/config")
async def api_get_config():
    return {
        "success": True,
        "config": {
            "input_dir": app.state.input_dir,
            "output_dir": app.state.output_dir,
            "rules_path": app.state.rules_path,
            "report_path": app.state.report_path,
        },
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
