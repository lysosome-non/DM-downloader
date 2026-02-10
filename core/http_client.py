"""HTTP客户端模块"""
import asyncio
import time
from typing import Optional, Dict, Any, Callable
from urllib.parse import urljoin, urlparse

import aiohttp
from fake_useragent import UserAgent

from .rate_limiter import RateLimiter, AdaptiveRateLimiter


class HTTPClient:
    """异步HTTP客户端
    
    支持频率限制、自动重试、User-Agent轮换
    """
    
    def __init__(self, 
                 config: Optional[Dict[str, Any]] = None,
                 rate_limiter: Optional[RateLimiter] = None):
        """初始化HTTP客户端
        
        Args:
            config: 配置字典
            rate_limiter: 频率限制器实例
        """
        self.config = config or {}
        self.rate_limiter = rate_limiter or RateLimiter()
        
        # 创建UserAgent生成器
        try:
            self.ua = UserAgent()
        except:
            self.ua = None
        
        # 会话
        self._session: Optional[aiohttp.ClientSession] = None
        self._headers: Dict[str, str] = {
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
            'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
            'Accept-Encoding': 'gzip, deflate, br',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
        }
        
        # 验证回调
        self._verification_callback: Optional[Callable] = None
        
        # 统计信息
        self._stats = {
            'total_requests': 0,
            'successful_requests': 0,
            'failed_requests': 0,
            'total_bytes': 0,
        }
    
    def _get_user_agent(self) -> str:
        """获取User-Agent
        
        Returns:
            User-Agent字符串
        """
        if self.ua:
            try:
                return self.ua.random
            except:
                pass
        
        # 默认User-Agent
        return ('Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 '
                '(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36')
    
    async def _get_session(self) -> aiohttp.ClientSession:
        """获取或创建HTTP会话
        
        Returns:
            ClientSession实例
        """
        if self._session is None or self._session.closed:
            timeout = aiohttp.ClientTimeout(
                total=self.config.get('request_timeout', 30)
            )
            
            headers = self._headers.copy()
            if self.config.get('user_agent_rotation', True):
                headers['User-Agent'] = self._get_user_agent()
            
            self._session = aiohttp.ClientSession(
                timeout=timeout,
                headers=headers
            )
        
        return self._session
    
    async def get(self, 
                  url: str, 
                  headers: Optional[Dict[str, str]] = None,
                  allow_redirects: bool = True) -> Optional[str]:
        """发送GET请求
        
        Args:
            url: 目标URL
            headers: 额外的请求头
            allow_redirects: 是否允许重定向
            
        Returns:
            响应内容，失败返回None
        """
        await self.rate_limiter.acquire(url)
        
        session = await self._get_session()
        
        request_headers = {}
        if headers:
            request_headers.update(headers)
        
        if self.config.get('user_agent_rotation', True):
            request_headers['User-Agent'] = self._get_user_agent()
        
        start_time = time.time()
        
        try:
            self._stats['total_requests'] += 1
            
            async with session.get(
                url, 
                headers=request_headers,
                allow_redirects=allow_redirects
            ) as response:
                
                response_time = time.time() - start_time
                
                # 检查是否需要人工验证
                if await self._check_verification_needed(response, url):
                    content = await self._handle_verification(url)
                    if content:
                        self._stats['successful_requests'] += 1
                        return content
                    return None
                
                # 记录响应（用于自适应频率限制）
                if isinstance(self.rate_limiter, AdaptiveRateLimiter):
                    self.rate_limiter.record_response(response_time, response.status)
                
                if response.status == 200:
                    content = await response.text()
                    self._stats['total_bytes'] += len(content.encode('utf-8'))
                    self._stats['successful_requests'] += 1
                    return content
                else:
                    self._stats['failed_requests'] += 1
                    return None
                    
        except asyncio.TimeoutError:
            self._stats['failed_requests'] += 1
            return None
        except Exception as e:
            self._stats['failed_requests'] += 1
            return None
    
    async def _check_verification_needed(self, response: aiohttp.ClientResponse, url: str) -> bool:
        """检查是否需要人工验证
        
        Args:
            response: HTTP响应
            url: 请求URL
            
        Returns:
            是否需要验证
        """
        # 检查状态码
        if response.status in [403, 429]:
            return True
        
        # 检查响应内容
        if response.status == 200:
            try:
                content = await response.text()
                # 恢复响应位置，以便后续读取
                response._body = content.encode('utf-8')
                
                # 检查常见的验证页面特征
                verification_patterns = [
                    'captcha',
                    '验证码',
                    '人机验证',
                    '请完成安全验证',
                    '点击验证',
                    'slide',
                    'geetest',
                    'recaptcha',
                ]
                
                content_lower = content.lower()
                for pattern in verification_patterns:
                    if pattern in content_lower:
                        return True
                        
            except:
                pass
        
        return False
    
    async def _handle_verification(self, url: str) -> Optional[str]:
        """处理人工验证
        
        Args:
            url: 需要验证的URL
            
        Returns:
            验证后的页面内容
        """
        if self._verification_callback:
            return await self._verification_callback(url)
        
        # 如果没有设置回调，返回None
        return None
    
    def set_verification_callback(self, callback: Callable):
        """设置验证回调函数
        
        Args:
            callback: 回调函数，接收URL参数，返回内容
        """
        self._verification_callback = callback
    
    async def close(self):
        """关闭HTTP会话"""
        if self._session and not self._session.closed:
            await self._session.close()
    
    async def __aenter__(self):
        """异步上下文管理器入口"""
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """异步上下文管理器出口"""
        await self.close()
    
    def get_stats(self) -> Dict[str, Any]:
        """获取统计信息
        
        Returns:
            统计信息字典
        """
        return self._stats.copy()


class HTTPClientWithRetry(HTTPClient):
    """带重试机制的HTTP客户端"""
    
    def __init__(self, 
                 max_retries: int = 3,
                 retry_delay: float = 2.0,
                 **kwargs):
        """初始化带重试的HTTP客户端
        
        Args:
            max_retries: 最大重试次数
            retry_delay: 重试延迟（秒）
        """
        super().__init__(**kwargs)
        self.max_retries = max_retries
        self.retry_delay = retry_delay
    
    async def get(self, 
                  url: str, 
                  headers: Optional[Dict[str, str]] = None,
                  allow_redirects: bool = True) -> Optional[str]:
        """发送GET请求（带重试）
        
        Args:
            url: 目标URL
            headers: 额外的请求头
            allow_redirects: 是否允许重定向
            
        Returns:
            响应内容，失败返回None
        """
        last_exception = None
        
        for attempt in range(self.max_retries + 1):
            try:
                result = await super().get(url, headers, allow_redirects)
                if result is not None:
                    return result
                
                # 如果失败但不是最后一次尝试，等待后重试
                if attempt < self.max_retries:
                    wait_time = self.retry_delay * (2 ** attempt)  # 指数退避
                    await asyncio.sleep(wait_time)
                    
            except Exception as e:
                last_exception = e
                if attempt < self.max_retries:
                    await asyncio.sleep(self.retry_delay)
        
        return None