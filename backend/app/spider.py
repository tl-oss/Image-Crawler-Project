"""
Pixabay 图片爬虫核心模块
包含搜索、解析、下载等核心功能
"""
import os
import io
import time
import json
import random
from pathlib import Path
from typing import List, Optional, Tuple, Dict, Any
from urllib.parse import quote, urljoin

import requests
from bs4 import BeautifulSoup
from tqdm import tqdm

try:
    from curl_cffi import requests as curl_requests
    CURL_CFFI_AVAILABLE = True
except ImportError:
    CURL_CFFI_AVAILABLE = False

from .config import Config
from .utils import (
    generate_unique_filename,
    check_file_exists,
    get_random_user_agent,
    sanitize_filename,
    extract_image_id,
    save_download_record,
)
from .models import ImageInfo, DownloadResult


class PixabaySpider:
    """
    Pixabay 图片爬虫类
    用于搜索和下载 Pixabay 网站的免费公开图片
    """
    
    def __init__(self, use_curl_cffi: bool = True):
        """
        初始化爬虫
        
        Args:
            use_curl_cffi: 是否使用 curl_cffi 绕过 TLS 指纹检测（优先使用）
        """
        # 创建 requests Session，复用连接
        self.session = requests.Session()
        
        # 确保目录存在
        Config.ensure_directories()
        
        # 已处理的 URL 集合，用于去重
        self.processed_urls = set()
        
        # Cookie 是否已初始化
        self._cookies_initialized = False
        
        # 请求计数，用于定期更新 Cookie
        self._request_count = 0
        
        # 是否使用 curl_cffi
        self.use_curl_cffi = use_curl_cffi and CURL_CFFI_AVAILABLE
        
        # 浏览器指纹列表（用于 curl_cffi）
        self._impersonate_options = [
            "chrome124",
            "chrome125",
            "chrome126",
            "chrome120",
            "chrome110",
            "edge124",
            "safari17_0",
            "safari17_2_ios",
        ]
        
        # 存储 Cookie（用于 curl_cffi）
        self._cookie_jar = {}
        
        if self.use_curl_cffi:
            print(f"[爬虫初始化] 启用 curl_cffi 绕过 TLS 指纹检测")
        else:
            if CURL_CFFI_AVAILABLE:
                print(f"[爬虫初始化] curl_cffi 可用，但已禁用")
            else:
                print(f"[爬虫初始化] curl_cffi 不可用，将使用标准 requests")
        
        print("[爬虫初始化完成]")
    
    def _init_cookies(self):
        """
        初始化 Cookie - 先访问首页获取必要的 Cookie
        这是绕过 403 检测的关键步骤
        """
        print("[Cookie 初始化] 正在访问首页获取 Cookie...")
        
        # 如果启用了 curl_cffi，优先使用它
        if self.use_curl_cffi:
            return self._init_cookies_cffi()
        
        try:
            # 先清空现有的 Cookie
            self.session.cookies.clear()
            
            # 更新完整的浏览器请求头
            self._update_headers(referer=None)
            
            # 访问首页获取 Cookie
            response = self.session.get(
                Config.HOME_URL,
                timeout=Config.TIMEOUT,
                allow_redirects=True
            )
            
            if response.status_code == 200:
                self._cookies_initialized = True
                cookie_count = len(self.session.cookies)
                print(f"[Cookie 初始化成功] 获取到 {cookie_count} 个 Cookie")
                
                # 随机延迟
                time.sleep(Config.get_random_delay())
                return True
            else:
                print(f"[Cookie 初始化失败] 状态码: {response.status_code}")
                # 尝试切换到 curl_cffi
                if CURL_CFFI_AVAILABLE and not self.use_curl_cffi:
                    print("[尝试切换] 标准 requests 失败，尝试使用 curl_cffi...")
                    self.use_curl_cffi = True
                    return self._init_cookies_cffi()
                return False
                
        except Exception as e:
            print(f"[Cookie 初始化异常] {e}")
            # 尝试切换到 curl_cffi
            if CURL_CFFI_AVAILABLE and not self.use_curl_cffi:
                print("[尝试切换] 标准 requests 异常，尝试使用 curl_cffi...")
                self.use_curl_cffi = True
                return self._init_cookies_cffi()
            return False
    
    def _init_cookies_cffi(self):
        """
        使用 curl_cffi 初始化 Cookie - 绕过 TLS 指纹检测
        """
        print("[Cookie 初始化] 使用 curl_cffi 访问首页...")
        
        try:
            # 清空 cookie jar
            self._cookie_jar = {}
            
            # 生成请求头
            self._update_headers(referer=None)
            headers = dict(self.session.headers)
            
            # 随机选择浏览器指纹
            impersonate = random.choice(self._impersonate_options)
            
            # 使用 curl_cffi 访问首页
            response = curl_requests.get(
                Config.HOME_URL,
                headers=headers,
                impersonate=impersonate,
                timeout=Config.TIMEOUT,
                allow_redirects=True
            )
            
            if response.status_code == 200:
                # 保存 Cookie
                if hasattr(response, 'cookies'):
                    for cookie in response.cookies:
                        if hasattr(cookie, 'name') and hasattr(cookie, 'value'):
                            self._cookie_jar[cookie.name] = cookie.value
                
                self._cookies_initialized = True
                cookie_count = len(self._cookie_jar)
                print(f"[Cookie 初始化成功] curl_cffi 获取到 {cookie_count} 个 Cookie (模拟: {impersonate})")
                
                # 随机延迟
                time.sleep(Config.get_random_delay())
                return True
            else:
                print(f"[Cookie 初始化失败] curl_cffi 状态码: {response.status_code}")
                return False
                
        except Exception as e:
            print(f"[Cookie 初始化异常] curl_cffi: {e}")
            return False
    
    def _update_headers(self, referer: Optional[str] = None, is_image: bool = False):
        """
        更新请求头，模拟真实浏览器（完整的浏览器指纹）
        
        Args:
            referer: Referer URL
            is_image: 是否是图片请求（会调整 Accept 头）
        """
        if is_image:
            # 图片请求的头
            headers = {
                "User-Agent": get_random_user_agent(),
                "Accept": "image/avif,image/webp,image/apng,image/svg+xml,image/*,*/*;q=0.8",
                "Accept-Language": Config.get_random_accept_language(),
                "Accept-Encoding": "gzip, deflate, br",
                "Connection": "keep-alive",
                "Sec-Fetch-Dest": "image",
                "Sec-Fetch-Mode": "no-cors",
                "Sec-Fetch-Site": "cross-site",
                "Pragma": "no-cache",
                "Cache-Control": "no-cache",
            }
        else:
            # 页面请求的头（完整的浏览器指纹）
            headers = {
                "User-Agent": get_random_user_agent(),
                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7",
                "Accept-Language": Config.get_random_accept_language(),
                "Accept-Encoding": "gzip, deflate, br, zstd",
                "Connection": "keep-alive",
                "Upgrade-Insecure-Requests": "1",
                "Sec-Fetch-Dest": "document",
                "Sec-Fetch-Mode": "navigate",
                "Sec-Fetch-Site": "same-origin" if referer else "none",
                "Sec-Fetch-User": "?1",
                "Cache-Control": "max-age=0",
                # 客户端提示头（Client Hints）
                "sec-ch-ua": Config.get_random_sec_ch_ua(),
                "sec-ch-ua-mobile": Config.get_random_sec_ch_ua_mobile(),
                "sec-ch-ua-platform": Config.get_random_sec_ch_ua_platform(),
                "sec-ch-ua-full-version-list": Config.get_random_sec_ch_ua(),
                "sec-ch-ua-model": '""',
                "sec-ch-ua-platform-version": '"10"',
                # 其他安全头
                "DNT": "1",
                "Priority": "u=0, i",
            }
        
        # 添加 Referer
        if referer:
            headers["Referer"] = referer
        else:
            # 随机选择一个 Referer
            headers["Referer"] = Config.get_random_referer()
        
        self.session.headers.update(headers)
    
    def _make_request(self, url: str, method: str = "GET", **kwargs) -> Optional[requests.Response]:
        """
        发送请求，包含重试机制和异常处理
        优先使用 curl_cffi 绕过 TLS 指纹检测
        
        Args:
            url: 请求 URL
            method: 请求方法
            **kwargs: 其他请求参数
            
        Returns:
            Response 对象，失败返回 None
        """
        # 检查是否需要初始化 Cookie
        if not self._cookies_initialized:
            if not self._init_cookies():
                print("[警告] Cookie 初始化失败，继续尝试请求...")
        
        # 每 10 次请求重新初始化一次 Cookie
        self._request_count += 1
        if self._request_count % 10 == 0:
            print(f"[Cookie 刷新] 每 10 次请求刷新 Cookie...")
            self._init_cookies()
        
        is_image = kwargs.pop('is_image', False)
        
        # 如果启用了 curl_cffi，优先使用它
        if self.use_curl_cffi:
            return self._make_request_cffi(url, method, is_image=is_image, **kwargs)
        
        for attempt in range(Config.MAX_RETRIES):
            try:
                # 每次请求前更新 headers
                referer = kwargs.pop('referer', Config.BASE_URL + '/')
                self._update_headers(referer=referer, is_image=is_image)
                
                # 设置超时
                kwargs.setdefault("timeout", Config.TIMEOUT)
                
                # 不自动重定向（可以手动处理）
                kwargs.setdefault("allow_redirects", True)
                
                # 发送请求
                response = self.session.request(method, url, **kwargs)
                
                # 检查状态码
                response.raise_for_status()
                
                return response
                
            except requests.exceptions.Timeout:
                print(f"[请求超时] 第 {attempt + 1}/{Config.MAX_RETRIES} 次尝试: {url}")
            except requests.exceptions.HTTPError as e:
                status_code = e.response.status_code
                print(f"[HTTP 错误] {status_code}: {url}")
                
                if status_code == 404:
                    return None
                elif status_code == 403:
                    # 403 错误，尝试切换到 curl_cffi
                    print(f"[403 禁止访问] 尝试使用 curl_cffi...")
                    self._cookies_initialized = False
                    if CURL_CFFI_AVAILABLE and not self.use_curl_cffi:
                        self.use_curl_cffi = True
                        self._init_cookies()
                        return self._make_request_cffi(url, method, is_image=is_image, **kwargs)
                    elif attempt < Config.MAX_RETRIES - 1:
                        self._init_cookies()
            except requests.exceptions.ConnectionError:
                print(f"[连接错误] 第 {attempt + 1}/{Config.MAX_RETRIES} 次尝试: {url}")
            except requests.exceptions.RequestException as e:
                print(f"[请求错误] {e}: {url}")
            
            # 重试前等待（指数退避 + 随机延迟）
            if attempt < Config.MAX_RETRIES - 1:
                delay = Config.get_retry_delay(attempt) + random.uniform(0, 1)
                print(f"[等待重试] {delay:.1f} 秒后进行第 {attempt + 2} 次尝试...")
                time.sleep(delay)
        
        print(f"[请求失败] 已达到最大重试次数: {url}")
        return None
    
    def _make_request_cffi(self, url: str, method: str = "GET", **kwargs) -> Optional[requests.Response]:
        """
        使用 curl_cffi 发送请求，绕过 TLS 指纹检测
        
        Args:
            url: 请求 URL
            method: 请求方法
            **kwargs: 其他请求参数
            
        Returns:
            包装后的 Response 对象（兼容 requests.Response 接口），失败返回 None
        """
        is_image = kwargs.pop('is_image', False)
        stream = kwargs.pop('stream', False)
        
        for attempt in range(Config.MAX_RETRIES):
            try:
                # 每次请求前更新 headers
                referer = kwargs.pop('referer', Config.BASE_URL + '/')
                self._update_headers(referer=referer, is_image=is_image)
                headers = dict(self.session.headers)
                
                # 添加 Cookie 到 headers
                if self._cookie_jar:
                    cookie_str = "; ".join([f"{k}={v}" for k, v in self._cookie_jar.items()])
                    headers['Cookie'] = cookie_str
                
                # 设置超时
                timeout = kwargs.get("timeout", Config.TIMEOUT)
                
                # 随机选择浏览器指纹
                impersonate = random.choice(self._impersonate_options)
                
                print(f"[curl_cffi] 模拟浏览器: {impersonate}")
                
                # 使用 curl_cffi 发送请求
                if method.upper() == "GET":
                    response = curl_requests.get(
                        url,
                        headers=headers,
                        impersonate=impersonate,
                        timeout=timeout,
                        allow_redirects=True,
                        stream=stream
                    )
                elif method.upper() == "POST":
                    response = curl_requests.post(
                        url,
                        headers=headers,
                        data=kwargs.get("data"),
                        json=kwargs.get("json"),
                        impersonate=impersonate,
                        timeout=timeout,
                        allow_redirects=True,
                        stream=stream
                    )
                else:
                    response = curl_requests.request(
                        method,
                        url,
                        headers=headers,
                        impersonate=impersonate,
                        timeout=timeout,
                        allow_redirects=True,
                        stream=stream
                    )
                
                # 更新 Cookie
                if hasattr(response, 'cookies'):
                    for cookie in response.cookies:
                        if hasattr(cookie, 'name') and hasattr(cookie, 'value'):
                            self._cookie_jar[cookie.name] = cookie.value
                
                # 检查状态码
                if response.status_code == 200:
                    # 包装成类 requests.Response 对象
                    class WrappedResponse:
                        def __init__(self, resp):
                            self._resp = resp
                            self.status_code = resp.status_code
                            self.headers = dict(resp.headers)
                            self._content = None
                            
                        @property
                        def content(self):
                            if self._content is None:
                                self._content = self._resp.content
                            return self._content
                        
                        @property
                        def text(self):
                            return self._resp.text
                        
                        def iter_content(self, chunk_size=8192):
                            return self._resp.iter_content(chunk_size=chunk_size)
                        
                        def raise_for_status(self):
                            if self.status_code >= 400:
                                raise requests.exceptions.HTTPError(
                                    f"{self.status_code} Error",
                                    response=self
                                )
                    
                    return WrappedResponse(response)
                elif response.status_code == 404:
                    return None
                elif response.status_code == 403:
                    print(f"[curl_cffi 403] 尝试重新初始化 Cookie 和更换浏览器指纹...")
                    self._cookies_initialized = False
                    if attempt < Config.MAX_RETRIES - 1:
                        self._init_cookies_cffi()
                else:
                    print(f"[curl_cffi HTTP 错误] {response.status_code}: {url}")
                
            except Exception as e:
                print(f"[curl_cffi 请求异常] {e}")
            
            # 重试前等待（指数退避 + 随机延迟）
            if attempt < Config.MAX_RETRIES - 1:
                delay = Config.get_retry_delay(attempt) + random.uniform(0, 1)
                print(f"[等待重试] {delay:.1f} 秒后进行第 {attempt + 2} 次尝试...")
                time.sleep(delay)
        
        print(f"[curl_cffi 请求失败] 已达到最大重试次数: {url}")
        
        # 如果 curl_cffi 也失败了，尝试切换回标准 requests
        if self.use_curl_cffi:
            print("[尝试切换] curl_cffi 失败，尝试使用标准 requests...")
            self.use_curl_cffi = False
            self._cookies_initialized = False
        
        return None
    
    def search_images(self, keyword: str, page: int = 1, count: int = 10) -> Tuple[List[ImageInfo], bool]:
        """
        根据关键词搜索图片
        
        Args:
            keyword: 搜索关键词
            page: 页码
            count: 需要获取的图片数量
            
        Returns:
            (图片信息列表, 是否有更多结果)
        """
        print(f"\n{'='*60}")
        print(f"[开始搜索] 关键词: '{keyword}', 页码: {page}, 目标数量: {count}")
        print(f"{'='*60}")
        
        # URL 编码关键词
        encoded_keyword = quote(keyword)
        
        # 构建搜索 URL
        url = Config.SEARCH_URL.format(keyword=encoded_keyword, page=page)
        print(f"[搜索 URL] {url}")
        
        # 发送请求
        response = self._make_request(url)
        if not response:
            print("[搜索失败] 无法获取搜索页面")
            return [], False
        
        # 解析页面
        images = self.parse_image_links(response.text, keyword)
        
        # 去重
        unique_images = []
        seen_urls = set()
        
        for img in images:
            if img.image_url not in seen_urls and img.image_url not in self.processed_urls:
                seen_urls.add(img.image_url)
                unique_images.append(img)
                if len(unique_images) >= count:
                    break
        
        images = unique_images
        
        print(f"[搜索完成] 找到 {len(images)} 张有效图片")
        
        # 判断是否有更多结果（简单判断：如果当前页图片数量足够，假设还有下一页）
        has_more = len(images) >= count
        
        # 随机请求延迟
        delay = Config.get_random_delay()
        print(f"[随机延迟] {delay:.1f} 秒")
        time.sleep(delay)
        
        return images, has_more
    
    def parse_image_links(self, html: str, keyword: str) -> List[ImageInfo]:
        """
        解析 HTML 页面，提取图片信息
        
        Args:
            html: HTML 文本
            keyword: 搜索关键词（用于生成默认标题）
            
        Returns:
            图片信息列表
        """
        images = []
        
        try:
            # 使用 BeautifulSoup 解析 HTML
            soup = BeautifulSoup(html, 'lxml')
            
            # Pixabay 的图片项通常在 div.item 或 a.item 中
            # 查找所有图片链接
            image_items = soup.select('a.item, div.item, figure.item, a[href*="/photos/"]')
            
            print(f"[解析页面] 找到 {len(image_items)} 个图片项")
            
            for idx, item in enumerate(image_items):
                try:
                    # 提取详情页链接
                    detail_url = item.get('href', '')
                    if not detail_url:
                        continue
                    
                    # 确保是完整 URL
                    if detail_url.startswith('/'):
                        detail_url = urljoin(Config.BASE_URL, detail_url)
                    
                    # 只处理 Pixabay 的 photos 链接
                    if '/photos/' not in detail_url:
                        continue
                    
                    # 提取图片 ID
                    img_id = extract_image_id(detail_url)
                    
                    # 查找图片标签
                    img_tag = item.find('img')
                    if not img_tag:
                        continue
                    
                    # 提取图片标题（从 alt 属性）
                    title = img_tag.get('alt', '')
                    if not title:
                        title = img_tag.get('title', '')
                    if not title:
                        title = f"{keyword}_{idx + 1}"
                    
                    # 提取图片 URL（优先使用 data-src 或 srcset）
                    image_url = None
                    
                    # 尝试多种可能的属性
                    possible_attrs = ['data-src', 'src', 'data-lazy', 'data-lazy-src']
                    for attr in possible_attrs:
                        value = img_tag.get(attr, '')
                        if value and value.startswith('http'):
                            image_url = value
                            break
                    
                    # 如果没有找到，尝试从 srcset 中提取
                    if not image_url:
                        srcset = img_tag.get('srcset', '')
                        if srcset:
                            # srcset 格式通常是 "url1 w, url2 w"
                            parts = srcset.split(',')
                            if parts:
                                first_part = parts[0].strip().split()[0]
                                if first_part.startswith('http'):
                                    image_url = first_part
                    
                    # 如果还是没有，尝试从 item 的 data 中获取
                    if not image_url:
                        # 尝试从父元素中获取
                        parent = item.parent
                        if parent:
                            data_attrs = ['data-image', 'data-src', 'data-url']
                            for attr in data_attrs:
                                value = parent.get(attr, '')
                                if value and value.startswith('http'):
                                    image_url = value
                                    break
                    
                    # 提取缩略图 URL
                    thumbnail_url = img_tag.get('src', '')
                    if thumbnail_url and not thumbnail_url.startswith('http'):
                        if thumbnail_url.startswith('/'):
                            thumbnail_url = urljoin(Config.BASE_URL, thumbnail_url)
                    
                    # 提取标签
                    tags = []
                    tag_elements = item.select('.tag, .tags, [class*="tag"]')
                    for tag_elem in tag_elements:
                        tag_text = tag_elem.get_text(strip=True)
                        if tag_text:
                            tags.append(tag_text)
                    
                    # 如果没有找到有效的 image_url，尝试构建一个
                    # Pixabay 的图片 URL 格式通常是:
                    # https://cdn.pixabay.com/photo/YYYY/MM/DD/HH/MM/SS/filename_960_720.jpg
                    if not image_url and thumbnail_url:
                        # 尝试将缩略图 URL 转换为大图 URL
                        image_url = thumbnail_url.replace('_150.', '_960_720.')
                        image_url = image_url.replace('_640.', '_960_720.')
                    
                    # 如果还是没有 URL，跳过
                    if not image_url:
                        print(f"  [跳过] 无法获取图片 URL: {detail_url}")
                        continue
                    
                    # 确保 URL 是完整的
                    if image_url.startswith('//'):
                        image_url = 'https:' + image_url
                    elif image_url.startswith('/'):
                        image_url = urljoin(Config.BASE_URL, image_url)
                    
                    # 创建 ImageInfo 对象
                    image_info = ImageInfo(
                        id=img_id,
                        title=title,
                        detail_url=detail_url,
                        image_url=image_url,
                        thumbnail_url=thumbnail_url if thumbnail_url else image_url,
                        tags=tags,
                    )
                    
                    images.append(image_info)
                    print(f"  [+] 解析成功: {title[:50]}...")
                    
                except Exception as e:
                    print(f"  [解析项错误] {e}")
                    continue
            
        except Exception as e:
            print(f"[解析页面错误] {e}")
        
        print(f"[解析完成] 成功提取 {len(images)} 张图片信息")
        return images
    
    def download_image(self, image_info: ImageInfo, keyword: str) -> DownloadResult:
        """
        下载单张图片
        
        Args:
            image_info: 图片信息
            keyword: 关键词（用于创建子目录）
            
        Returns:
            下载结果
        """
        # 检查是否已经处理过
        if image_info.image_url in self.processed_urls:
            return DownloadResult(
                image_url=image_info.image_url,
                title=image_info.title,
                success=False,
                message="图片已处理过",
                filepath=None,
            )
        
        # 添加到已处理集合
        self.processed_urls.add(image_info.image_url)
        
        try:
            # 创建关键词子目录
            keyword_dir = Config.DOWNLOAD_DIR / sanitize_filename(keyword)
            keyword_dir.mkdir(parents=True, exist_ok=True)
            
            # 生成文件名
            filename = generate_unique_filename(image_info.title, image_info.image_url)
            filepath = keyword_dir / filename
            
            # 检查文件是否已存在
            if check_file_exists(filepath):
                file_size = filepath.stat().st_size
                print(f"  [跳过] 文件已存在: {filename} ({file_size} bytes)")
                return DownloadResult(
                    image_url=image_info.image_url,
                    title=image_info.title,
                    success=True,
                    message="文件已存在，跳过下载",
                    filepath=str(filepath),
                    file_size=file_size,
                )
            
            # 下载图片
            print(f"  [下载中] {image_info.title[:40]}...")
            response = self._make_request(
                image_info.image_url,
                stream=True,
                is_image=True,
                referer=image_info.detail_url
            )
            
            if not response:
                return DownloadResult(
                    image_url=image_info.image_url,
                    title=image_info.title,
                    success=False,
                    message="下载请求失败",
                    filepath=None,
                )
            
            # 获取文件大小
            total_size = int(response.headers.get('content-length', 0))
            
            # 下载并保存文件
            with open(filepath, 'wb') as f:
                if total_size > 0:
                    # 使用进度条
                    for data in response.iter_content(chunk_size=8192):
                        if data:
                            f.write(data)
                else:
                    # 不知道大小，直接写入
                    f.write(response.content)
            
            # 检查文件是否下载成功
            if not check_file_exists(filepath):
                return DownloadResult(
                    image_url=image_info.image_url,
                    title=image_info.title,
                    success=False,
                    message="下载的文件为空或不存在",
                    filepath=None,
                )
            
            file_size = filepath.stat().st_size
            print(f"  [下载成功] {filename} ({file_size} bytes)")
            
            return DownloadResult(
                image_url=image_info.image_url,
                title=image_info.title,
                success=True,
                message="下载成功",
                filepath=str(filepath),
                file_size=file_size,
            )
            
        except Exception as e:
            print(f"  [下载失败] {e}")
            return DownloadResult(
                image_url=image_info.image_url,
                title=image_info.title,
                success=False,
                message=f"下载异常: {str(e)}",
                filepath=None,
            )
        finally:
            # 随机请求延迟
            delay = Config.get_random_delay()
            time.sleep(delay)
    
    def save_images(self, images: List[ImageInfo], keyword: str) -> Dict[str, Any]:
        """
        批量下载保存图片
        
        Args:
            images: 图片信息列表
            keyword: 关键词
            
        Returns:
            下载结果统计
        """
        print(f"\n{'='*60}")
        print(f"[开始批量下载] 关键词: '{keyword}', 数量: {len(images)}")
        print(f"{'='*60}")
        
        results = []
        success_count = 0
        failed_count = 0
        skipped_count = 0
        
        # 使用 tqdm 显示进度条
        for idx, image_info in enumerate(tqdm(images, desc="下载进度", unit="张")):
            print(f"\n[{idx + 1}/{len(images)}]")
            result = self.download_image(image_info, keyword)
            results.append(result)
            
            if result.success:
                if result.message == "文件已存在，跳过下载":
                    skipped_count += 1
                else:
                    success_count += 1
            else:
                failed_count += 1
        
        # 保存下载记录到 CSV
        csv_records = []
        for result in results:
            if result.filepath:
                csv_records.append({
                    'keyword': keyword,
                    'title': result.title,
                    'image_url': result.image_url,
                    'filepath': result.filepath,
                    'file_size': result.file_size,
                    'success': result.success,
                    'message': result.message,
                    'download_time': time.strftime('%Y-%m-%d %H:%M:%S'),
                })
        
        if csv_records:
            save_download_record(csv_records)
        
        # 打印统计
        print(f"\n{'='*60}")
        print(f"[下载完成统计]")
        print(f"  总数: {len(images)}")
        print(f"  成功: {success_count}")
        print(f"  跳过: {skipped_count}")
        print(f"  失败: {failed_count}")
        print(f"  成功率: {(success_count + skipped_count) / len(images) * 100:.1f}%")
        print(f"{'='*60}\n")
        
        return {
            'total': len(images),
            'success_count': success_count,
            'failed_count': failed_count,
            'skipped_count': skipped_count,
            'results': results,
        }
    
    def search_and_download(self, keyword: str, count: int = 10, page: int = 1) -> Dict[str, Any]:
        """
        搜索并下载图片（一站式方法）
        
        Args:
            keyword: 搜索关键词
            count: 下载数量
            page: 起始页码
            
        Returns:
            搜索和下载结果
        """
        # 搜索图片
        images, has_more = self.search_images(keyword, page=page, count=count)
        
        if not images:
            return {
                'success': False,
                'message': '未找到图片',
                'keyword': keyword,
                'total': 0,
                'images': [],
                'download_result': None,
            }
        
        # 下载图片
        download_result = self.save_images(images, keyword)
        
        return {
            'success': True,
            'message': '搜索和下载完成',
            'keyword': keyword,
            'total': len(images),
            'images': images,
            'has_more': has_more,
            'download_result': download_result,
        }
    
    def clear_processed_urls(self):
        """
        清空已处理的 URL 集合
        """
        self.processed_urls.clear()
        print("[已清空已处理 URL 缓存]")


