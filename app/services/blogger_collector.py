import yaml
import requests
import time
import random
from datetime import datetime
from typing import List, Dict, Optional
from loguru import logger
from bs4 import BeautifulSoup
import re
from pathlib import Path

class BloggerCollector:
    """游戏买量博主内容采集器：支持分批次定时抓取，可扩展配置"""
    
    def __init__(self, config_path: str = "config/blogger_sources.yaml"):
        self.config_path = Path(config_path)
        self.load_config()
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8"
        })
        
    def load_config(self):
        """加载配置文件"""
        with open(self.config_path, "r", encoding="utf-8") as f:
            self.config = yaml.safe_load(f)
        self.bloggers = self.config.get("bloggers", [])
        self.scheduler_config = self.config.get("scheduler", {})
        logger.info(f"✅ 加载博主配置成功，共 {len(self.bloggers)} 个博主")
        
    def save_config(self):
        """保存配置更新"""
        with open(self.config_path, "w", encoding="utf-8") as f:
            yaml.dump(self.config, f, allow_unicode=True, sort_keys=False)
        logger.info("✅ 配置已保存")
        
    def add_blogger(self, blogger_info: Dict) -> str:
        """
        添加新博主
        :param blogger_info: 博主信息，包含name, platform, homepage, content_type, batch, tags等
        :return: 新博主ID
        """
        # 生成ID
        platform_short = blogger_info["platform"].lower()[:2]
        max_id = max([int(b["id"].split("_")[-1]) for b in self.bloggers if b["id"].startswith(platform_short)], default=0)
        new_id = f"{platform_short}_{max_id + 1:03d}"
        blogger_info["id"] = new_id
        blogger_info["status"] = 0  # 待测试
        self.bloggers.append(blogger_info)
        self.save_config()
        logger.info(f"✅ 添加新博主成功: {blogger_info['name']}, ID: {new_id}")
        return new_id
        
    def get_bloggers_by_batch(self, batch: int) -> List[Dict]:
        """按批次获取博主列表"""
        return [b for b in self.bloggers if b.get("batch") == batch and b.get("status") == 0]
        
    def get_all_enabled_bloggers(self) -> List[Dict]:
        """获取所有可用博主"""
        return [b for b in self.bloggers if b.get("status") == 1]
        
    def _random_delay(self):
        """随机延时，避免反爬"""
        min_d, max_d = self.scheduler_config.get("random_delay_range", [1, 5])
        delay = random.uniform(min_d, max_d)
        time.sleep(delay)
        
    def test_blogger_accessibility(self, blogger: Dict) -> bool:
        """测试博主主页可访问性"""
        if not blogger.get("homepage"):
            logger.warning(f"⚠️ 博主 {blogger['name']} 未配置主页，跳过测试")
            return False
            
        try:
            response = self.session.get(blogger["homepage"], timeout=10, allow_redirects=True)
            if 200 <= response.status_code < 400:
                logger.info(f"✅ 博主 {blogger['name']} 主页可访问")
                return True
            else:
                logger.warning(f"⚠️ 博主 {blogger['name']} 主页访问异常，状态码: {response.status_code}")
                return False
        except Exception as e:
            logger.error(f"❌ 博主 {blogger['name']} 主页访问失败: {str(e)}")
            return False
            
    def test_content_scrapability(self, blogger: Dict) -> bool:
        """测试博主内容可抓取性"""
        if not blogger.get("homepage"):
            return False
            
        try:
            response = self.session.get(blogger["homepage"], timeout=10)
            soup = BeautifulSoup(response.text, "html.parser")
            
            # 检查是否有公开内容
            content_selectors = [
                "div[class*='content']", "div[class*='post']", "div[class*='video']", 
                "div[class*='article']", "div[class*='item']", "li[class*='item']"
            ]
            
            for selector in content_selectors:
                items = soup.select(selector)
                if items and len(items) > 0:
                    logger.info(f"✅ 博主 {blogger['name']} 可抓取公开内容，共 {len(items)} 条")
                    return True
                    
            # 检查是否有视频/文章标题
            titles = soup.find_all(["h1", "h2", "h3", "h4"], class_=re.compile("(title|headline)", re.I))
            if titles and len(titles) > 0:
                logger.info(f"✅ 博主 {blogger['name']} 可抓取内容标题")
                return True
                
            logger.warning(f"⚠️ 博主 {blogger['name']} 无公开可抓取内容")
            return False
            
        except Exception as e:
            logger.error(f"❌ 博主 {blogger['name']} 内容抓取测试失败: {str(e)}")
            return False
            
    def run_batch_test(self, batch: int) -> Dict:
        """运行指定批次的测试"""
        logger.info(f"🚀 开始执行批次 {batch} 的博主测试...")
        bloggers = self.get_bloggers_by_batch(batch)
        logger.info(f"批次 {batch} 共 {len(bloggers)} 个待测试博主")
        
        results = {
            "total": len(bloggers),
            "passed": 0,
            "failed": 0,
            "details": []
        }
        
        start_time = time.time()
        max_per_hour = self.scheduler_config.get("max_requests_per_hour", 20)
        interval = 3600 / max_per_hour  # 请求间隔
        
        for blogger in bloggers:
            logger.info(f"\n===== 测试博主: {blogger['name']} =====")
            
            # 1. 可用性测试
            accessible = self.test_blogger_accessibility(blogger)
            
            # 2. 可抓取性测试
            scrapable = False
            if accessible:
                scrapable = self.test_content_scrapability(blogger)
            
            # 更新状态
            if accessible and scrapable:
                blogger["status"] = 1  # 测试通过
                results["passed"] += 1
                status = "✅ 通过"
            else:
                blogger["status"] = 2  # 测试失败
                results["failed"] += 1
                status = "❌ 失败"
                
            results["details"].append({
                "id": blogger["id"],
                "name": blogger["name"],
                "platform": blogger["platform"],
                "accessible": accessible,
                "scrapable": scrapable,
                "status": status
            })
            
            logger.info(f"博主 {blogger['name']} 测试结果: {status}")
            
            # 控制请求频率
            elapsed = time.time() - start_time
            if elapsed < interval:
                time.sleep(interval - elapsed)
                
        # 保存配置更新
        self.save_config()
        
        logger.info(f"\n🎉 批次 {batch} 测试完成，通过: {results['passed']}/{results['total']}")
        return results
        
    def get_today_batch(self) -> int:
        """获取今天应该执行的批次（按当前日期自动计算）"""
        # 按日期模3计算，支持从任意日期开始
        day_of_month = datetime.now().day
        batch = (day_of_month - 1) % 3 + 1
        logger.info(f"📅 今天是当月第 {day_of_month} 天，执行批次 {batch}")
        return batch
        
    def run_daily_test(self) -> Dict:
        """执行每日定时测试"""
        current_hour = datetime.now().hour
        start_hour = int(self.scheduler_config.get("daily_start_time", "20:00").split(":")[0])
        duration = self.scheduler_config.get("daily_duration", 3)
        
        if current_hour < start_hour or current_hour >= start_hour + duration:
            logger.warning(f"⚠️ 当前时间 {current_hour} 不在测试时段 {start_hour}:00-{start_hour+duration}:00")
            return {}
            
        batch = self.get_today_batch()
        return self.run_batch_test(batch)
        
    def search_content(self, keyword: str, platforms: Optional[List[str]] = None, limit: int = 20) -> List[Dict]:
        """
        搜索博主内容
        :param keyword: 搜索关键词
        :param platforms: 指定平台，默认全部可用平台
        :param limit: 返回结果数量
        :return: 内容列表
        """
        enabled_bloggers = self.get_all_enabled_bloggers()
        if platforms:
            enabled_bloggers = [b for b in enabled_bloggers if b["platform"] in platforms]
            
        results = []
        for blogger in enabled_bloggers[:limit]:
            # TODO: 实现真实内容搜索逻辑，这里先返回结构
            results.append({
                "blogger_id": blogger["id"],
                "blogger_name": blogger["name"],
                "platform": blogger["platform"],
                "title": f"关于{keyword}的相关内容",
                "content": f"博主{blogger['name']}发布的关于{keyword}的买量相关内容",
                "tags": blogger.get("tags", []),
                "publish_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            })
            self._random_delay()
            
        return results[:limit]
        
    def export_test_report(self, output_path: str = "docs/博主数据源测试报告.md") -> None:
        """导出测试报告"""
        passed = len([b for b in self.bloggers if b["status"] == 1])
        failed = len([b for b in self.bloggers if b["status"] == 2])
        pending = len([b for b in self.bloggers if b["status"] == 0])
        
        report_content = f"""# 游戏买量博主数据源测试报告
**测试时间**: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}
**总博主数量**: {len(self.bloggers)}
**测试通过**: {passed} 个
**测试失败**: {failed} 个
**待测试**: {pending} 个

## 测试结果汇总
| 批次 | 总数量 | 通过 | 失败 | 通过率 |
|------|--------|------|------|--------|
"""
        for batch in [1, 2, 3]:
            batch_bloggers = [b for b in self.bloggers if b.get("batch") == batch]
            batch_passed = len([b for b in batch_bloggers if b["status"] == 1])
            batch_total = len(batch_bloggers)
            rate = f"{batch_passed/batch_total*100:.1f}%" if batch_total > 0 else "0%"
            report_content += f"| {batch} | {batch_total} | {batch_passed} | {batch_total - batch_passed} | {rate} |\n"
            
        report_content += "\n## 可用博主列表\n"
        for blogger in self.get_all_enabled_bloggers():
            report_content += f"- [{blogger['name']}]({blogger.get('homepage', '#')}) - {blogger['platform']} - {blogger['content_type']}\n"
            
        report_content += "\n## 测试失败博主列表\n"
        for blogger in [b for b in self.bloggers if b["status"] == 2]:
            report_content += f"- {blogger['name']} - {blogger['platform']} - 访问/抓取失败\n"
            
        with open(output_path, "w", encoding="utf-8") as f:
            f.write(report_content)
            
        logger.info(f"✅ 测试报告已导出到: {output_path}")

# 全局单例
blogger_collector = BloggerCollector()
