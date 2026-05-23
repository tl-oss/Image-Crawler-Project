"""
工具模块 - 包含通用的辅助函数
"""
import os
import re
import random
import hashlib
from pathlib import Path
from typing import Optional, List
import pandas as pd
from urllib.parse import urlparse

from .config import Config


def sanitize_filename(filename: str, max_length: int = 100) -> str:
    """
    规范化文件名，移除非法字符，避免文件名冲突
    
    Args:
        filename: 原始文件名
        max_length: 文件名最大长度
        
    Returns:
        规范化后的文件名
    """
    # 移除或替换 Windows 和 Linux 下的非法字符
    filename = re.sub(r'[\\/:*?"<>|]', '_', filename)
    
    # 移除控制字符
    filename = re.sub(r'[\x00-\x1f\x7f-\x9f]', '', filename)
    
    # 去除首尾空格和点
    filename = filename.strip().strip('.')
    
    # 替换连续的空白字符为单个下划线
    filename = re.sub(r'\s+', '_', filename)
    
    # 限制文件名长度
    if len(filename) > max_length:
        # 保留扩展名
        ext = os.path.splitext(filename)[1]
        name_part = filename[:max_length - len(ext)]
        filename = name_part + ext
    
    # 如果文件名为空，使用默认名称
    if not filename:
        filename = 'untitled'
    
    return filename


def get_file_extension(url: str) -> Optional[str]:
    """
    从 URL 中获取文件扩展名
    
    Args:
        url: 图片 URL
        
    Returns:
        文件扩展名（包含点号），如果未找到则返回 None
    """
    # 解析 URL
    parsed = urlparse(url)
    path = parsed.path
    
    # 获取扩展名
    ext = os.path.splitext(path)[1].lower()
    
    # 检查是否是允许的扩展名
    if ext in Config.ALLOWED_EXTENSIONS:
        return ext
    
    # 尝试从查询参数中获取
    if '?' in url:
        query_part = url.split('?')[0]
        ext = os.path.splitext(query_part)[1].lower()
        if ext in Config.ALLOWED_EXTENSIONS:
            return ext
    
    return None


def generate_unique_filename(title: str, url: str) -> str:
    """
    生成唯一的文件名
    
    Args:
        title: 图片标题
        url: 图片 URL
        
    Returns:
        唯一文件名
    """
    # 获取扩展名
    ext = get_file_extension(url) or '.jpg'
    
    # 规范化标题
    clean_title = sanitize_filename(title)
    
    # 使用 URL 的哈希值确保唯一性
    url_hash = hashlib.md5(url.encode('utf-8')).hexdigest()[:8]
    
    # 组合文件名
    filename = f"{clean_title}_{url_hash}{ext}"
    
    return filename


def check_file_exists(filepath: Path) -> bool:
    """
    检查文件是否已存在
    
    Args:
        filepath: 文件路径
        
    Returns:
        文件存在返回 True，否则返回 False
    """
    return filepath.exists() and filepath.stat().st_size > 0


def get_random_user_agent() -> str:
    """
    随机获取一个 User-Agent
    
    Returns:
        User-Agent 字符串
    """
    return random.choice(Config.USER_AGENTS)


def get_downloaded_images(keyword: Optional[str] = None) -> List[dict]:
    """
    获取已下载的图片列表
    
    Args:
        keyword: 可选的关键词过滤
        
    Returns:
        图片信息列表
    """
    images = []
    download_dir = Config.DOWNLOAD_DIR
    
    if not download_dir.exists():
        return images
    
    # 遍历下载目录
    for root, dirs, files in os.walk(download_dir):
        for filename in files:
            filepath = Path(root) / filename
            
            # 只处理图片文件
            if filepath.suffix.lower() not in Config.ALLOWED_EXTENSIONS:
                continue
            
            # 获取相对路径作为关键词目录
            rel_path = filepath.relative_to(download_dir)
            file_keyword = rel_path.parts[0] if len(rel_path.parts) > 1 else 'general'
            
            # 如果指定了关键词，进行过滤
            if keyword and file_keyword.lower() != keyword.lower():
                continue
            
            # 获取文件信息
            stat = filepath.stat()
            images.append({
                'filename': filename,
                'filepath': str(filepath),
                'keyword': file_keyword,
                'size': stat.st_size,
                'size_mb': round(stat.st_size / (1024 * 1024), 2),
                'download_time': stat.st_mtime,
                'url': f'/api/images/file/{rel_path.as_posix()}'
            })
    
    # 按下载时间倒序排列
    images.sort(key=lambda x: x['download_time'], reverse=True)
    
    return images


def save_download_record(records: List[dict]) -> bool:
    """
    保存下载记录到 CSV 文件
    
    Args:
        records: 下载记录列表
        
    Returns:
        保存成功返回 True，否则返回 False
    """
    try:
        csv_file = Config.CSV_FILE
        
        # 如果文件已存在，读取现有数据
        if csv_file.exists():
            existing_df = pd.read_csv(csv_file)
            new_df = pd.DataFrame(records)
            combined_df = pd.concat([existing_df, new_df], ignore_index=True)
            # 去重
            combined_df = combined_df.drop_duplicates(subset=['image_url'], keep='last')
        else:
            combined_df = pd.DataFrame(records)
        
        # 保存到 CSV
        combined_df.to_csv(csv_file, index=False, encoding='utf-8-sig')
        return True
    
    except Exception as e:
        print(f"保存下载记录失败: {e}")
        return False


def format_file_size(size_bytes: int) -> str:
    """
    格式化文件大小为可读格式
    
    Args:
        size_bytes: 字节数
        
    Returns:
        格式化后的大小字符串
    """
    if size_bytes < 1024:
        return f"{size_bytes} B"
    elif size_bytes < 1024 * 1024:
        return f"{size_bytes / 1024:.2f} KB"
    elif size_bytes < 1024 * 1024 * 1024:
        return f"{size_bytes / (1024 * 1024):.2f} MB"
    else:
        return f"{size_bytes / (1024 * 1024 * 1024):.2f} GB"


def extract_image_id(url: str) -> Optional[str]:
    """
    从 Pixabay URL 中提取图片 ID
    
    Args:
        url: Pixabay 图片 URL
        
    Returns:
        图片 ID，如果未找到则返回 None
    """
    # Pixabay URL 格式示例:
    # https://pixabay.com/photos/flower-rose-blossom-bloom-pink-1234567/
    match = re.search(r'(\d+)/?$', url)
    if match:
        return match.group(1)
    return None
