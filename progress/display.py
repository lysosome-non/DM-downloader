"""进度显示模块"""
import time
from typing import Optional, Dict, Any

from rich.console import Console
from rich.progress import Progress, TaskID, TextColumn, BarColumn, TimeElapsedColumn, TimeRemainingColumn, SpinnerColumn
from rich.panel import Panel
from rich.table import Table
from rich.live import Live
from rich.layout import Layout

from .tracker import ProgressTracker


class ProgressDisplay:
    """进度显示器"""
    
    def __init__(self, tracker: Optional[ProgressTracker] = None):
        """初始化进度显示器
        
        Args:
            tracker: 进度追踪器实例
        """
        self.tracker = tracker or ProgressTracker()
        self.console = Console()
        
        # Rich Progress实例
        self._progress = Progress(
            SpinnerColumn(),
            TextColumn("[bold blue]{task.fields[name]}", justify="right"),
            BarColumn(bar_width=40),
            "[progress.percentage]{task.percentage:>3.0f}%",
            "•",
            TextColumn("{task.completed}/{task.total}"),
            "•",
            TimeElapsedColumn(),
            "•",
            TimeRemainingColumn(),
            console=self.console,
        )
        
        self._rich_tasks: Dict[str, TaskID] = {}
        self._live: Optional[Live] = None
    
    def format_time(self, seconds: float) -> str:
        """格式化时间
        
        Args:
            seconds: 秒数
            
        Returns:
            格式化后的时间字符串
        """
        if seconds < 60:
            return f"{int(seconds)}s"
        elif seconds < 3600:
            minutes = int(seconds / 60)
            secs = int(seconds % 60)
            return f"{minutes}m {secs}s"
        else:
            hours = int(seconds / 3600)
            minutes = int((seconds % 3600) / 60)
            return f"{hours}h {minutes}m"
    
    def format_speed(self, speed: float) -> str:
        """格式化速度
        
        Args:
            speed: 速度（项/秒）
            
        Returns:
            格式化后的速度字符串
        """
        if speed < 1:
            return f"{speed:.2f} 项/秒"
        elif speed < 10:
            return f"{speed:.1f} 项/秒"
        else:
            return f"{int(speed)} 项/秒"
    
    def start(self):
        """开始显示进度"""
        self._progress.start()
    
    def stop(self):
        """停止显示进度"""
        self._progress.stop()
    
    def add_task(self, task_id: str, name: str, total: int = 0):
        """添加任务到显示
        
        Args:
            task_id: 任务ID
            name: 任务名称
            total: 总项数
        """
        rich_task_id = self._progress.add_task(
            description="",
            total=total,
            completed=0,
            name=name
        )
        self._rich_tasks[task_id] = rich_task_id
        
        # 同时添加到追踪器
        self.tracker.add_task(task_id, name, total)
    
    def update_task(self, task_id: str, **kwargs):
        """更新任务显示
        
        Args:
            task_id: 任务ID
            **kwargs: 更新参数
        """
        # 更新追踪器
        self.tracker.update_task(task_id, **kwargs)
        
        # 更新Rich进度
        rich_task_id = self._rich_tasks.get(task_id)
        if rich_task_id is not None:
            update_args = {}
            if 'completed' in kwargs:
                update_args['completed'] = kwargs['completed']
            if 'total' in kwargs:
                update_args['total'] = kwargs['total']
            if 'current_item' in kwargs:
                # 更新任务字段
                pass
            
            if update_args:
                self._progress.update(rich_task_id, **update_args)
    
    def increment_completed(self, task_id: str, count: int = 1):
        """增加已完成数量
        
        Args:
            task_id: 任务ID
            count: 增加数量
        """
        self.tracker.increment_completed(task_id, count)
        
        rich_task_id = self._rich_tasks.get(task_id)
        if rich_task_id is not None:
            self._progress.advance(rich_task_id, count)
    
    def print_summary(self):
        """打印进度摘要"""
        summary = self.tracker.get_summary()
        
        table = Table(title="下载摘要", show_header=True, header_style="bold magenta")
        table.add_column("指标", style="cyan")
        table.add_column("数值", style="green")
        
        table.add_row("总任务数", str(summary['total_tasks']))
        table.add_row("已完成任务", str(summary['completed_tasks']))
        table.add_row("失败任务", str(summary['failed_tasks']))
        table.add_row("运行中任务", str(summary['running_tasks']))
        table.add_row("总章节数", str(summary['total_items']))
        table.add_row("已完成章节", str(summary['completed_items']))
        table.add_row("失败章节", str(summary['failed_items']))
        table.add_row("总体进度", f"{summary['overall_percentage']:.1f}%")
        table.add_row("总用时", self.format_time(summary['global_elapsed']))
        
        self.console.print()
        self.console.print(table)
    
    def print_task_details(self):
        """打印任务详情"""
        tasks = self.tracker.get_all_tasks()
        
        if not tasks:
            return
        
        table = Table(title="任务详情", show_header=True, header_style="bold blue")
        table.add_column("任务名称", style="cyan")
        table.add_column("状态", style="yellow")
        table.add_column("进度", style="green")
        table.add_column("速度", style="magenta")
        table.add_column("ETA", style="blue")
        
        status_colors = {
            "pending": "dim",
            "running": "bold yellow",
            "completed": "bold green",
            "failed": "bold red",
        }
        
        for task in tasks.values():
            status_style = status_colors.get(task.status, "white")
            
            table.add_row(
                task.name,
                f"[{status_style}]{task.status}[/{status_style}]",
                f"{task.completed}/{task.total} ({task.percentage:.1f}%)",
                self.format_speed(task.speed),
                self.format_time(task.eta) if task.eta > 0 else "-"
            )
        
        self.console.print(table)
    
    def print_status(self, message: str, style: str = ""):
        """打印状态消息
        
        Args:
            message: 消息内容
            style: 样式
        """
        if style:
            self.console.print(f"[{style}]{message}[/{style}]")
        else:
            self.console.print(message)
    
    def print_success(self, message: str):
        """打印成功消息
        
        Args:
            message: 消息内容
        """
        self.console.print(f"[bold green]✓[/bold green] {message}")
    
    def print_error(self, message: str):
        """打印错误消息
        
        Args:
            message: 消息内容
        """
        self.console.print(f"[bold red]✗[/bold red] {message}")
    
    def print_warning(self, message: str):
        """打印警告消息
        
        Args:
            message: 消息内容
        """
        self.console.print(f"[bold yellow]⚠[/bold yellow] {message}")
    
    def print_info(self, message: str):
        """打印信息消息
        
        Args:
            message: 消息内容
        """
        self.console.print(f"[blue]ℹ[/blue] {message}")
    
    def __enter__(self):
        """上下文管理器入口"""
        self.start()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """上下文管理器出口"""
        self.stop()
        return False