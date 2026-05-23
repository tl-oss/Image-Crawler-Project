"""
配置模块 - 包含爬虫和 API 的所有配置参数
"""
import os
import random
from pathlib import Path


class Config:
    """
    全局配置类
    """
    
    # ======== 基础路径配置 ========
    # 项目根目录
    BASE_DIR = Path(__file__).resolve().parent.parent
    
    # 图片下载目录
    DOWNLOAD_DIR = BASE_DIR / "downloads"
    
    # CSV 记录文件路径
    CSV_FILE = BASE_DIR / "download_records.csv"
    
    # ======== Pixabay 网站配置 ========
    # 基础搜索 URL
    BASE_URL = "https://pixabay.com"
    
    # 搜索 URL 模板（使用 pixabay 的搜索页面）
    SEARCH_URL = "https://pixabay.com/images/search/{keyword}/?pagi={page}"
    
    # 首页 URL（用于获取 Cookie）
    HOME_URL = "https://pixabay.com/"
    
    # ======== 请求配置 ========
    # 请求超时时间（秒）
    TIMEOUT = 15
    
    # 最小请求间隔时间（秒）
    MIN_REQUEST_DELAY = 1.5
    
    # 最大请求间隔时间（秒）
    MAX_REQUEST_DELAY = 3.0
    
    # 最大重试次数
    MAX_RETRIES = 5
    
    # 重试间隔基数（秒）- 指数退避
    RETRY_DELAY_BASE = 2.0
    
    # User-Agent 列表，用于随机切换（更新到最新版本）
    USER_AGENTS = [
        # Chrome 最新版本 (Windows)
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36",
        # Chrome 最新版本 (Mac)
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 14_4) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 14_5) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36",
        # Firefox 最新版本
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:126.0) Gecko/20100101 Firefox/126.0",
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 14.4; rv:126.0) Gecko/20100101 Firefox/126.0",
        # Edge 最新版本
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36 Edg/124.0.0.0",
        # Safari 最新版本
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 14_4) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.4 Safari/605.1.15",
    ]
    
    # 常见的 Accept-Language
    ACCEPT_LANGUAGES = [
        "zh-CN,zh;q=0.9,en;q=0.8,en-GB;q=0.7,en-US;q=0.6",
        "zh-CN,zh;q=0.9,en;q=0.7",
        "en-US,en;q=0.9,zh-CN;q=0.8,zh;q=0.7",
        "zh-TW,zh;q=0.9,en-US;q=0.8,en;q=0.7",
    ]
    
    # Referer 列表
    REFERERS = [
        "https://pixabay.com/",
        "https://pixabay.com/images/",
        "https://www.google.com/",
        "https://www.bing.com/",
    ]
    
    # sec-ch-ua 头部选项（客户端提示）
    SEC_CH_UA_OPTIONS = [
        '"Chromium";v="124", "Google Chrome";v="124", "Not-A.Brand";v="99"',
        '"Chromium";v="125", "Google Chrome";v="125", "Not-A.Brand";v="99"',
        '"Microsoft Edge";v="124", "Chromium";v="124", "Not-A.Brand";v="99"',
    ]
    
    # sec-ch-ua-platform 选项
    SEC_CH_UA_PLATFORMS = ['"Windows"', '"macOS"', '"Linux"']
    
    # ======== API 配置 ========
    # API 服务地址
    API_HOST = "0.0.0.0"
    
    # API 服务端口
    API_PORT = 8000
    
    # 是否开启调试模式
    DEBUG = True
    
    # CORS 允许的来源
    CORS_ORIGINS = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ]
    
    # ======== 下载配置 ========
    # 默认下载数量
    DEFAULT_DOWNLOAD_COUNT = 10
    
    # 最大下载数量限制
    MAX_DOWNLOAD_COUNT = 100
    
    # 允许的图片扩展名
    ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".gif", ".webp", ".bmp"}
    
    # ======== 方法 ========
    @classmethod
    def ensure_directories(cls):
        """
        确保必要的目录存在
        """
        cls.DOWNLOAD_DIR.mkdir(parents=True, exist_ok=True)
    
    @classmethod
    def get_random_delay(cls) -> float:
        """
        获取随机请求延迟时间
        
        Returns:
            随机延迟时间（秒）
        """
        return random.uniform(cls.MIN_REQUEST_DELAY, cls.MAX_REQUEST_DELAY)
    
    @classmethod
    def get_retry_delay(cls, attempt: int) -> float:
        """
        获取重试延迟时间（指数退避）
        
        Args:
            attempt: 第几次尝试（从 0 开始）
            
        Returns:
            重试延迟时间（秒）
        """
        return cls.RETRY_DELAY_BASE * (2 ** attempt)
    
    @classmethod
    def get_random_accept_language(cls) -> str:
        """
        获取随机的 Accept-Language
        
        Returns:
            Accept-Language 字符串
        """
        return random.choice(cls.ACCEPT_LANGUAGES)
    
    @classmethod
    def get_random_referer(cls) -> str:
        """
        获取随机的 Referer
        
        Returns:
            Referer URL
        """
        return random.choice(cls.REFERERS)
    
    @classmethod
    def get_random_sec_ch_ua(cls) -> str:
        """
        获取随机的 sec-ch-ua 头部
        
        Returns:
            sec-ch-ua 字符串
        """
        return random.choice(cls.SEC_CH_UA_OPTIONS)
    
    @classmethod
    def get_random_sec_ch_ua_platform(cls) -> str:
        """
        获取随机的 sec-ch-ua-platform 头部
        
        Returns:
            sec-ch-ua-platform 字符串
        """
        return random.choice(cls.SEC_CH_UA_PLATFORMS)
    
    @classmethod
    def get_random_sec_ch_ua_mobile(cls) -> str:
        """
        获取随机的 sec-ch-ua-mobile 头部
        
        Returns:
            sec-ch-ua-mobile 字符串
        """
        return "?0"  # 桌面端
