# 在线所罗门学习风格测评器 MVP

基于 PRD、流程图、线框图与技术栈要求实现的前后端分离 MVP 骨架。

## 项目结构

```text
learning-style/
├─ backend/                 # Django + SQLite + REST API
├─ frontend/                # Vue3 + Vite 单页应用
├─ deploy/                  # Nginx 部署示例
├─ docs/                    # PRD、流程图、线框图、技术栈说明
└─ README.md
```

## 已实现的 MVP 能力

- 测评首页与隐私同意
- 44 题顺序作答、上一题/下一题、进度条展示
- 前端本地缓存，刷新后恢复未提交答案
- 提交前未答校验，并定位首个未答题
- Django 评分引擎，按四维度生成倾向与强度
- 结果报告页展示与 PDF 下载
- 会话、答案、结果持久化到 SQLite
- 基础埋点事件接口与按日聚合统计接口
- Nginx 前后端部署代理示例

## 技术实现说明

### 前端
- Vue3 + Vue Router + Vite
- 使用本地存储保障未提交作答恢复
- 使用 REST API 对接后端

### 后端
- Django + Django REST Framework
- SQLite 持久化会话、答案、结果与埋点事件
- ReportLab 生成 PDF 报告

## 本地启动

### 1. 启动后端

在 Windows PowerShell 中执行：

```powershell
cd backend
C:/Users/chennao/AppData/Local/Programs/Python/Python39/python.exe -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py test
python manage.py runserver 127.0.0.1:8000
```

说明：
- 如不使用虚拟环境，也可直接使用系统 Python 执行上述命令。
- 默认数据库文件为 `backend/db.sqlite3`。

### 2. 启动前端

新开一个终端执行：

```powershell
cd frontend
npm install
npm run dev
```

默认访问地址：
- 前端：http://127.0.0.1:5173
- 后端：http://127.0.0.1:8000
- 健康检查：http://127.0.0.1:8000/api/v1/health/

## 关键接口

- `GET /api/v1/health/`：服务健康检查
- `GET /api/v1/questionnaire/`：获取题库与版本信息
- `POST /api/v1/sessions/`：开始测评，创建匿名会话
- `POST /api/v1/sessions/{session_id}/submit/`：提交 44 题答案并生成结果
- `GET /api/v1/results/{token}/`：查看结果详情
- `GET /api/v1/results/{token}/pdf/`：下载 PDF 报告
- `POST /api/v1/events/`：上报埋点事件
- `GET /api/v1/metrics/daily/?date=2026-03-24`：查看按日聚合指标

## 与 PRD 的对应关系

- 严格保留 MVP 范围内的三页核心流程：首页、作答页、结果页
- 结果能力采用当前 PRD 已确认的“PDF 导出”版本
- 评分逻辑为可复现纯函数，满足稳定性与测试要求
- 提交校验、重复提交保护、结果访问控制均已实现

## HI-AI 协同开发建议

- 前端优先调整 `frontend/src/pages/` 内页面行为与文案
- 后端评分与报告逻辑集中在 `backend/assessment/services.py`
- 题库文案集中在 `backend/assessment/question_bank.py`
- 接口契约可从 `frontend/src/api/client.js` 与 `backend/assessment/views.py` 同步维护

## 后续可扩展但当前未实现的能力

- 教师班级管理后台
- 登录体系与用户中心
- 多语言支持
- AI 学习计划生成
- PDF 样式模板精细化
