# 识果乐园 · 水果图像识别系统

基于**深度学习**的水果图像识别 Web 系统，支持桃子、苹果、荔枝、香蕉四类水果的识别。
前端 Vue 3 + Vite + Axios，后端 FastAPI + SQLAlchemy，推理直接复用 `fruit-detection`
根目录下已训练好的 5 个 PyTorch 模型权重。

## 目录结构

```
fruit_recognition_web
├── backend                      # FastAPI 后端
│   ├── app
│   │   ├── api                  # 路由层（auth / predict / records / models / stats / admin）
│   │   ├── core                 # 配置、数据库、密码与令牌
│   │   ├── crud                 # 数据访问
│   │   ├── models               # ORM 表模型（users / recognition_records）
│   │   ├── schemas              # Pydantic 请求响应模型
│   │   ├── services             # 推理服务（复用 model_zoo）
│   │   └── main.py              # 应用入口
│   ├── media                    # 上传图片存储（/media/uploads）
│   ├── .env                     # 运行配置（默认 SQLite）
│   ├── .env.example             # 配置模板（含 MySQL 示例）
│   ├── init_db.sql              # MySQL 建库脚本
│   ├── requirements.txt         # 后端依赖
│   └── run.py                   # 一键启动
├── frontend                     # Vue 3 前端
│   ├── src
│   │   ├── api                  # axios 封装
│   │   ├── components           # 复用组件
│   │   ├── router               # 路由与权限守卫
│   │   ├── store                # 登录态
│   │   └── views                # 页面（含 admin 管理端）
│   ├── index.html
│   ├── package.json
│   └── vite.config.js           # 开发代理 /api、/media → 8008
├── README.md
└── 识果乐园项目开发说明.md
```

## 功能一览

**用户端**

| 页面 | 功能 |
| --- | --- |
| 首页 | 系统介绍、四类水果、模型准确率排行、能力矩阵 |
| 智能识别 | 拖拽/点击上传、模型切换、Top-3 概率、推理耗时、自动归档 |
| 摄像头识别 | 浏览器调用摄像头、拍照识别、画面内结果叠加 |
| 识别记录 | 按类别/模型/关键词筛选、详情弹窗、删除、分页 |
| 模型对比 | 5 个模型准确率对比、参数量/体积/耗时、逐类准确率、结论 |
| 个人中心 | 资料与密码修改、累计/今日识别、平均置信度、类别分布、最近记录 |

**管理端**（仅 admin 可进）

| 页面 | 功能 |
| --- | --- |
| 数据仪表盘 | 注册用户、累计识别、今日识别、平均置信度、7 天趋势、类别与模型分布、最新记录 |
| 用户管理 | 搜索、启用/停用、删除（管理员账号受保护） |
| 识别记录 | 全站记录筛选、大图预览、删除 |
| 模型管理 | 权重可用性、准确率、参数量、体积、耗时、逐类准确率 |

## 快速开始

### 1. 启动后端

```powershell
cd d:\fruit-detection\fruit_recognition_web\backend
D:\Python\python.exe run.py
```

服务地址 `http://127.0.0.1:8008`，接口文档 `http://127.0.0.1:8008/docs`。

> 首次启动会自动建表并创建两个账号：
> - 管理员 `admin / admin123`
> - 普通用户 `demo / demo123`

### 2. 打开前端（两种方式）

**方式 A：直接访问（推荐演示用）**

在 `frontend` 目录执行过一次 `npm run build` 后，后端会直接托管构建产物，
浏览器打开 `http://127.0.0.1:8008/` 即可。

**方式 B：前端开发模式**

```powershell
cd d:\fruit-detection\fruit_recognition_web\frontend
npm install
npm run dev
```

访问 `http://127.0.0.1:5173`，`/api` 与 `/media` 已由 Vite 代理到 8008。

## 数据库

默认使用 **SQLite**（`backend/fruit_recognition.db`），零配置即可运行。

切换 MySQL：

1. 执行建库脚本：`mysql -u root -p < backend/init_db.sql`
2. 修改 `backend/.env`：

```ini
DB_ENGINE=mysql
DB_HOST=127.0.0.1
DB_PORT=3306
DB_USER=root
DB_PASSWORD=你的密码
DB_NAME=fruit_recognition
```

3. 重启后端，表结构会自动创建。

## 模型说明

推理不重新定义网络结构，而是复用根目录 `model_zoo.py` 的模型工厂，
因此「训练」与「Web 推理」的预处理、输入尺寸完全一致。

| 模型 | 权重文件 | 输入 | 准确率 |
| --- | --- | --- | --- |
| 自建 CNN | `models/fruit_classification_model.pth` | 128 | 79.61% |
| ResNet18 | `models/resnet18_fruit_model.pth` | 224 | 96.71% |
| AlexNet | `models/alexnet_fruit_model.pth` | 224 | 85.53% |
| ResNet50 预训练微调 | `models/resnet50_pretrained_fruit_model.pth` | 224 | 96.05% |
| ResNet50 从零训练 | `models/resnet50_scratch_fruit_model.pth` | 224 | 76.97% |

模型按需加载并做 LRU 缓存（最多 2 个），避免 ResNet50 / AlexNet 同时常驻占用 2GB 内存。

## 主要接口

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| POST | `/api/auth/register` | 注册 |
| POST | `/api/auth/login` | 登录，返回 Bearer Token |
| GET/PUT | `/api/auth/me` | 当前用户信息 / 修改资料 |
| POST | `/api/predict` | 上传图片识别（multipart：file、model_key、source） |
| GET | `/api/records` | 我的识别记录（分页、筛选） |
| GET/DELETE | `/api/records/{id}` | 记录详情 / 删除 |
| GET | `/api/models` | 模型列表与指标 |
| GET | `/api/models/comparison` | 对比原始数据 |
| GET | `/api/models/fruits` | 支持的类别 |
| GET | `/api/stats/overview` | 我的统计 |
| GET | `/api/admin/overview` | 全站统计 |
| GET | `/api/admin/users` | 用户列表 |
| PUT | `/api/admin/users/{id}/status` | 启用/停用用户 |
| DELETE | `/api/admin/users/{id}` | 删除用户 |
| GET | `/api/admin/records` | 全站记录 |
| DELETE | `/api/admin/records/{id}` | 删除记录 |

## 常见问题

- **识别很慢**：首次调用会加载权重（ResNet50 约 270MB），之后走缓存；纯 CPU 环境下 ResNet18 单张约 15ms。
- **提示「无法连接后端」**：确认 8008 端口的服务已启动，且前端代理地址一致。
- **摄像头打不开**：浏览器需授权摄像头；无摄像头时改用上传识别。
- **中文乱码（MySQL）**：`init_db.sql` 已指定 `utf8mb4`，请确保使用该脚本建库。
