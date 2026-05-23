"""
Pixabay 图片爬虫后端 API 服务
使用 FastAPI 提供 RESTful API 接口
"""
import os
import time
from pathlib import Path
from typing import Optional, List
from urllib.parse import quote

from fastapi import FastAPI, HTTPException, Query, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, JSONResponse

from app.config import Config
from app.spider import PixabaySpider
from app.utils import get_downloaded_images, sanitize_filename
from app.models import (
    SearchRequest,
    SearchResponse,
    DownloadRequest,
    DownloadResponse,
    ImageListResponse,
    ApiResponse,
    ImageInfo,
)


# ======== 初始化 ========

# 确保目录存在
Config.ensure_directories()

# 创建 FastAPI 应用
app = FastAPI(
    title="Pixabay 图片爬虫 API",
    description="基于 FastAPI 的 Pixabay 免费图片爬虫服务",
    version="1.0.0",
)

# 配置 CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=Config.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 挂载静态文件目录（用于访问已下载的图片）
downloads_path = str(Config.DOWNLOAD_DIR)
app.mount("/api/images/file", StaticFiles(directory=downloads_path), name="downloaded_images")

# 创建爬虫实例（全局复用）
spider = PixabaySpider()


# ======== API 路由 ========

@app.get("/", tags=["根路径"])
async def root():
    """
    API 根路径，返回基本信息
    """
    return {
        "name": "Pixabay 图片爬虫 API",
        "version": "1.0.0",
        "description": "基于 FastAPI 的 Pixabay 免费图片爬虫服务",
        "endpoints": {
            "搜索图片": "/api/search",
            "下载图片": "/api/download",
            "已下载列表": "/api/images",
            "API 文档": "/docs",
        }
    }


@app.get("/api/health", tags=["健康检查"])
async def health_check():
    """
    健康检查接口
    """
    return {
        "status": "healthy",
        "timestamp": time.strftime('%Y-%m-%d %H:%M:%S'),
        "download_dir": str(Config.DOWNLOAD_DIR),
    }


@app.post("/api/search", response_model=SearchResponse, tags=["图片搜索"])
async def search_images(request: SearchRequest):
    """
    根据关键词搜索图片
    
    - **keyword**: 搜索关键词（必填）
    - **count**: 图片数量（默认 10，最大 100）
    - **page**: 页码（默认 1）
    - **auto_download**: 是否自动下载（默认 false）
    """
    try:
        print(f"\n[API 调用] 搜索图片: keyword='{request.keyword}', count={request.count}, page={request.page}")
        
        # 限制最大数量
        count = min(request.count, Config.MAX_DOWNLOAD_COUNT)
        
        # 搜索图片
        images, has_more = spider.search_images(
            keyword=request.keyword,
            page=request.page,
            count=count,
        )
        
        # 如果需要自动下载
        if request.auto_download and images:
            spider.save_images(images, request.keyword)
            # 更新图片的下载状态
            for img in images:
                img.is_downloaded = True
        
        return SearchResponse(
            success=True,
            message=f"搜索成功，找到 {len(images)} 张图片",
            keyword=request.keyword,
            total=len(images),
            images=images,
            page=request.page,
            has_more=has_more,
        )
        
    except Exception as e:
        print(f"[API 错误] 搜索失败: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"搜索失败: {str(e)}"
        )


@app.get("/api/search", response_model=SearchResponse, tags=["图片搜索"])
async def search_images_get(
    keyword: str = Query(..., description="搜索关键词", min_length=1, max_length=100),
    count: int = Query(10, description="图片数量", ge=1, le=100),
    page: int = Query(1, description="页码", ge=1),
    auto_download: bool = Query(False, description="是否自动下载"),
):
    """
    GET 方式搜索图片（用于浏览器直接调用）
    """
    request = SearchRequest(
        keyword=keyword,
        count=count,
        page=page,
        auto_download=auto_download,
    )
    return await search_images(request)


