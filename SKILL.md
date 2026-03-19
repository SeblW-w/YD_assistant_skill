---
name: shadowbot-rpa-scheduler
description: 专门用于调度和管理影刀RPA任务。支持启动应用、启动任务、查询任务状态、获取运行日志、管理机器人等操作。当用户提到“运行影刀应用”、“启动RPA任务”、“查看影刀日志”、“检查机器人状态”或“管理影刀工作队列”时，务必使用此技能。即使没有明确提到“调度”，只要涉及影刀OpenAPI的操作，都应考虑使用此技能。
---

# 影刀RPA调度技能 (ShadowBot RPA Scheduler)

本技能允许 Claude 通过影刀 OpenAPI 调度和管理 RPA 任务，具备完整的原子化操作能力。

## 核心原子化能力

### 1. 鉴权与配置 (Auth & Config)
- **记忆管理**: 支持通过 `save_config` 持久化 AK/SK，通过 `load_config` 检查现有配置。
- **动态获取**: 如果配置缺失，**必须**主动询问用户提供 `accessKeyId` 和 `accessKeySecret`。

### 2. 应用管理 (App Management)
- **发现**: `list_apps` 支持按名称搜索应用。
- **参数查询**: `get_app_params` 获取应用主流程的参数结构，用于辅助用户填写启动参数。

### 3. 机器人管理 (Robot Management)
- **状态监控**: `list_robots` 支持按状态（如 `idle` 空闲, `busy` 忙碌, `offline` 离线）筛选机器人。

### 4. 执行调度 (Execution)
- **Job (应用)**: `start_job`, `stop_job`, `query_job`。
- **Task (任务)**: `list_schedules`, `start_task`。

### 5. 监控与日志 (Monitoring & Logs)
- **实时日志**: `query_log` (轮询获取最新日志)。

### 6. 辅助功能 (Utilities)
- **文件上传**: `upload_file` 上传文件并获取 `fileKey`。

## 交互模式建议

### 场景 A：用户想运行某个应用但不知道 UUID
1. 调用 `list_apps --app_name "应用名称"`。
2. 展示结果并询问：“我找到了以下应用，请问您想运行哪一个？”
3. 用户确认后，记录 `appId`。

### 场景 B：启动应用前想确保有空闲机器人
1. 调用 `list_robots --status "idle"`。
2. 如果有空闲机器人，告知用户并建议启动。

### 场景 C：应用需要输入参数
1. 调用 `get_app_params --robot_uuid "UUID"`。
2. 根据返回的参数结构，引导用户输入必要的参数。

## 推荐操作流程

1. **检查鉴权**: `load_config` -> (若失败) 询问用户 -> `save_config`。
2. **定位对象**: `list_apps` (找应用) 或 `list_robots` (看状态)。
3. **执行操作**: `start_job` 或 `start_task`。
4. **跟踪反馈**: `query_job` -> `query_log`。

## 注意事项
- 所有的 API 调用都需要有效的 AK/SK。
- 始终通过 `scripts/shadowbot_client.py` 进行操作。
- 在信息不足或存在歧义时，**先询问，后执行**。
