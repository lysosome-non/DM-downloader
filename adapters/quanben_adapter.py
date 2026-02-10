"""全本小说适配器"""
import re
from typing import List, Optional

from bs4 import BeautifulSoup

from .base import BaseAdapter, BookInfo, ChapterInfo


class QuanbenAdapter(BaseAdapter):
    """全本小说网站适配器"""
    
    name = "quanben"
    base_url = "https://www.quanben.io"
    verification_required = False
    
    async def parse_book_info(self, url: str) -> Optional[BookInfo]:
        """解析书籍信息"""
        html = await self.fetch_page(url)
        if not html:
            return None
        
        soup = BeautifulSoup(html, 'lxml')
        
        # 提取书名
        title_elem = soup.select_one('h1.book-name, h1.title, .book-title h1, h1')
        title = title_elem.get_text(strip=True) if title_elem else "未知书名"
        
        # 提取作者
        author_elem = soup.select_one('.book-author, .author, .bookinfo .author')
        author = author_elem.get_text(strip=True) if author_elem else ""
        author = re.sub(r'^作者[：:]?\s*', '', author)
        
        # 提取描述
        desc_elem = soup.select_one('.book-intro, .intro, .description, .book-desc')
        description = desc_elem.get_text(strip=True) if desc_elem else ""
        
        # 解析章节列表
        chapters = await self.parse_chapter_list(url, soup)
        
        return BookInfo(
            title=title,
            author=author,
            description=description,
            chapters=chapters
        )
    
    async def parse_chapter_list(self, url: str, soup: Optional[BeautifulSoup] = None) -> List[ChapterInfo]:
        """解析章节列表"""
        if soup is None:
            html = await self.fetch_page(url)
            if not html:
                return []
            soup = BeautifulSoup(html, 'lxml')
        
        chapters = []
        
        # 章节列表选择器
        chapter_links = soup.select('.chapter-list li a, .catalog li a, .chapter-item a, .list li a')
        
        for index, link in enumerate(chapter_links, 1):
            title = link.get_text(strip=True)
            href = link.get('href', '')
            
            if href and title:
                chapter_url = self.get_full_url(href)
                chapters.append(ChapterInfo(
                    title=title,
                    url=chapter_url,
                    index=index
                ))
        
        return chapters
    
    async def parse_chapter_content(self, url: str) -> Optional[str]:
        """解析章节内容"""
        html = await self.fetch_page(url)
        if not html:
            return None
        
        soup = BeautifulSoup(html, 'lxml')
        
        # 内容选择器
        content_elem = soup.select_one('.content, .chapter-content, #content, .read-content, .text, article')
        
        if not content_elem:
            return None
        
        # 移除广告等元素
        for elem in content_elem.select('script, style, .ads, .adv, .nav, .chapter-nav'):
            elem.decompose()
        
        # 获取并清理文本
        text = content_elem.get_text(separator='\n')
        lines = [line.strip() for line in text.split('\n') if line.strip()]
        
        return '\n\n'.join(lines)