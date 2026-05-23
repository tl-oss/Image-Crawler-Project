"""
数据模型模块 - 定义 API 请求和响应的数据结构
"""
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field


class ImageInfo(BaseModel):
    """
    图片信息模型
    """
    id: Optional[str] = Field(None, description="图片ID")
    title: str = Field(..., description="图片标题")
    detail_url: str = Field(..., description="图片详情页链接")
    image_url: str = Field(..., description="图片真实下载地址")
    thumbnail_url: Optional[str] = Field(None, description="缩略图地址")
    tags: List[str] = Field(default_factory=list, description="图片标签")
    filename: Optional[str] = Field(None, description="本地文件名")
    is_downloaded: bool = Field(False, description="是否已下载")
    file_size: Optional[int] = Field(None, description="文件大小（字节）")


class SearchRequest(BaseModel):
    """
    搜索请求模型
    """
    keyword: str = Field(..., description="搜索关键词", min_length=1, max_length=100)
    count: int = Field(10, description="下载数量", ge=1, le=100)
    page: int = Field(1, description="起始页码", ge=1)
    auto_download: bool = Field(False, description="是否自动下载")


class SearchResponse(BaseModel):
    """
    搜索响应模型
    """
    success: bool = Field(..., description="是否成功")
    message: str = Field(..., description="响应消息")
    keyword: str = Field(..., description="搜索关键词")
    total: int = Field(0, description="找到的图片总数")
    images: List[ImageInfo] = Field(default_factory=list, description="图片列表")
    page: int = Field(1, description="当前页码")
    has_more: bool = Field(False, description="是否有更多结果")


class DownloadRequest(BaseModel):
    """
    下载请求模型
    """
    keyword: str = Field(..., description="关键词（用于创建子目录）")
    images: List[ImageInfo] = Field(..., description="要下载的图片列表")


class DownloadResult(BaseModel):
    """
    单张图片下载结果
    """
    image_url: str = Field(..., description="图片URL")
    title: str = Field(..., description="图片标题")
    success: bool = Field(..., description="是否下载成功")
    message: str = Field(..., description="下载消息")
    filepath: Optional[str] = Field(None, description="本地文件路径")
    file_size: Optional[int] = Field(None, description="文件大小（字节）")


class DownloadResponse(BaseModel):
    """
    下载响应模型
    """
    success: bool = Field(..., description="是否成功")
    message: str = Field(..., description="响应消息")
    total: int = Field(0, description="总图片数")
    success_count: int = Field(0, description="成功下载数")
    failed_count: int = Field(0, description="失败数")
    skipped_count: int = Field(0, description="跳过数（已存在）")
    results: List[DownloadResult] = Field(default_factory=list, description="下载结果列表")


class ImageListResponse(BaseModel):
    """
    已下载图片列表响应模型
    """
    success: bool = Field(..., description="是否成功")
    message: str = Field(..., description="响应消息")
    keyword: Optional[str] = Field(None, description="关键词过滤")
    total: int = Field(0, description="图片总数")
    images: List[Dict[str, Any]] = Field(default_factory=list, description="图片列表")


class ApiResponse(BaseModel):
    """
    通用 API 响应模型
    """
    success: bool = Field(..., description="是否成功")
    message: str = Field(..., description="响应消息")
    data: Optional[Dict[str, Any]] = Field(None, description="响应数据")
