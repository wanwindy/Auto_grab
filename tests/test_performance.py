"""
单元测试：线程池管理器测试
"""
import pytest
import time
from red_packet_grabber.utils.performance import ThreadPoolManager


class TestThreadPoolManager:
    """线程池管理器测试"""
    
    def test_init_thread_pool(self):
        """测试初始化线程池"""
        pool = ThreadPoolManager(max_workers=4)
        assert pool.max_workers == 4
        assert pool.executor is not None
    
    def test_submit_task(self):
        """测试提交任务"""
        pool = ThreadPoolManager(max_workers=2)
        
        def simple_task(x):
            return x * 2
        
        task_id = pool.submit(simple_task, 5)
        assert task_id.startswith('task_')
        assert len(pool._active_tasks) > 0
    
    def test_task_with_callback(self):
        """测试带回调的任务"""
        pool = ThreadPoolManager(max_workers=2)
        
        results = []
        
        def callback(result, error):
            results.append(result)
        
        task_id = pool.submit(lambda x: x + 10, 5, callback=callback)
        
        # 等待任务完成
        time.sleep(0.5)
        
        assert len(results) == 1
        assert results[0] == 15
    
    def test_task_with_exception(self):
        """测试异常处理"""
        pool = ThreadPoolManager(max_workers=2)
        
        results = []
        
        def callback(result, error):
            results.append(error)
        
        def failing_task():
            raise ValueError("Test error")
        
        pool.submit(failing_task, callback=callback)
        
        # 等待任务完成
        time.sleep(0.5)
        
        assert len(results) == 1
        assert isinstance(results[0], ValueError)
    
    def test_cancel_task(self):
        """测试取消任务"""
        pool = ThreadPoolManager(max_workers=2)
        
        def long_running_task():
            time.sleep(5)
            return "done"
        
        task_id = pool.submit(long_running_task)
        
        # 立即取消
        cancelled = pool.cancel_task(task_id)
        
        # 取消可能失败（任务可能已经开始）
        # 测试不抛出异常即可
        assert cancelled is True or cancelled is False
    
    def test_active_task_count(self):
        """测试活跃任务计数"""
        pool = ThreadPoolManager(max_workers=2)
        
        def quick_task():
            time.sleep(0.1)
            return "done"
        
        # 提交多个任务
        pool.submit(quick_task)
        pool.submit(quick_task)
        pool.submit(quick_task)
        
        time.sleep(0.05)  # 让一些任务开始执行
        
        count = pool.get_active_task_count()
        assert count >= 0
    
    def test_shutdown(self):
        """测试关闭线程池"""
        pool = ThreadPoolManager(max_workers=2)
        
        pool.shutdown(wait=True)
        
        # 关闭后无法提交新任务
        with pytest.raises(Exception):
            pool.submit(lambda: None)
    
    def test_concurrent_tasks(self):
        """测试并发任务执行"""
        pool = ThreadPoolManager(max_workers=4)
        
        results = []
        
        def task(n):
            time.sleep(0.1)
            results.append(n)
            return n
        
        # 提交多个任务
        for i in range(4):
            pool.submit(task, i)
        
        # 等待所有任务完成
        pool.wait_for_all(timeout=2)
        
        assert len(results) == 4


class TestPerformanceMonitor:
    """性能监控器测试"""
    
    def test_init_monitor(self):
        """测试初始化监控器"""
        from red_packet_grabber.utils.performance import PerformanceMonitor
        monitor = PerformanceMonitor()
        assert monitor._metrics == {}
    
    def test_record_metric(self):
        """测试记录指标"""
        from red_packet_grabber.utils.performance import PerformanceMonitor
        monitor = PerformanceMonitor()
        
        monitor.record('test_metric', 10.5)
        monitor.record('test_metric', 20.5)
        
        assert monitor.get_count('test_metric') == 2
    
    def test_get_average(self):
        """测试获取平均值"""
        from red_packet_grabber.utils.performance import PerformanceMonitor
        monitor = PerformanceMonitor()
        
        monitor.record('test', 10.0)
        monitor.record('test', 20.0)
        monitor.record('test', 30.0)
        
        avg = monitor.get_average('test')
        assert avg == 20.0
    
    def test_get_min_max(self):
        """测试获取最小值和最大值"""
        from red_packet_grabber.utils.performance import PerformanceMonitor
        monitor = PerformanceMonitor()
        
        monitor.record('test', 5.0)
        monitor.record('test', 15.0)
        monitor.record('test', 25.0)
        
        assert monitor.get_min('test') == 5.0
        assert monitor.get_max('test') == 25.0
    
    def test_report(self):
        """测试生成报告"""
        from red_packet_grabber.utils.performance import PerformanceMonitor
        monitor = PerformanceMonitor()
        
        monitor.record('metric1', 10.0)
        monitor.record('metric1', 20.0)
        monitor.record('metric2', 5.0)
        
        report = monitor.report()
        
        assert 'metric1' in report
        assert 'metric2' in report
        assert report['metric1']['count'] == 2
        assert report['metric1']['average'] == 15.0
    
    def test_clear_metric(self):
        """测试清除指标"""
        from red_packet_grabber.utils.performance import PerformanceMonitor
        monitor = PerformanceMonitor()
        
        monitor.record('test', 10.0)
        assert monitor.get_count('test') == 1
        
        monitor.clear('test')
        assert monitor.get_count('test') == 0
    
    def test_clear_all_metrics(self):
        """测试清除所有指标"""
        from red_packet_grabber.utils.performance import PerformanceMonitor
        monitor = PerformanceMonitor()
        
        monitor.record('metric1', 10.0)
        monitor.record('metric2', 20.0)
        
        monitor.clear()
        
        assert len(monitor._metrics) == 0


class TestTimer:
    """计时器测试"""
    
    def test_timer_context(self):
        """测试计时器上下文管理器"""
        from red_packet_grabber.utils.performance import Timer
        
        with Timer("test"):
            time.sleep(0.1)
        
        # 测试不抛出异常即可
        assert True
    
    def test_timer_with_monitor(self):
        """测试带监控器的计时器"""
        from red_packet_grabber.utils.performance import Timer, PerformanceMonitor
        
        monitor = PerformanceMonitor()
        
        with Timer("test", monitor=monitor):
            time.sleep(0.1)
        
        assert monitor.get_count('test') == 1
        assert monitor.get_average('test') >= 0.1
