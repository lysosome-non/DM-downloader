"""适配器模块"""
from .base import BaseAdapter, ChapterInfo, BookInfo
from .czbooks_adapter import CZBooksAdapter
from .wfxs_adapter import WFXSAdapter
from .fanqienovel_adapter import FanqieNovelAdapter
from .shuku52_adapter import Shuku52Adapter
from .quanben_adapter import QuanbenAdapter

# 适配器注册表
ADAPTER_REGISTRY = {
    'czbooks': CZBooksAdapter,
    'wfxs': WFXSAdapter,
    'fanqienovel': FanqieNovelAdapter,
    'shuku52': Shuku52Adapter,
    'quanben': QuanbenAdapter,
}

def get_adapter(adapter_name: str, **kwargs):
    """获取适配器实例
    
    Args:
        adapter_name: 适配器名称
        **kwargs: 适配器参数
        
    Returns:
        适配器实例
    """
    adapter_class = ADAPTER_REGISTRY.get(adapter_name)
    if not adapter_class:
        raise ValueError(f"未知的适配器: {adapter_name}")
    
    return adapter_class(**kwargs)

def get_adapter_for_url(url: str, **kwargs):
    """根据URL获取适配器
    
    Args:
        url: 小说页面URL
        **kwargs: 适配器参数
        
    Returns:
        适配器实例
    """
    from utils.validators import URLValidator
    
    adapter_name = URLValidator.get_adapter_name(url)
    if not adapter_name:
        raise ValueError(f"不支持的URL: {url}")
    
    return get_adapter(adapter_name, **kwargs)

__all__ = [
    'BaseAdapter', 'ChapterInfo', 'BookInfo',
    'CZBooksAdapter', 'WFXSAdapter', 'FanqieNovelAdapter',
    'Shuku52Adapter', 'QuanbenAdapter',
    'ADAPTER_REGISTRY', 'get_adapter', 'get_adapter_for_url',
]