# 🖼️ Pixabay 图片爬虫 - 前后端分离项目

一个完整的前后端分离 Python 图片爬虫项目，用于爬取 Pixabay 网站的公开免费图片，并提供 RESTful API 供前端调用。

## 📋 项目特性

### 后端功能
- ✅ 根据关键词搜索 Pixabay 免费图片
- ✅ 提取图片标题、详情页链接、真实下载地址
- ✅ 自动下载图片到本地文件夹（按关键词分类）
- ✅ 文件名自动规范化，避免非法字符
- ✅ 下载前检查文件是否已存在，避免重复下载
- ✅ 请求失败自动重试和异常处理
- ✅ 自动请求延迟，避免请求频率过高
- ✅ 下载进度与成功/失败状态打印
- ✅ 自动过滤重复链接
- ✅ 支持分页抓取
- ✅ 使用 requests.Session() 复用连接
- ✅ 支持命令行模式运行
- ✅ 下载记录自动保存到 CSV 文件

### 前端功能
- ✅ 关键词搜索输入框
- ✅ 图片列表展示（缩略图 + 标题 + 标签）
- ✅ 单张和批量下载功能
- ✅ 下载进度和状态显示
- ✅ 已下载图片管理
- ✅ 分页显示图片列表
- ✅ 图片预览功能
- ✅ 统计信息展示
- ✅ 关键词快速切换

## 🏗️ 项目目录结构

```
Python 图片爬虫项目/
├── backend/                    # 后端 Python 项目
│   ├── app/                    # 应用包
│   │   ├── __init__.py         # 包初始化
│   │   ├── config.py           # 配置模块
│   │   ├── models.py           # 数据模型（Pydantic）
│   │   ├── utils.py            # 工具函数
│   │   └── spider.py           # 爬虫核心模块
│   ├── downloads/              # 图片下载目录（自动创建）
│   │   └── 关键词/             # 按关键词分类的子目录
│   ├── main.py                 # FastAPI 主程序入口
│   ├── requirements.txt        # Python 依赖
│   └── download_records.csv    # 下载记录（自动生成）
│
├── frontend/                   # 前端 Vue3 项目
│   ├── public/                 # 静态资源
│   ├── src/
│   │   ├── api/                # API 接口封装
│   │   │   └── index.js
│   │   ├── components/         # 组件目录
│   │   ├── utils/              # 工具函数
│   │   │   └── request.js      # Axios 封装
│   │   ├── App.vue             # 主应用组件
│   │   ├── main.js             # 入口文件
│   │   └── style.css           # 全局样式
│   ├── index.html              # HTML 模板
│   ├── package.json            # NPM 依赖
│   └── vite.config.js          # Vite 配置
│
└── README.md                   # 项目说明文档
```

## 🚀 快速开始

### 环境要求

- **Python**: 3.8+
- **Node.js**: 16+
- **npm** 或 **yarn**

### 1. 后端安装与运行

#### 安装依赖

```bash
cd backend
pip install -r requirements.txt
```

#### 方式一：API 服务模式

```bash
cd backend
python main.py
```

服务启动后访问：
- API 地址: http://localhost:8000
- Swagger 文档: http://localhost:8000/docs
- ReDoc 文档: http://localhost:8000/redoc

#### 方式二：命令行模式

```bash
cd backend
python -m app.spider -k "关键词" -c 10 -p 1
```

参数说明：
- `-k, --keyword`: 搜索关键词（必填）
- `-c, --count`: 下载数量（默认 10）
- `-p, --page`: 起始页码（默认 1）

示例：
```bash
python -m app.spider -k "flower" -c 20
```

### 2. 前端安装与运行

#### 安装依赖

```bash
cd frontend
npm install
```

#### 启动开发服务器

```bash
npm run dev
```

访问 http://localhost:5173 即可使用前端界面。

#### 构建生产版本

```bash
npm run build
```

## 📚 API 接口文档

### 1. 搜索图片

**POST** `/api/search`

请求体：
```json
{
  "keyword": "flower",
  "count": 10,
  "page": 1,
  "auto_download": false
}
```

**GET** `/api/search?keyword=flower&count=10&page=1`

响应：
```json
{
  "success": true,
  "message": "搜索成功，找到 10 张图片",
  "keyword": "flower",
  "total": 10,
  "images": [
    {
      "id": "1234567",
      "title": "flower rose blossom bloom pink",
      "detail_url": "https://pixabay.com/photos/flower-rose-1234567/",
      "image_url": "https://cdn.pixabay.com/photo/xxx.jpg",
      "thumbnail_url": "https://cdn.pixabay.com/photo/xxx_150.jpg",
      "tags": ["flower", "rose", "pink"],
      "is_downloaded": false
    }
  ],
  "page": 1,
  "has_more": true
}
```

### 2. 批量下载图片

**POST** `/api/download`

请求体：
```json
{
  "keyword": "flower",
  "images": [
    {
      "title": "flower rose blossom",
      "detail_url": "https://pixabay.com/photos/...",
      "image_url": "https://cdn.pixabay.com/photo/xxx.jpg",
      "thumbnail_url": "https://cdn.pixabay.com/photo/xxx_150.jpg"
    }
  ]
}
```

### 3. 下载单张图片

**POST** `/api/download/single?keyword=flower&image_url=xxx&title=xxx`

### 4. 获取已下载图片列表

**GET** `/api/images?keyword=flower&page=1&page_size=20`

### 5. 获取关键词列表

**GET** `/api/keywords`

### 6. 获取统计信息

