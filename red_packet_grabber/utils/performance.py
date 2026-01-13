"""
性能优化工具模块
实现线程池管理器，支持并发任务提交和执行
"""

import time
from concurrent.futures import ThreadPoolExecutor, Future
from typing import Callable, Any, Optional, List, Dict
from .logger import global_logger


class ThreadPoolManager:
    """线程池管理器"""
    
    def __init__(self, max_workers: int = 4):
        """
        初始化线程池管理器
        
        Args:
            max_workers: 最大工作线程数
        """
        self.max_workers = max_workers
        self.logger = global_logger.get_logger()
        
        # 创建线程池
        self.executor = ThreadPoolExecutor(max_workers=max_workers)
        
        # 活跃任务统计
        self._active_tasks: Dict[str, Future] = {}
        self._task_counter = 0
        
        self.logger.info(f"线程池管理器初始化完成，最大工作线程数: {max_workers}")
    
    def submit(
        self,
        func: Callable,
        *args: Any,
        callback: Optional[Callable] = None,
        **kwargs: Any
    ) -> str:
        """
        提交任务到线程池
        
        Args:
            func: 要执行的函数
            *args: 位置参数
            callback: 回调函数，任务完成后调用
            **kwargs: 关键字参数
            
        Returns:
            任务ID
        """
        self._task_counter += 1
        task_id = f"task_{self._task_counter}"
        
        try:
            # 提交任务
            future = self.executor.submit(self._wrap_task, func, args, kwargs, callback, task_id)
            self._active_tasks[task_id] = future
            
            self.logger.debug(f"任务已提交: {task_id}, 活跃任务数: {len(self._active_tasks)}")
            
            return task_id
            
        except Exception as e:
            self.logger.error(f"提交任务失败: {e}")
            raise
    
    def _wrap_task(
        self,
        func: Callable,
        args: tuple,
        kwargs: dict,
        callback: Optional[Callable],
        task_id: str
    ) -> Any:
        """
        包装任务函数，执行后清理
        
        Args:
            func: 要执行的函数
            args: 位置参数
            kwargs: 关键字参数
            callback: 回调函数
            task_id: 任务ID
            
        Returns:
            函数执行结果
        """
        start_time = time.time()
        result = None
        error = None
        
        try:
            # 执行任务
            self.logger.debug(f"任务开始执行: {task_id}")
            result = func(*args, **kwargs)
            
            execution_time = time.time() - start_time
            self.logger.debug(f"任务执行完成: {task_id}, 耗时: {execution_time:.3f}秒")
            
        except Exception as e:
            execution_time = time.time() - start_time
            error = e
            self.logger.error(f"任务执行失败: {task_id}, 耗时: {execution_time:.3f}秒, 错误: {e}")
        
        # 清理任务
        if task_id in self._active_tasks:
            del self._active_tasks[task_id]
        
        # 执行回调
        if callback:
            try:
                callback(result, error)
            except Exception as e:
                self.logger.error(f"回调函数执行失败: {e}")
        
        return result
    
    def get_active_task_count(self) -> int:
        """
        获取活跃任务数量
        
        Returns:
            活跃任务数量
        """
        return len(self._active_tasks)
    
    def get_task_status(self, task_id: str) -> Optional[str]:
        """
        获取任务状态
        
        Args:
            task_id: 任务ID
            
        Returns:
            任务状态 ('running', 'done', 'cancelled', None)
        """
        if task_id not in self._active_tasks:
            return None
        
        future = self._active_tasks[task_id]
        
        if future.running():
            return 'running'
        elif future.done():
            if future.cancelled():
                return 'cancelled'
            else:
                return 'done'
        
        return None
    
    def cancel_task(self, task_id: str) -> bool:
        """
        取消任务
        
        Args:
            task_id: 任务ID
            
        Returns:
            是否成功取消
        """
        if task_id not in self._active_tasks:
            return False
        
        future = self._active_tasks[task_id]
        cancelled = future.cancel()
        
        if cancelled:
            del self._active_tasks[task_id]
            self.logger.info(f"任务已取消: {task_id}")
        
        return cancelled
    
    def wait_for_all(self, timeout: Optional[float] = None) -> None:
        """
        等待所有任务完成
        
        Args:
            timeout: 超时时间（秒），None 表示无限等待
        """
        if not self._active_tasks:
            return
        
        self.logger.info(f"等待 {len(self._active_tasks)} 个任务完成...")
        
        futures = list(self._active_tasks.values())
        
        try:
            for future in futures:
                future.result(timeout=timeout)
        
        except TimeoutError:
            self.logger.warning(f"等待任务超时，仍有 {len(self._active_tasks)} 个任务未完成")
        except Exception as e:
            self.logger.error(f"等待任务时发生错误: {e}")
        
        self.logger.info("所有任务已完成")
    
    def shutdown(self, wait: bool = True) -> None:
        """
        关闭线程池
        
        Args:
            wait: 是否等待所有任务完成
        """
        self.logger.info("正在关闭线程池管理器...")
        self.executor.shutdown(wait=wait)
        self.logger.info("线程池管理器已关闭")
    
    def __del__(self):
        """析构函数"""
        try:
            self.shutdown(wait=False)
        except Exception:
            pass


