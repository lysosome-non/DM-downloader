"""进度追踪器"""
import time
from typing import Dict, Any, Optional
from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class TaskProgress:
    """任务进度"""
    task_id: str
    name: str
    total: int = 0
    completed: int = 0
    failed: int = 0
    start_time: float = field(default_factory=time.time)
    end_time: Optional[float] = None
    status: str = "pending"  # pending, running, completed, failed
    current_item: str = ""
    
    @property
    def percentage(self) -> float:
        """获取完成百分比"""
        if self.total == 0:
            return 0.0
        return (self.completed / self.total) * 100
    
    @property
    def elapsed_time(self) -> float:
        """获取已用时间（秒）"""
        end = self.end_time or time.time()
        return end - self.start_time
    
    @property
    def eta(self) -> float:
        """获取预计剩余时间（秒）"""
        if self.completed == 0 or self.status != "running":
            return 0.0
        
        rate = self.completed / self.elapsed_time
        remaining = self.total - self.completed
        return remaining / rate if rate > 0 else 0.0
    
    @property
    def speed(self) -> float:
        """获取处理速度（项/秒）"""
        elapsed = self.elapsed_time
        if elapsed == 0:
            return 0.0
        return self.completed / elapsed


class ProgressTracker:
    """进度追踪器"""
    
    def __init__(self):
        """初始化进度追踪器"""
        self._tasks: Dict[str, TaskProgress] = {}
        self._global_start_time = time.time()
    
    def add_task(self, task_id: str, name: str, total: int = 0) -> TaskProgress:
        """添加任务
        
        Args:
            task_id: 任务ID
            name: 任务名称
            total: 总项数
            
        Returns:
            任务进度对象
        """
        task = TaskProgress(
            task_id=task_id,
            name=name,
            total=total
        )
        self._tasks[task_id] = task
        return task
    
    def get_task(self, task_id: str) -> Optional[TaskProgress]:
        """获取任务进度
        
        Args:
            task_id: 任务ID
            
        Returns:
            任务进度对象
        """
        return self._tasks.get(task_id)
    
    def update_task(self, task_id: str, **kwargs):
        """更新任务进度
        
        Args:
            task_id: 任务ID
            **kwargs: 要更新的字段
        """
        task = self._tasks.get(task_id)
        if task:
            for key, value in kwargs.items():
                if hasattr(task, key):
                    setattr(task, key, value)
    
    def increment_completed(self, task_id: str, count: int = 1):
        """增加已完成数量
        
        Args:
            task_id: 任务ID
            count: 增加数量
        """
        task = self._tasks.get(task_id)
        if task:
            task.completed += count
    
    def increment_failed(self, task_id: str, count: int = 1):
        """增加失败数量
        
        Args:
            task_id: 任务ID
            count: 增加数量
        """
        task = self._tasks.get(task_id)
        if task:
            task.failed += count
    
    def start_task(self, task_id: str):
        """开始任务
        
        Args:
            task_id: 任务ID
        """
        self.update_task(task_id, status="running", start_time=time.time())
    
    def complete_task(self, task_id: str):
        """完成任务
        
        Args:
            task_id: 任务ID
        """
        self.update_task(task_id, status="completed", end_time=time.time())
    
    def fail_task(self, task_id: str):
        """标记任务失败
        
        Args:
            task_id: 任务ID
        """
        self.update_task(task_id, status="failed", end_time=time.time())
    
    def get_all_tasks(self) -> Dict[str, TaskProgress]:
        """获取所有任务
        
        Returns:
            任务字典
        """
        return self._tasks.copy()
    
    def get_summary(self) -> Dict[str, Any]:
        """获取进度摘要
        
        Returns:
            摘要字典
        """
        total_tasks = len(self._tasks)
        completed_tasks = sum(1 for t in self._tasks.values() if t.status == "completed")
        failed_tasks = sum(1 for t in self._tasks.values() if t.status == "failed")
        running_tasks = sum(1 for t in self._tasks.values() if t.status == "running")
        
        total_items = sum(t.total for t in self._tasks.values())
        completed_items = sum(t.completed for t in self._tasks.values())
        failed_items = sum(t.failed for t in self._tasks.values())
        
        global_elapsed = time.time() - self._global_start_time
        
        overall_percentage = (completed_items / total_items * 100) if total_items > 0 else 0
        
        return {
            "total_tasks": total_tasks,
            "completed_tasks": completed_tasks,
            "failed_tasks": failed_tasks,
            "running_tasks": running_tasks,
            "total_items": total_items,
            "completed_items": completed_items,
            "failed_items": failed_items,
            "overall_percentage": overall_percentage,
            "global_elapsed": global_elapsed,
        }
    
    def reset(self):
        """重置所有进度"""
        self._tasks.clear()
        self._global_start_time = time.time()