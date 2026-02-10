"""爬虫核心模块"""
import asyncio
from pathlib import Path
from typing import List, Optional, Dict, Any

from adapters import get_adapter_for_url, BaseAdapter
from adapters.base import BookInfo, ChapterInfo
from core.http_client import HTTPClientWithRetry
from core.rate_limiter import RateLimiter
from progress.display import ProgressDisplay
from utils.config import Config
from utils.file_utils import FileUtils


class NovelCrawler:
    """小说爬虫主类"""
    
    def __init__(self, config: Optional[Config] = None):
        """初始化爬虫
        
        Args:
            config: 配置对象
        """
        self.config = config or Config()
        
        # 创建频率限制器
        self.rate_limiter = RateLimiter(
            requests_per_second=self.config.rate_limit.requests_per_second,
            delay_between_chapters=self.config.rate_limit.delay_between_chapters,
            delay_variance=self.config.rate_limit.delay_variance,
            respect_robots_txt=self.config.rate_limit.respect_robots_txt
        )
        
        # 创建HTTP客户端
        self.http_client = HTTPClientWithRetry(
            config={
                'request_timeout': self.config.crawler.request_timeout,
                'user_agent_rotation': self.config.crawler.user_agent_rotation,
            },
            rate_limiter=self.rate_limiter,
            max_retries=self.config.crawler.retry_times,
            retry_delay=self.config.crawler.retry_delay
        )
        
        # 创建进度显示器
        self.progress = ProgressDisplay()
        
        # 输出目录
        self.output_dir = self.config.get_output_dir()
    
    async def crawl_book(self, url: str, task_id: Optional[str] = None) -> Optional[BookInfo]:
        """爬取单本小说
        
        Args:
            url: 小说页面URL
            task_id: 任务ID
            
        Returns:
            书籍信息对象
        """
        try:
            # 获取适配器
            adapter = get_adapter_for_url(url, http_client=self.http_client)
            
            # 解析书籍信息
            book_info = await adapter.parse_book_info(url)
            
            if not book_info:
                self.progress.print_error(f"无法解析书籍信息: {url}")
                return None
            
            self.progress.print_info(f"开始下载: {book_info.title}")
            self.progress.print_info(f"作者: {book_info.author}")
            self.progress.print_info(f"章节数: {book_info.chapter_count}")
            
            # 创建输出目录
            book_dir = FileUtils.organize_path(
                self.output_dir,
                adapter.name,
                book_info.title,
                self.config.catalog.organize_by
            )
            
            # 添加进度任务
            if task_id:
                self.progress.add_task(task_id, adapter.name, book_info.chapter_count)
                self.progress.tracker.start_task(task_id)
            
            # 下载章节内容
            chapter_files = []
            for i, chapter in enumerate(book_info.chapters):
                try:
                    content = await adapter.parse_chapter_content(chapter.url)
                    
                    if content:
                        chapter.content = content
                        
                        # 保存章节文件
                        chapter_filename = f"{i+1:04d}_{FileUtils.sanitize_filename(chapter.title)}.txt"
                        chapter_path = book_dir / chapter_filename
                        
                        FileUtils.write_text(
                            chapter_path,
                            f"{chapter.title}\n\n{content}",
                            self.config.output.encoding
                        )
                        
                        chapter_files.append(chapter_path)
                        
                        if task_id:
                            self.progress.increment_completed(task_id)
                    else:
                        self.progress.print_warning(f"无法获取章节内容: {chapter.title}")
                        if task_id:
                            self.progress.tracker.increment_failed(task_id)
                    
                    # 章节间延迟
                    await self.rate_limiter.wait_between_chapters()
                    
                except Exception as e:
                    self.progress.print_error(f"下载章节失败 {chapter.title}: {str(e)}")
                    if task_id:
                        self.progress.tracker.increment_failed(task_id)
            
            # 合并章节（如果配置启用）
            if self.config.output.merge_chapters and chapter_files:
                merged_path = book_dir / f"{FileUtils.sanitize_filename(book_info.title)}_完整版.txt"
                
                # 创建合并内容
                merged_content = []
                merged_content.append(f"书名: {book_info.title}")
                merged_content.append(f"作者: {book_info.author}")
                merged_content.append(f"\n{book_info.description}\n")
                merged_content.append("=" * 50)
                merged_content.append("")
                
                for chapter in book_info.chapters:
                    if chapter.content:
                        merged_content.append(chapter.title)
                        merged_content.append("")
                        merged_content.append(chapter.content)
                        merged_content.append("")
                        merged_content.append("-" * 50)
                        merged_content.append("")
                
                FileUtils.write_text(
                    merged_path,
                    "\n".join(merged_content),
                    self.config.output.encoding
                )
                
                self.progress.print_success(f"已保存完整版: {merged_path}")
            
            if task_id:
                self.progress.tracker.complete_task(task_id)
            
            self.progress.print_success(f"下载完成: {book_info.title}")
            
            return book_info
            
        except Exception as e:
            self.progress.print_error(f"爬取失败 {url}: {str(e)}")
            if task_id:
                self.progress.tracker.fail_task(task_id)
            return None
    
    async def crawl_multiple(self, urls: List[str]) -> List[BookInfo]:
        """爬取多本小说
        
        Args:
            urls: URL列表
            
        Returns:
            书籍信息列表
        """
        books = []
        
        with self.progress:
            # 限制并发数
            semaphore = asyncio.Semaphore(self.config.crawler.max_concurrent_sites)
            
            async def crawl_with_limit(url: str, index: int):
                async with semaphore:
                    task_id = f"task_{index}"
                    return await self.crawl_book(url, task_id)
            
            # 创建任务
            tasks = [
                crawl_with_limit(url, i)
                for i, url in enumerate(urls)
            ]
            
            # 执行所有任务
            results = await asyncio.gather(*tasks, return_exceptions=True)
            
            for result in results:
                if isinstance(result, BookInfo):
                    books.append(result)
                elif isinstance(result, Exception):
                    self.progress.print_error(f"任务异常: {str(result)}")
        
        return books
    
    async def close(self):
        """关闭爬虫"""
        await self.http_client.close()
    
    async def __aenter__(self):
        """异步上下文管理器入口"""
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """异步上下文管理器出口"""
        await self.close()
        return False