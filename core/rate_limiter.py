"""频率限制器模块"""
import asyncio
import random
import time
from typing import Optional
from urllib.parse import urlparse


class RateLimiter:
    """频率限制器
    
    用于控制对目标网站的访问频率，遵守robots协议
    """
    
    def __init__(self, 
                 requests_per_second: float = 2.0,
                 delay_between_chapters: float = 1.5,
                 delay_variance: float = 0.5,
                 respect_robots_txt: bool = True):
        """初始化频率限制器
        
        Args:
            requests_per_second: 每秒最大请求数
            delay_between_chapters: 章节间延迟（秒）
            delay_variance: 延迟随机变化范围（秒）
            respect_robots_txt: 是否遵守robots.txt
        """
        self.requests_per_second = requests_per_second
        self.delay_between_chapters = delay_between_chapters
        self.delay_variance = delay_variance
        self.respect_robots_txt = respect_robots_txt
        
        # 每个域名的最后请求时间
        self._last_request_time: dict = {}
        self._domain_locks: dict = {}
        self._global_lock = asyncio.Lock()
        
        # 最小请求间隔（基于requests_per_second）
        self._min_interval = 1.0 / requests_per_second if requests_per_second > 0 else 0
    
    def _get_domain(self, url: str) -> str:
        """从URL获取域名
        
        Args:
            url: URL地址
            
        Returns:
            域名
        """
        return urlparse(url).netloc.lower()
    
    def _get_domain_lock(self, domain: str) -> asyncio.Lock:
        """获取域名的锁
        
        Args:
            domain: 域名
            
        Returns:
            异步锁
        """
        if domain not in self._domain_locks:
            self._domain_locks[domain] = asyncio.Lock()
        return self._domain_locks[domain]
    
    async def acquire(self, url: str) -> None:
        """获取访问许可
        
        Args:
            url: 目标URL
        """
        domain = self._get_domain(url)
        lock = self._get_domain_lock(domain)
        
        async with lock:
            now = time.time()
            
            # 检查上次请求时间
            if domain in self._last_request_time:
                elapsed = now - self._last_request_time[domain]
                
                # 计算需要等待的时间
                wait_time = self._min_interval - elapsed
                
                if wait_time > 0:
                    await asyncio.sleep(wait_time)
            
            # 更新最后请求时间
            self._last_request_time[domain] = time.time()
    
    async def wait_between_chapters(self) -> None:
        """在章节之间等待
        
        添加随机延迟以模拟人类行为
        """
        # 计算随机延迟
        variance = random.uniform(-self.delay_variance, self.delay_variance)
        delay = self.delay_between_chapters + variance
        delay = max(0.5, delay)  # 最小延迟0.5秒
        
        await asyncio.sleep(delay)
    
    async def __aenter__(self):
        """异步上下文管理器入口"""
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """异步上下文管理器出口"""
        pass


class AdaptiveRateLimiter(RateLimiter):
    """自适应频率限制器
    
    根据服务器响应动态调整请求频率
    """
    
    def __init__(self, 
                 initial_rps: float = 2.0,
                 min_rps: float = 0.5,
                 max_rps: float = 5.0,
                 **kwargs):
        """初始化自适应频率限制器
        
        Args:
            initial_rps: 初始每秒请求数
            min_rps: 最小每秒请求数
            max_rps: 最大每秒请求数
        """
        super().__init__(requests_per_second=initial_rps, **kwargs)
        self.min_rps = min_rps
        self.max_rps = max_rps
        
        # 响应时间记录
        self._response_times: list = []
        self._max_samples = 10
    
    def record_response(self, response_time: float, status_code: int) -> None:
        """记录响应信息
        
        Args:
            response_time: 响应时间（秒）
            status_code: HTTP状态码
        """
        self._response_times.append((response_time, status_code))
        
        # 保持最近的数据
        if len(self._response_times) > self._max_samples:
            self._response_times.pop(0)
        
        # 根据响应调整频率
        self._adapt_rate()
    
    def _adapt_rate(self) -> None:
        """调整请求频率"""
        if len(self._response_times) < 3:
            return
        
        # 检查最近的响应
        recent_codes = [code for _, code in self._response_times[-3:]]
        recent_times = [time for time, _ in self._response_times[-3:]]
        
        avg_response_time = sum(recent_times) / len(recent_times)
        
        # 如果出现429（Too Many Requests）或5xx错误，降低频率
        if 429 in recent_codes or any(500 <= code < 600 for code in recent_codes):
            self.requests_per_second = max(self.min_rps, self.requests_per_second * 0.7)
        # 如果响应时间很长，稍微降低频率
        elif avg_response_time > 5.0:
            self.requests_per_second = max(self.min_rps, self.requests_per_second * 0.9)
        # 如果一切正常，可以稍微提高频率
        elif avg_response_time < 1.0 and all(code < 400 for code in recent_codes):
            self.requests_per_second = min(self.max_rps, self.requests_per_second * 1.1)
        
        # 更新最小间隔
        self._min_interval = 1.0 / self.requests_per_second