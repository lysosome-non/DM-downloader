"""文件工具测试"""
import pytest
import tempfile
from pathlib import Path
from utils.file_utils import FileUtils


class TestFileUtils:
    """文件工具测试"""
    
    def test_sanitize_filename(self):
        """测试文件名清理"""
        assert FileUtils.sanitize_filename("hello/world") == "hello_world"
        assert FileUtils.sanitize_filename("hello:world") == "hello_world"
        assert FileUtils.sanitize_filename("  hello  ") == "hello"
        assert FileUtils.sanitize_filename("") == "untitled"
    
    def test_get_file_extension(self):
        """测试获取文件扩展名"""
        assert FileUtils.get_file_extension("txt") == ".txt"
        assert FileUtils.get_file_extension("html") == ".html"
        assert FileUtils.get_file_extension("pdf") == ".pdf"
        assert FileUtils.get_file_extension("unknown") == ".txt"
    
    def test_ensure_dir(self):
        """测试目录创建"""
        with tempfile.TemporaryDirectory() as tmpdir:
            test_dir = Path(tmpdir) / "test" / "nested"
            result = FileUtils.ensure_dir(test_dir)
            assert result.exists()
            assert result.is_dir()
    
    def test_get_unique_filename(self):
        """测试获取唯一文件名"""
        with tempfile.TemporaryDirectory() as tmpdir:
            dir_path = Path(tmpdir)
            
            # 第一个文件
            path1 = FileUtils.get_unique_filename(dir_path, "test", ".txt")
            path1.touch()
            assert path1.name == "test.txt"
            
            # 第二个文件（重复名称）
            path2 = FileUtils.get_unique_filename(dir_path, "test", ".txt")
            path2.touch()
            assert path2.name == "test_1.txt"
    
    def test_write_and_read_text(self):
        """测试文本读写"""
        with tempfile.TemporaryDirectory() as tmpdir:
            test_file = Path(tmpdir) / "test.txt"
            content = "Hello, World!\n测试内容"
            
            # 写入
            FileUtils.write_text(test_file, content)
            assert test_file.exists()
            
            # 读取
            read_content = FileUtils.read_text(test_file)
            assert read_content == content
    
    def test_format_file_size(self):
        """测试文件大小格式化"""
        assert FileUtils.format_file_size(100) == "100.00 B"
        assert FileUtils.format_file_size(1024) == "1.00 KB"
        assert FileUtils.format_file_size(1024 * 1024) == "1.00 MB"
        assert "MB" in FileUtils.format_file_size(1024 * 1024 * 5)