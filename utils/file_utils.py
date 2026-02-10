"""文件工具模块"""
import os
import re
import aiofiles
from pathlib import Path
from datetime import datetime
from typing import Optional, List
from urllib.parse import urlparse


class FileUtils:
    """文件工具类"""
    
    @staticmethod
    def sanitize_filename(filename: str) -> str:
        """清理文件名，移除非法字符
        
        Args:
            filename: 原始文件名
            
        Returns:
            清理后的文件名
        """
        # 移除或替换非法字符
        illegal_chars = r'[<>"/\\|?*:]'
        filename = re.sub(illegal_chars, '_', filename)
        
        # 移除控制字符
        filename = ''.join(char for char in filename if ord(char) >= 32)
        
        # 限制长度
        if len(filename) > 200:
            filename = filename[:200]
        
        # 移除首尾空格和点
        filename = filename.strip('. ')
        
        # 如果文件名为空，使用默认名称
        if not filename:
            filename = "untitled"
            
        return filename
    
    @staticmethod
    def get_file_extension(format_type: str) -> str:
        """获取文件扩展名
        
        Args:
            format_type: 格式类型
            
        Returns:
            文件扩展名
        """
        extensions = {
            'txt': '.txt',
            'html': '.html',
            'json': '.json',
            'pdf': '.pdf',
            'epub': '.epub',
        }
        return extensions.get(format_type.lower(), '.txt')
    
    @staticmethod
    def ensure_dir(directory: Path) -> Path:
        """确保目录存在
        
        Args:
            directory: 目录路径
            
        Returns:
            目录路径
        """
        directory.mkdir(parents=True, exist_ok=True)
        return directory
    
    @staticmethod
    def get_unique_filename(directory: Path, filename: str, extension: str) -> Path:
        """获取唯一文件名（避免重复）
        
        Args:
            directory: 目录路径
            filename: 基础文件名
            extension: 扩展名
            
        Returns:
            唯一的文件路径
        """
        base_path = directory / f"{filename}{extension}"
        
        if not base_path.exists():
            return base_path
        
        # 添加数字后缀
        counter = 1
        while True:
            new_path = directory / f"{filename}_{counter}{extension}"
            if not new_path.exists():
                return new_path
            counter += 1
    
    @staticmethod
    def organize_path(base_dir: Path, site_name: str, book_title: str, 
                      organize_by: str = "date") -> Path:
        """组织文件路径
        
        Args:
            base_dir: 基础目录
            site_name: 网站名称
            book_title: 书籍标题
            organize_by: 组织方式 (date, site, flat)
            
        Returns:
            组织后的目录路径
        """
        site_name = FileUtils.sanitize_filename(site_name)
        book_title = FileUtils.sanitize_filename(book_title)
        
        if organize_by == "date":
            today = datetime.now()
            path = base_dir / f"{today.year}-{today.month:02d}" / site_name / book_title
        elif organize_by == "site":
            path = base_dir / site_name / book_title
        else:  # flat
            path = base_dir / f"{site_name}_{book_title}"
        
        return FileUtils.ensure_dir(path)
    
    @staticmethod
    async def async_write_text(filepath: Path, content: str, encoding: str = "utf-8"):
        """异步写入文本文件
        
        Args:
            filepath: 文件路径
            content: 文件内容
            encoding: 文件编码
        """
        filepath.parent.mkdir(parents=True, exist_ok=True)
        async with aiofiles.open(filepath, 'w', encoding=encoding) as f:
            await f.write(content)
    
    @staticmethod
    async def async_read_text(filepath: Path, encoding: str = "utf-8") -> str:
        """异步读取文本文件
        
        Args:
            filepath: 文件路径
            encoding: 文件编码
            
        Returns:
            文件内容
        """
        async with aiofiles.open(filepath, 'r', encoding=encoding) as f:
            return await f.read()
    
    @staticmethod
    def write_text(filepath: Path, content: str, encoding: str = "utf-8"):
        """同步写入文本文件
        
        Args:
            filepath: 文件路径
            content: 文件内容
            encoding: 文件编码
        """
        filepath.parent.mkdir(parents=True, exist_ok=True)
        with open(filepath, 'w', encoding=encoding) as f:
            f.write(content)
    
    @staticmethod
    def read_text(filepath: Path, encoding: str = "utf-8") -> str:
        """同步读取文本文件
        
        Args:
            filepath: 文件路径
            encoding: 文件编码
            
        Returns:
            文件内容
        """
        with open(filepath, 'r', encoding=encoding) as f:
            return f.read()
    
    @staticmethod
    def merge_text_files(files: List[Path], output_path: Path, 
                        encoding: str = "utf-8", separator: str = "\n\n"):
        """合并多个文本文件
        
        Args:
            files: 文件路径列表
            output_path: 输出文件路径
            encoding: 文件编码
            separator: 文件间分隔符
        """
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        with open(output_path, 'w', encoding=encoding) as outfile:
            for i, file_path in enumerate(files):
                if i > 0:
                    outfile.write(separator)
                
                content = FileUtils.read_text(file_path, encoding)
                outfile.write(content)
    
    @staticmethod
    def get_domain_from_url(url: str) -> str:
        """从URL获取域名
        
        Args:
            url: URL地址
            
        Returns:
            域名
        """
        parsed = urlparse(url)
        return parsed.netloc.lower()
    
    @staticmethod
    def format_file_size(size_bytes: int) -> str:
        """格式化文件大小
        
        Args:
            size_bytes: 字节数
            
        Returns:
            格式化后的文件大小
        """
        for unit in ['B', 'KB', 'MB', 'GB']:
            if size_bytes < 1024:
                return f"{size_bytes:.2f} {unit}"
            size_bytes /= 1024
        return f"{size_bytes:.2f} TB"