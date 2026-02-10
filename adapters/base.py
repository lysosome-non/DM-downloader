"""适配器基类"""
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import List, Optional, Dict, Any
from urllib.parse import urljoin, urlparse


@dataclass
class ChapterInfo:
    """章节信息"""
    title: str
    url: str
    index: int
    content: Optional[str] = None
    
    def __post_init__(self):
        if self.content is None:
            self.content = ""


@dataclass
class BookInfo:
    """书籍信息"""
    title: str
    author: str = ""
    description: str = ""
    cover_url: str = ""
    chapters: List[ChapterInfo] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    @property
    def chapter_count(self) -> int:
        """获取章节数量"""
        return len(self.chapters)


class BaseAdapter(ABC):
    """适配器基类
    
    所有网站适配器都应继承此类
    """
    
    # 适配器名称
    name: str = ""
    
    # 基础URL
    base_url: str = ""
    
    # 是否需要人工验证
    verification_required: bool = False
    
    def __init__(self, http_client=None, **kwargs):
        """初始化适配器
        
        Args:
            http_client: HTTP客户端实例
            **kwargs: 其他参数
        """
        self.http_client = http_client
        self.config = kwargs
    
    @abstractmethod
    async def parse_book_info(self, url: str) -> Optional[BookInfo]:
        """解析书籍信息
        
        Args:
            url: 书籍页面URL
            
        Returns:
            书籍信息对象
        """
        pass
    
    @abstractmethod
    async def parse_chapter_list(self, url: str) -> List[ChapterInfo]:
        """解析章节列表
        
        Args:
            url: 书籍页面URL
            
        Returns:
            章节信息列表
        """
        pass
    
    @abstractmethod
    async def parse_chapter_content(self, url: str) -> Optional[str]:
        """解析章节内容
        
        Args:
            url: 章节页面URL
            
        Returns:
            章节内容文本
        """
        pass
    
    def get_full_url(self, path: str) -> str:
        """获取完整URL
        
        Args:
            path: 相对路径或完整URL
            
        Returns:
            完整URL
        """
        if path.startswith(('http://', 'https://')):
            return path
        return urljoin(self.base_url, path)
    
    def clean_text(self, text: str) -> str:
        """清理文本内容
        
        Args:
            text: 原始文本
            
        Returns:
            清理后的文本
        """
        if not text:
            return ""
        
        # 移除多余的空白
        lines = text.split('\n')
        cleaned_lines = []
        
        for line in lines:
            line = line.strip()
            if line:
                cleaned_lines.append(line)
        
        return '\n'.join(cleaned_lines)
    
    def extract_text_from_html(self, html: str, selector: str) -> str:
        """从HTML中提取文本
        
        Args:
            html: HTML内容
            selector: CSS选择器
            
        Returns:
            提取的文本
        """
        from bs4 import BeautifulSoup
        
        soup = BeautifulSoup(html, 'lxml')
        element = soup.select_one(selector)
        
        if element:
            return self.clean_text(element.get_text())
        
        return ""
    
    def is_valid_chapter_url(self, url: str) -> bool:
        """检查是否为有效的章节URL
        
        Args:
            url: URL地址
            
        Returns:
            是否有效
        """
        if not url:
            return False
        
        parsed = urlparse(url)
        return parsed.netloc and parsed.path
    
    async def fetch_page(self, url: str) -> Optional[str]:
        """获取页面内容
        
        Args:
            url: 页面URL
            
        Returns:
            页面HTML内容
        """
        if self.http_client:
            return await self.http_client.get(url)
        return None
    
    def get_next_chapter_url(self, current_url: str, html: str) -> Optional[str]:
        """获取下一章URL
        
        Args:
            current_url: 当前章节URL
            html: 当前页面HTML
            
        Returns:
            下一章URL
        """
        # 默认实现，子类可以重写
        return None