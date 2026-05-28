from typing import Dict, Optional
import json
import redis

from app.models.schema import TaskInfo
from app.core.config import settings

# 使用Redis存储任务状态（生产环境方案）
class TaskStateManager:
    """任务状态管理器 - 使用Redis进行分布式任务状态存储"""
    
    def __init__(self):
        try:
            self.redis_client = redis.from_url(settings.REDIS_URL)
            # 测试连接
            self.redis_client.ping()
            self.use_redis = True
        except Exception:
            # Redis不可用时回退到内存存储
            self.redis_client = None
            self.tasks: Dict[str, TaskInfo] = {}
            self.use_redis = False
    
    def get(self, task_id: str) -> Optional[TaskInfo]:
        """获取任务信息"""
        if self.use_redis:
            try:
                data = self.redis_client.get(f"task:{task_id}")
                if data:
                    return TaskInfo(**json.loads(data))
                return None
            except Exception:
                return None
        else:
            return self.tasks.get(task_id)
    
    def set(self, task_id: str, task_info: TaskInfo):
        """设置任务信息"""
        if self.use_redis:
            try:
                self.redis_client.set(f"task:{task_id}", task_info.model_dump_json(), ex=86400)  # 24小时过期
            except Exception:
                pass
        else:
            self.tasks[task_id] = task_info
    
    def delete(self, task_id: str):
        """删除任务信息"""
        if self.use_redis:
            try:
                self.redis_client.delete(f"task:{task_id}")
            except Exception:
                pass
        else:
            self.tasks.pop(task_id, None)
    
    def keys(self) -> list:
        """获取所有任务ID"""
        if self.use_redis:
            try:
                keys = self.redis_client.keys("task:*")
                return [key.decode().replace("task:", "") for key in keys]
            except Exception:
                return []
        else:
            return list(self.tasks.keys())
    
    def get_all(self) -> Dict[str, TaskInfo]:
        """获取所有任务信息"""
        if self.use_redis:
            try:
                keys = self.redis_client.keys("task:*")
                result = {}
                for key in keys:
                    data = self.redis_client.get(key)
                    if data:
                        task_id = key.decode().replace("task:", "")
                        result[task_id] = TaskInfo(**json.loads(data))
                return result
            except Exception:
                return {}
        else:
            return self.tasks.copy()

# 全局实例
task_state_manager = TaskStateManager()