@app.post("/api/download", response_model=DownloadResponse, tags=["图片下载"])
async def download_images(request: DownloadRequest):
    """
    批量下载图片
    
    - **keyword**: 关键词（用于创建子目录）
    - **images**: 要下载的图片列表
    """
    try:
        print(f"\n[API 调用] 下载图片: keyword='{request.keyword}', count={len(request.images)}")
        
        if not request.images:
            return DownloadResponse(
                success=False,
                message="没有提供要下载的图片",
                total=0,
                success_count=0,
                failed_count=0,
                skipped_count=0,
                results=[],
            )
        
        # 执行下载
        download_result = spider.save_images(request.images, request.keyword)
        
        return DownloadResponse(
            success=True,
            message=f"下载完成：成功 {download_result['success_count']} 张，"
                    f"跳过 {download_result['skipped_count']} 张，"
                    f"失败 {download_result['failed_count']} 张",
            total=download_result['total'],
            success_count=download_result['success_count'],
            failed_count=download_result['failed_count'],
            skipped_count=download_result['skipped_count'],
            results=download_result['results'],
        )
        
    except Exception as e:
        print(f"[API 错误] 下载失败: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"下载失败: {str(e)}"
        )


@app.post("/api/download/single", response_model=ApiResponse, tags=["图片下载"])
async def download_single_image(
    keyword: str = Query(..., description="关键词"),
    image_url: str = Query(..., description="图片URL"),
    title: str = Query("", description="图片标题"),
    detail_url: str = Query("", description="详情页URL"),
):
    """
    下载单张图片
    """
    try:
        print(f"\n[API 调用] 下载单张图片: keyword='{keyword}', url='{image_url}'")
        
        if not image_url:
            return ApiResponse(
                success=False,
                message="图片 URL 不能为空",
                data=None,
            )
        
        # 创建 ImageInfo 对象
        image_info = ImageInfo(
            title=title or "untitled",
            detail_url=detail_url or image_url,
            image_url=image_url,
            thumbnail_url=image_url,
        )
        
        # 下载图片
        result = spider.download_image(image_info, keyword)
        
        return ApiResponse(
            success=result.success,
            message=result.message,
            data={
                "filepath": result.filepath,
                "file_size": result.file_size,
            },
        )
        
    except Exception as e:
        print(f"[API 错误] 下载单张图片失败: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"下载失败: {str(e)}"
        )


@app.get("/api/images", response_model=ImageListResponse, tags=["已下载图片"])
async def get_images(
    keyword: Optional[str] = Query(None, description="关键词过滤"),
    page: int = Query(1, description="页码", ge=1),
    page_size: int = Query(20, description="每页数量", ge=1, le=1000),
):
    """
    获取已下载的图片列表
    
    - **keyword**: 可选的关键词过滤
    - **page**: 页码（默认 1）
    - **page_size**: 每页数量（默认 20）
    """
    try:
        print(f"\n[API 调用] 获取已下载图片: keyword='{keyword}', page={page}, page_size={page_size}")
        
        # 获取所有已下载图片
        all_images = get_downloaded_images(keyword)
        
        # 分页
        total = len(all_images)
        start_idx = (page - 1) * page_size
        end_idx = start_idx + page_size
        paginated_images = all_images[start_idx:end_idx]
        
        return ImageListResponse(
            success=True,
            message=f"获取成功，共 {total} 张图片",
            keyword=keyword,
            total=total,
            images=paginated_images,
        )
        
    except Exception as e:
        print(f"[API 错误] 获取已下载图片失败: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"获取失败: {str(e)}"
        )


