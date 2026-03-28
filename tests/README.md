# 测试方案说明

## 项目结构

```
tests/
├── conftest.py                 # 测试配置和共享fixtures
├── unit/                       # 单元测试
│   ├── test_scanner.py        # 目录扫描模块测试
│   ├── test_hasher.py         # 哈希计算模块测试
│   ├── test_backup.py         # 备份模块测试
│   └── test_reporter.py       # 报告模块测试
├── integration/               # 集成测试
│   └── test_api_integration.py # API集成测试
└── data/                      # 测试数据目录
```

## 测试覆盖范围

### 1. 目录扫描模块 (test_scanner.py)
- **空目录扫描**: 验证空目录返回空列表
- **多层级目录扫描**: 验证嵌套目录结构正确扫描
- **特殊字符文件名**: 测试包含Unicode和特殊字符的文件名
- **路径转换**: 相对路径与绝对路径相互转换
- **边界条件**: 不存在的目录、隐藏文件、大量文件等

### 2. 哈希计算模块 (test_hasher.py)
- **小文件哈希**: 验证小文件SHA256计算正确
- **大文件分块哈希**: 验证大文件分块读取计算哈希
- **空文件哈希**: 验证空文件返回正确的空哈希值
- **异常处理**: 不存在的文件、权限错误、IO错误
- **字节数据哈希**: 直接从字节计算哈希

### 3. 备份模块 (test_backup.py)
- **按扩展名规则备份**: 验证扩展名过滤规则
- **排除规则**: 验证被排除的文件不备份
- **目录结构保持**: 验证嵌套目录结构被保留
- **覆盖已存在文件**: 验证文件更新机制
- **批量备份**: 验证多个文件批量处理

### 4. 报告模块 (test_reporter.py)
- **报告JSON格式**: 验证报告格式符合规范
- **报告内容完整性**: 验证所有必需字段存在
- **时间戳格式化**: 验证时间戳格式正确
- **文件信息生成**: 验证文件元数据正确收集

### 5. API集成测试 (test_api_integration.py)
- **正常请求响应**: 所有API端点的正常流程
- **异常参数处理**: 无效参数、缺失参数的处理
- **并发请求处理**: 多线程并发请求测试
- **端到端工作流**: 完整备份流程测试

## 运行测试

### 运行所有测试
```bash
python -m pytest tests/ -v
```

### 运行单元测试
```bash
python -m pytest tests/unit -v
```

### 运行集成测试
```bash
python -m pytest tests/integration -v
```

### 生成覆盖率报告
```bash
# 生成终端覆盖率报告
python -m pytest tests/ --cov=core --cov=utils --cov=test_api --cov-report=term

# 生成HTML覆盖率报告
python -m pytest tests/ --cov=core --cov=utils --cov=test_api --cov-report=html

# 生成XML覆盖率报告（用于CI/CD）
python -m pytest tests/ --cov=core --cov=utils --cov=test_api --cov-report=xml
```

## 测试配置

### pytest.ini
- 测试发现配置
- 标记定义（unit, integration, slow, concurrent）
- 日志配置
- 忽略目录

### pyproject.toml
- 项目元数据
- pytest配置
- 覆盖率配置（目标≥80%）
- 依赖管理

## Fixtures说明

### 路径Fixtures
- `temp_directory`: 创建临时目录，测试后自动清理
- `temp_input_output_dirs`: 创建输入输出目录对

### 文件Fixtures
- `empty_file`: 空文件
- `small_text_file`: 小文本文件
- `binary_file`: 二进制文件
- `large_file`: 大文件（1MB）
- `special_chars_file`: 特殊字符文件名
- `nested_directory_structure`: 嵌套目录结构

### 数据Fixtures
- `sample_rules`: 示例备份规则
- `mock_file_hashes`: 模拟文件哈希数据
- `test_client`: FastAPI测试客户端

### 辅助Fixtures
- `create_test_file`: 创建测试文件的函数
- `calculate_expected_hash`: 计算预期哈希的函数
- `patched_settings`: 修补配置设置

## 测试最佳实践

1. **独立性**: 每个测试独立运行，不依赖其他测试
2. **可重复性**: 使用临时目录，测试后清理
3. **边界条件**: 测试空值、极值、异常值
4. **并发安全**: 测试多线程环境下的行为
5. **覆盖率**: 目标代码覆盖率≥80%

## 持续集成

建议在CI/CD流程中运行：
```bash
python -m pytest tests/ --cov=core --cov=utils --cov=test_api --cov-fail-under=80
```

## 注意事项

1. 测试使用临时目录，不会污染实际数据
2. 集成测试使用TestClient，无需启动实际服务器
3. 并发测试使用ThreadPoolExecutor模拟多线程环境
4. 所有测试在Windows和Linux环境下均可运行