# ======== 便捷函数（供外部直接调用） ========

def search_images(keyword: str, page: int = 1, count: int = 10) -> Tuple[List[ImageInfo], bool]:
    """
    便捷函数：搜索图片
    
    Args:
        keyword: 搜索关键词
        page: 页码
        count: 图片数量
        
    Returns:
        (图片列表, 是否有更多)
    """
    spider = PixabaySpider()
    return spider.search_images(keyword, page, count)


def parse_image_links(html: str, keyword: str) -> List[ImageInfo]:
    """
    便捷函数：解析图片链接
    
    Args:
        html: HTML 文本
        keyword: 关键词
        
    Returns:
        图片列表
    """
    spider = PixabaySpider()
    return spider.parse_image_links(html, keyword)


def download_image(image_info: ImageInfo, keyword: str) -> DownloadResult:
    """
    便捷函数：下载单张图片
    
    Args:
        image_info: 图片信息
        keyword: 关键词
        
    Returns:
        下载结果
    """
    spider = PixabaySpider()
    return spider.download_image(image_info, keyword)


def save_images(images: List[ImageInfo], keyword: str) -> Dict[str, Any]:
    """
    便捷函数：批量保存图片
    
    Args:
        images: 图片列表
        keyword: 关键词
        
    Returns:
        下载结果
    """
    spider = PixabaySpider()
    return spider.save_images(images, keyword)


# ======== 命令行运行入口 ========

def main():
    """
    命令行模式入口
    """
    import argparse
    
    parser = argparse.ArgumentParser(description='Pixabay 图片爬虫（命令行模式）')
    parser.add_argument('-k', '--keyword', type=str, help='搜索关键词', required=True)
    parser.add_argument('-c', '--count', type=int, default=10, help='下载数量（默认10）')
    parser.add_argument('-p', '--page', type=int, default=1, help='起始页码（默认1）')
    
    args = parser.parse_args()
    
    print("\n" + "="*60)
    print("Pixabay 图片爬虫 - 命令行模式")
    print("="*60)
    print(f"关键词: {args.keyword}")
    print(f"数量: {args.count}")
    print(f"页码: {args.page}")
    print("="*60 + "\n")
    
    # 执行搜索和下载
    spider = PixabaySpider()
    result = spider.search_and_download(args.keyword, args.count, args.page)
    
    if result['success']:
        print("\n✓ 任务完成！")
    else:
        print("\n✗ 任务失败！")
        print(f"  原因: {result['message']}")


if __name__ == "__main__":
    main()