**GET** `/api/stats`

### 7. 清空爬虫缓存

**POST** `/api/cache/clear`

### 8. 健康检查

**GET** `/api/health`

## 🛠️ 技术栈

### 后端
- **FastAPI**: 高性能 Python Web 框架
- **requests**: HTTP 请求库
- **BeautifulSoup4**: HTML 解析库
- **lxml**: XML/HTML 解析器
- **pydantic**: 数据验证
- **tqdm**: 进度条显示
- **pandas**: 数据处理（CSV 记录）
- **uvicorn**: ASGI 服务器

### 前端
- **Vue 3**: 渐进式 JavaScript 框架
- **Vite**: 下一代前端构建工具
- **Element Plus**: Vue 3 UI 组件库
- **Axios**: HTTP 客户端

## 📝 核心模块说明

### 后端核心函数

| 函数 | 位置 | 说明 |
|------|------|------|
| `search_images()` | [spider.py](backend/app/spider.py#L116) | 根据关键词搜索图片 |
| `parse_image_links()` | [spider.py](backend/app/spider.py#L171) | 解析 HTML 提取图片信息 |
| `download_image()` | [spider.py](backend/app/spider.py#L314) | 下载单张图片 |
| `save_images()` | [spider.py](backend/app/spider.py#L422) | 批量下载保存图片 |
| `search_and_download()` | [spider.py](backend/app/spider.py#L492) | 一站式搜索并下载 |

### API 路由处理函数

| 路由 | 位置 | 说明 |
|------|------|------|
| `POST /api/search` | [main.py](backend/main.py#L91) | 搜索图片 |
| `POST /api/download` | [main.py](backend/main.py#L158) | 批量下载图片 |
| `GET /api/images` | [main.py](backend/main.py#L251) | 获取已下载图片列表 |
| `GET /api/stats` | [main.py](backend/main.py#L352) | 获取统计信息 |

## 🎯 示例运行效果

### 后端运行示例

```
============================================================
[爬虫初始化完成]
============================================================
[开始搜索] 关键词: 'flower', 页码: 1, 目标数量: 10
============================================================
[搜索 URL] https://pixabay.com/images/search/flower/?pagi=1
[解析页面] 找到 100 个图片项
  [+] 解析成功: Beautiful flowers in the garden...
  [+] 解析成功: Red rose blossom close up...
  ...
[解析完成] 成功提取 50 张图片信息
[搜索完成] 找到 10 张有效图片

============================================================
[开始批量下载] 关键词: 'flower', 数量: 10
============================================================
Downloading: 100%|████████████████| 10/10 [00:15<00:00,  1.5s/it]

============================================================
[下载完成统计]
  总数: 10
  成功: 8
  跳过: 2
  失败: 0
  成功率: 100.0%
============================================================
```

### 前端界面说明

1. **搜索页面**
   - 输入关键词和下载数量
   - 选择「仅搜索」或「自动下载」
   - 点击搜索按钮获取图片列表
   - 勾选需要的图片，点击批量下载

2. **已下载页面**
   - 查看所有已下载的图片
   - 按关键词筛选
   - 预览和管理本地图片

3. **统计信息**
   - 已下载图片总数
   - 关键词分类数量
   - 占用存储空间

## ⚠️ 注意事项

1. **合规使用**: 本项目仅用于学习和研究，请遵守 Pixabay 的使用条款和 robots 协议
2. **免费图片**: 仅爬取 Pixabay 提供的免费公开图片，不涉及版权问题
3. **请求频率**: 程序已内置请求延迟，请勿修改为过短的间隔时间
4. **不涉及**: 不涉及登录、破解、逆向或绕过网站安全机制
5. **版权说明**: 下载的图片版权归原作者所有，请遵循 Pixabay 许可协议

## 🔧 配置说明

主要配置在 [backend/app/config.py](backend/app/config.py) 中：

```python
# 请求超时时间（秒）
TIMEOUT = 10

# 请求间隔时间（秒）
REQUEST_DELAY = 1.0

# 最大重试次数
MAX_RETRIES = 3

# 默认下载数量
DEFAULT_DOWNLOAD_COUNT = 10

# 最大下载数量限制
MAX_DOWNLOAD_COUNT = 100

# API 服务端口
API_PORT = 8000
```

## 📈 扩展建议

1. **增加更多图片来源**: 可以集成 Unsplash、Pexels 等其他免费图片网站
2. **异步下载**: 使用 aiohttp 实现异步并发下载
3. **数据库存储**: 使用 SQLite 或 MySQL 存储下载记录
4. **图片压缩**: 下载后自动压缩或生成不同尺寸
5. **定时任务**: 支持定时自动爬取特定关键词
6. **用户系统**: 增加用户登录和个人下载历史
7. **标签管理**: 支持手动为图片添加标签
8. **图片搜索**: 本地图片内容检索

## 🐛 常见问题

### 1. 搜索不到图片？
- 检查网络连接是否正常
- 确认关键词拼写正确
- Pixabay 网站可能有反爬机制，稍等片刻再试

### 2. 下载失败？
- 检查图片 URL 是否可访问
- 确认下载目录有写入权限
- 查看控制台输出的错误信息

### 3. 前端无法连接后端？
- 确认后端服务已启动（端口 8000）
- 检查 vite.config.js 中的代理配置
- 确认前后端端口没有被占用

## 📄 许可证

MIT License - 仅供学习和研究使用

## 🤝 贡献

欢迎提交 Issue 和 Pull Request！

---

**Happy Coding!** 🎉
