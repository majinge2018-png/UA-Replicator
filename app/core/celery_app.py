from celery import Celery
from app.core.config import settings
import os

# 初始化Celery
celery = Celery(
    "ua_replicator",
    broker=settings.REDIS_URL,
    backend=settings.REDIS_URL,
    include=["app.tasks.video_tasks"]
)

# 配置
celery.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="Asia/Shanghai",
    enable_utc=True,
    task_track_started=True,
    task_time_limit=3600,  # 单个任务最长执行1小时
    task_soft_time_limit=3300,
    worker_prefetch_multiplier=1,
    worker_max_tasks_per_child=10,
)

# 自动发现任务
celery.autodiscover_tasks(["app.tasks"])

if __name__ == "__main__":
    celery.start()
