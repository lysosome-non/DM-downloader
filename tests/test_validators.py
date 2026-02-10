"""验证器测试"""
import pytest
from utils.validators import URLValidator, ContentValidator


class TestURLValidator:
    """URL验证器测试"""
    
    def test_is_valid_url(self):
        """测试URL有效性验证"""
        # 有效URL
        assert URLValidator.is_valid_url("https://czbooks.net/n/cp19dpn") == True
        assert URLValidator.is_valid_url("http://example.com") == True
        
        # 无效URL
        assert URLValidator.is_valid_url("not_a_url") == False
        assert URLValidator.is_valid_url("") == False
    
    def test_get_adapter_name(self):
        """测试获取适配器名称"""
        # 支持的网站
        assert URLValidator.get_adapter_name("https://czbooks.net/n/cp19dpn") == "czbooks"
        assert URLValidator.get_adapter_name("https://m.wfxs.tw/xs-1476978/") == "wfxs"
        assert URLValidator.get_adapter_name("https://fanqienovel.com/reader/123") == "fanqienovel"
        
        # 不支持的网站
        assert URLValidator.get_adapter_name("https://unknown.com/book") is None
    
    def test_is_supported(self):
        """测试URL支持检查"""
        assert URLValidator.is_supported("https://czbooks.net/n/cp19dpn") == True
        assert URLValidator.is_supported("https://unknown.com/book") == False
    
    def test_normalize_url(self):
        """测试URL规范化"""
        assert URLValidator.normalize_url("czbooks.net/n/cp19dpn") == "https://czbooks.net/n/cp19dpn"
        assert URLValidator.normalize_url("https://example.com/") == "https://example.com"
        assert URLValidator.normalize_url("  https://example.com  ") == "https://example.com"


class TestContentValidator:
    """内容验证器测试"""
    
    def test_is_valid_chapter_content(self):
        """测试章节内容有效性"""
        # 有效内容
        assert ContentValidator.is_valid_chapter_content("这是一段有效的章节内容" * 10) == True
        
        # 无效内容 - 太短
        assert ContentValidator.is_valid_chapter_content("短") == False
        
        # 无效内容 - 错误页面
        assert ContentValidator.is_valid_chapter_content("404 Not Found") == False
        assert ContentValidator.is_valid_chapter_content("页面不存在") == False
    
    def test_clean_whitespace(self):
        """测试空白字符清理"""
        assert ContentValidator.clean_whitespace("  hello   world  ") == "hello world"
        assert ContentValidator.clean_whitespace("hello\n\n\nworld") == "hello world"
    
    def test_extract_chinese_text(self):
        """测试中文文本提取"""
        result = ContentValidator.extract_chinese_text("hello 中文 world 测试")
        assert "中文" in result
        assert "测试" in result
        assert "hello" not in result