class PerformanceMonitor:
    """性能监控器"""
    
    def __init__(self):
        """初始化性能监控器"""
        self.logger = global_logger.get_logger()
        self._metrics: Dict[str, List[float]] = {}
    
    def record(self, name: str, value: float) -> None:
        """
        记录性能指标
        
        Args:
            name: 指标名称
            value: 指标值
        """
        if name not in self._metrics:
            self._metrics[name] = []
        
        self._metrics[name].append(value)
        
        # 只保留最近 100 个记录
        if len(self._metrics[name]) > 100:
            self._metrics[name].pop(0)
    
    def get_average(self, name: str) -> Optional[float]:
        """
        获取指标平均值
        
        Args:
            name: 指标名称
            
        Returns:
            平均值，不存在返回 None
        """
        if name not in self._metrics or not self._metrics[name]:
            return None
        
        return sum(self._metrics[name]) / len(self._metrics[name])
    
    def get_max(self, name: str) -> Optional[float]:
        """
        获取指标最大值
        
        Args:
            name: 指标名称
            
        Returns:
            最大值，不存在返回 None
        """
        if name not in self._metrics or not self._metrics[name]:
            return None
        
        return max(self._metrics[name])
    
    def get_min(self, name: str) -> Optional[float]:
        """
        获取指标最小值
        
        Args:
            name: 指标名称
            
        Returns:
            最小值，不存在返回 None
        """
        if name not in self._metrics or not self._metrics[name]:
            return None
        
        return min(self._metrics[name])
    
    def get_count(self, name: str) -> int:
        """
        获取指标记录次数
        
        Args:
            name: 指标名称
            
        Returns:
            记录次数
        """
        return len(self._metrics.get(name, []))
    
    def clear(self, name: Optional[str] = None) -> None:
        """
        清除指标记录
        
        Args:
            name: 指标名称，None 表示清除所有
        """
        if name:
            self._metrics.pop(name, None)
        else:
            self._metrics.clear()
    
    def report(self) -> Dict[str, Dict[str, float]]:
        """
        生成性能报告
        
        Returns:
            性能报告字典
        """
        report = {}
        
        for name, values in self._metrics.items():
            if values:
                report[name] = {
                    'count': len(values),
                    'average': sum(values) / len(values),
                    'max': max(values),
                    'min': min(values)
                }
        
        return report


# 上下文管理器，用于测量代码执行时间
class Timer:
    """计时器上下文管理器"""
    
    def __init__(self, name: str = "操作", monitor: Optional[PerformanceMonitor] = None):
        """
        初始化计时器
        
        Args:
            name: 计时器名称
            monitor: 性能监控器，用于记录耗时
        """
        self.name = name
        self.monitor = monitor
        self.logger = global_logger.get_logger()
        self.start_time = 0.0
        self.end_time = 0.0
    
    def __enter__(self):
        """进入上下文"""
        self.start_time = time.time()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """退出上下文"""
        self.end_time = time.time()
        elapsed = self.end_time - self.start_time
        
        # 记录到监控器
        if self.monitor:
            self.monitor.record(self.name, elapsed)
        
        # 输出日志
        if elapsed < 0.001:
            self.logger.debug(f"{self.name} 耗时: {elapsed * 1000:.2f} 毫秒")
        else:
            self.logger.debug(f"{self.name} 耗时: {elapsed:.3f} 秒")
        
        return False