@app.get("/api/images/{filepath:path}", tags=["已下载图片"])
async def get_image_file(filepath: str):
    """
    获取单张已下载的图片文件
    
    **注意**: 实际上此路由被 StaticFiles 中间件覆盖，
    实际访问路径是 /api/images/file/<filepath>
    """
    try:
        file_path = Config.DOWNLOAD_DIR / filepath
        if file_path.exists() and file_path.is_file():
            return FileResponse(str(file_path))
        else:
            raise HTTPException(status_code=404, detail="图片不存在")
    except HTTPException:
        raise
    except Exception as e:
        print(f"[API 错误] 获取图片文件失败: {e}")
        raise HTTPException(status_code=500, detail=f"获取失败: {str(e)}")


@app.get("/api/keywords", tags=["统计信息"])
async def get_keywords():
    """
    获取所有已下载的关键词列表
    """
    try:
        download_dir = Config.DOWNLOAD_DIR
        if not download_dir.exists():
            return {"success": True, "keywords": [], "total": 0}
        
        keywords = []
        for item in download_dir.iterdir():
            if item.is_dir():
                # 统计该关键词下的图片数量
                image_count = 0
                for file in item.iterdir():
                    if file.is_file() and file.suffix.lower() in Config.ALLOWED_EXTENSIONS:
                        image_count += 1
                
                keywords.append({
                    "keyword": item.name,
                    "count": image_count,
                    "path": str(item),
                })
        
        # 按图片数量降序排列
        keywords.sort(key=lambda x: x["count"], reverse=True)
        
        return {
            "success": True,
            "keywords": keywords,
            "total": len(keywords),
        }
        
    except Exception as e:
        print(f"[API 错误] 获取关键词列表失败: {e}")
        raise HTTPException(status_code=500, detail=f"获取失败: {str(e)}")


@app.get("/api/stats", tags=["统计信息"])
async def get_stats():
    """
    获取下载统计信息
    """
    try:
        download_dir = Config.DOWNLOAD_DIR
        if not download_dir.exists():
            return {
                "success": True,
                "total_images": 0,
                "total_keywords": 0,
                "total_size": 0,
                "total_size_mb": 0,
            }
        
        total_images = 0
        total_size = 0
        keywords = set()
        
        for root, dirs, files in os.walk(download_dir):
            rel_path = Path(root).relative_to(download_dir)
            if rel_path.parts:
                keywords.add(rel_path.parts[0])
            
            for filename in files:
                filepath = Path(root) / filename
                if filepath.suffix.lower() in Config.ALLOWED_EXTENSIONS:
                    total_images += 1
                    total_size += filepath.stat().st_size
        
        return {
            "success": True,
            "total_images": total_images,
            "total_keywords": len(keywords),
            "total_size": total_size,
            "total_size_mb": round(total_size / (1024 * 1024), 2),
            "download_dir": str(download_dir),
        }
        
    except Exception as e:
        print(f"[API 错误] 获取统计信息失败: {e}")
        raise HTTPException(status_code=500, detail=f"获取失败: {str(e)}")


@app.post("/api/cache/clear", tags=["缓存管理"])
async def clear_cache():
    """
    清空爬虫的已处理 URL 缓存
    """
    try:
        spider.clear_processed_urls()
        return ApiResponse(
            success=True,
            message="缓存已清空",
            data=None,
        )
    except Exception as e:
        print(f"[API 错误] 清空缓存失败: {e}")
        raise HTTPException(status_code=500, detail=f"操作失败: {str(e)}")


# ======== 启动入口 ========

def start_server():
    """
    启动 API 服务器
    """
    import uvicorn
    
    print("\n" + "="*60)
    print("Pixabay 图片爬虫 API 服务启动")
    print("="*60)
    print(f"服务地址: http://{Config.API_HOST}:{Config.API_PORT}")
    print(f"API 文档: http://{Config.API_HOST}:{Config.API_PORT}/docs")
    print(f"下载目录: {Config.DOWNLOAD_DIR}")
    print("="*60 + "\n")
    
    uvicorn.run(
        "main:app",
        host=Config.API_HOST,
        port=Config.API_PORT,
        reload=Config.DEBUG,
    )


if __name__ == "__main__":
    start_server()
