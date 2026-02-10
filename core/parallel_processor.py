"""并行处理器模块"""
import asyncio
from typing import List, Callable, Any, Optional
from concurrent.futures import ThreadPoolExecutor


class ParallelProcessor:
    """并行处理器
    
    用于管理多任务并行执行
    """
    
    def __init__(self, max_workers: int = 3):
        """初始化并行处理器
        
        Args:
            max_workers: 最大并发工作数
        """
        self.max_workers = max_workers
        self._semaphore = asyncio.Semaphore(max_workers)
        self._results: List[Any] = []
        self._errors: List[Exception] = []
    
    async def execute(self, 
                      tasks: List[Callable], 
                      *args, 
                      **kwargs) -> List[Any]:
        """执行多个任务
        
        Args:
            tasks: 任务函数列表
            *args: 任务函数参数
            **kwargs: 任务函数关键字参数
            
        Returns:
            任务结果列表
        """
        self._results = []
        self._errors = []
        
        async def run_task(task_func: Callable):
            async with self._semaphore:
                try:
                    if asyncio.iscoroutinefunction(task_func):
                        result = await task_func(*args, **kwargs)
                    else:
                        result = task_func(*args, **kwargs)
                    self._results.append(result)
                    return result
                except Exception as e:
                    self._errors.append(e)
                    return None
        
        # 创建并执行所有任务
        coroutines = [run_task(task) for task in tasks]
        await asyncio.gather(*coroutines, return_exceptions=True)
        
        return self._results
    
    async def execute_with_callback(self,
                                    tasks: List[Callable],
                                    callback: Optional[Callable] = None,
                                    *args,
                                    **kwargs) -> List[Any]:
        """执行任务并回调
        
        Args:
            tasks: 任务函数列表
            callback: 完成回调函数
            *args: 任务函数参数
            **kwargs: 任务函数关键字参数
            
        Returns:
            任务结果列表
        """
        results = await self.execute(tasks, *args, **kwargs)
        
        if callback:
            for result in results:
                if asyncio.iscoroutinefunction(callback):
                    await callback(result)
                else:
                    callback(result)
        
        return results
    
    def get_results(self) -> List[Any]:
        """获取所有结果
        
        Returns:
            结果列表
        """
        return self._results.copy()
    
    def get_errors(self) -> List[Exception]:
        """获取所有错误
        
        Returns:
            错误列表
        """
        return self._errors.copy()
    
    def has_errors(self) -> bool:
        """检查是否有错误
        
        Returns:
            是否有错误
        """
        return len(self._errors) > 0


class TaskQueue:
    """任务队列"""
    
    def __init__(self, max_concurrent: int = 3):
        """初始化任务队列
        
        Args:
            max_concurrent: 最大并发数
        """
        self.max_concurrent = max_concurrent
        self._queue: asyncio.Queue = asyncio.Queue()
        self._semaphore = asyncio.Semaphore(max_concurrent)
        self._results: List[Any] = []
    
    async def add_task(self, task_func: Callable, *args, **kwargs):
        """添加任务到队列
        
        Args:
            task_func: 任务函数
            *args: 任务参数
            **kwargs: 任务关键字参数
        """
        await self._queue.put((task_func, args, kwargs))
    
    async def process(self) -> List[Any]:
        """处理队列中的所有任务
        
        Returns:
            结果列表
        """
        self._results = []
        tasks = []
        
        while not self._queue.empty():
            task_func, args, kwargs = await self._queue.get()
            
            async def run_task(func=task_func, a=args, k=kwargs):
                async with self._semaphore:
                    try:
                        if asyncio.iscoroutinefunction(func):
                            result = await func(*a, **k)
                        else:
                            result = func(*a, **k)
                        self._results.append(result)
                        return result
                    except Exception as e:
                        self._results.append(e)
                        return e
            
            tasks.append(run_task())
        
        if tasks:
            await asyncio.gather(*tasks, return_exceptions=True)
        
        return self._results
