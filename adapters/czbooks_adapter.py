"""CZBooks适配器"""
import re
from typing import List, Optional
from urllib.parse import urljoin

from bs4 import BeautifulSoup

from .base import BaseAdapter, BookInfo, ChapterInfo


class CZBooksAdapter(BaseAdapter):
    """CZBooks网站适配器"""
    
    name = "czbooks"
    base_url = "https://czbooks.net"
    verification_required = False
    
    async def parse_book_info(self, url: str) -> Optional[BookInfo]:
        """解析书籍信息"""
        html = await self.fetch_page(url)
        if not html:
            return None
        
        soup = BeautifulSoup(html, 'lxml')
        
        # 提取书名
        title_elem = soup.select_one('h1.book-title, .novel-title h1, h1')
        title = title_elem.get_text(strip=True) if title_elem else "未知书名"
        
        # 提取作者
        author_elem = soup.select_one('.book-author, .novel-author, .author')
        author = author_elem.get_text(strip=True) if author_elem else ""
        # 清理作者文本
        author = re.sub(r'^作者[：:]?\s*', '', author)
        
        # 提取描述
        desc_elem = soup.select_one('.book-desc, .novel-desc, .description, .intro')
        description = desc_elem.get_text(strip=True) if desc_elem else ""
        
        # 提取封面
        cover_elem = soup.select_one('.book-cover img, .novel-cover img, .cover img')
        cover_url = ""
        if cover_elem:
            cover_url = cover_elem.get('src', '')
            if cover_url:
                cover_url = self.get_full_url(cover_url)
        
        # 解析章节列表
        chapters = await self.parse_chapter_list(url, soup)
        
        return BookInfo(
            title=title,
            author=author,
            description=description,
            cover_url=cover_url,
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
        
        # 尝试多种章节列表选择器
        chapter_selectors = [
            '.chapter-list li a',
            '.chapter-item a',
            '.volume-item a',
            '#chapter-list a',
            '.catalog li a',
            'ul.chapters li a',
        ]
        
        chapter_links = []
        for selector in chapter_selectors:
            chapter_links = soup.select(selector)
            if chapter_links:
                break
        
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
        
        # 尝试多种内容选择器
        content_selectors = [
            '.chapter-content',
            '.content',
            '.novel-content',
            '#content',
            '#chapter-content',
            '.text-content',
            'article',
        ]
        
        content_elem = None
        for selector in content_selectors:
            content_elem = soup.select_one(selector)
            if content_elem:
                break
        
        if not content_elem:
            return None
        
        # 移除不需要的元素
        for elem in content_elem.select('script, style, nav, .ads, .advertisement, .chapter-nav'):
            elem.decompose()
        
        # 获取文本
        text = content_elem.get_text(separator='\n')
        
        # 清理文本
        lines = []
        for line in text.split('\n'):
            line = line.strip()
            if line and len(line) > 1:
                lines.append(line)
        
        return '\n\n'.join(lines)
    
    def get_next_chapter_url(self, current_url: str, html: str) -> Optional[str]:
        """获取下一章URL"""
        soup = BeautifulSoup(html, 'lxml')
        
        # 查找下一章链接
        next_selectors = [
            'a.next-chapter',
            'a[rel="next"]',
            '.next a',
            'a:contains("下一章")',
            'a:contains("下一页")',
        ]
        
        for selector in next_selectors:
            try:
                next_link = soup.select_one(selector)
                if next_link:
                    href = next_link.get('href')
                    if href:
                        return self.get_full_url(href)
            except:
                continue
        
        return None