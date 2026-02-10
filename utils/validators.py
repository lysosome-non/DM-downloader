"""验证器模块"""
import re
from urllib.parse import urlparse
from typing import Optional, List


class URLValidator:
    """URL验证器"""
    
    # 支持的域名模式
    SUPPORTED_DOMAINS = {
        'czbooks.net': 'czbooks',
        'www.czbooks.net': 'czbooks',
        'wfxs.tw': 'wfxs',
        'm.wfxs.tw': 'wfxs',
        'www.wfxs.tw': 'wfxs',
        'fanqienovel.com': 'fanqienovel',
        'www.fanqienovel.com': 'fanqienovel',
        '52shuku.net': 'shuku52',
        'www.52shuku.net': 'shuku52',
        'quanben.io': 'quanben',
        'www.quanben.io': 'quanben',
    }
    
    @staticmethod
    def is_valid_url(url: str) -> bool:
        """验证URL是否有效
        
        Args:
            url: URL字符串
            
        Returns:
            是否有效
        """
        try:
            result = urlparse(url)
            return all([result.scheme in ['http', 'https'], result.netloc])
        except Exception:
            return False
    
    @staticmethod
    def get_adapter_name(url: str) -> Optional[str]:
        """根据URL获取适配器名称
        
        Args:
            url: URL地址
            
        Returns:
            适配器名称，如果不支持则返回None
        """
        try:
            domain = urlparse(url).netloc.lower()
            return URLValidator.SUPPORTED_DOMAINS.get(domain)
        except Exception:
            return None
    
    @staticmethod
    def is_supported(url: str) -> bool:
        """检查URL是否被支持
        
        Args:
            url: URL地址
            
        Returns:
            是否支持
        """
        return URLValidator.get_adapter_name(url) is not None
    
    @staticmethod
    def normalize_url(url: str) -> str:
        """规范化URL
        
        Args:
            url: URL地址
            
        Returns:
            规范化后的URL
        """
        url = url.strip()
        
        # 确保有协议
        if not url.startswith(('http://', 'https://')):
            url = 'https://' + url
        
        # 移除末尾的斜杠
        url = url.rstrip('/')
        
        return url
    
    @staticmethod
    def extract_book_id(url: str) -> Optional[str]:
        """从URL提取书籍ID
        
        Args:
            url: URL地址
            
        Returns:
            书籍ID
        """
        adapter = URLValidator.get_adapter_name(url)
        if not adapter:
            return None
        
        patterns = {
            'czbooks': r'/n/([a-zA-Z0-9]+)',
            'wfxs': r'/xs-([0-9]+)',
            'fanqienovel': r'/reader/([0-9]+)',
            'shuku52': r'/(\w+)\.html',
            'quanben': r'/n/([a-zA-Z0-9_]+)',
        }
        
        pattern = patterns.get(adapter)
        if pattern:
            match = re.search(pattern, url)
            if match:
                return match.group(1)
        
        return None


class ContentValidator:
    """内容验证器"""
    
    @staticmethod
    def is_valid_chapter_content(content: str, min_length: int = 100) -> bool:
        """验证章节内容是否有效
        
        Args:
            content: 内容文本
            min_length: 最小长度
            
        Returns:
            是否有效
        """
        if not content or len(content.strip()) < min_length:
            return False
        
        # 检查是否包含常见错误页面内容
        error_patterns = [
            r'404\s*Not\s*Found',
            r'403\s*Forbidden',
            r'500\s*Internal\s*Server\s*Error',
            r'页面不存在',
            r'访问被拒绝',
            r'需要登录',
            r'请先登录',
        ]
        
        for pattern in error_patterns:
            if re.search(pattern, content, re.IGNORECASE):
                return False
        
        return True
    
    @staticmethod
    def clean_whitespace(text: str) -> str:
        """清理空白字符
        
        Args:
            text: 原始文本
            
        Returns:
            清理后的文本
        """
        # 替换多个空白为单个空格
        text = re.sub(r'\s+', ' ', text)
        # 移除首尾空白
        text = text.strip()
        return text
    
    @staticmethod
    def extract_chinese_text(text: str) -> str:
        """提取中文文本
        
        Args:
            text: 原始文本
            
        Returns:
            中文文本
        """
        # 匹配中文字符、常见标点
        chinese_pattern = r'[\u4e00-\u9fff\u3000-\u303f\uff00-\uffef]+'
        matches = re.findall(chinese_pattern, text)
        return ''.join(matches)