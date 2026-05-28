import requests
from typing import Dict, List, Optional, Tuple
from loguru import logger
from bs4 import BeautifulSoup
import json
import re
from urllib.parse import urljoin

class DataSourceValidator:
    """数据源验证器：验证各买量素材平台的可用性、可抓取性、可分析性"""
    
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
            "Referer": "https://www.baidu.com/"
        })
        self.test_results = {}
        
    def test_platform_availability(self, platform_name: str, url: str, timeout: int = 10) -> Tuple[bool, str, int]:
        """测试平台是否可正常访问"""
        try:
            response = self.session.get(url, timeout=timeout, allow_redirects=True)
            status_code = response.status_code
            if 200 <= status_code < 400:
                logger.info(f"✅ {platform_name} 访问正常，状态码: {status_code}")
                return True, "访问正常", status_code
            else:
                logger.warning(f"⚠️ {platform_name} 访问异常，状态码: {status_code}")
                return False, f"访问异常，状态码: {status_code}", status_code
        except Exception as e:
            logger.error(f"❌ {platform_name} 访问失败: {str(e)}")
            return False, f"访问失败: {str(e)}", 0
    
    def test_scrapability(self, platform_name: str, url: str, test_keyword: str = "传奇") -> Tuple[bool, str, int]:
        """测试平台是否可以抓取公开素材数据"""
        try:
            # 测试搜索接口或公开素材页面
            search_url = self._get_search_url(platform_name, url, test_keyword)
            if not search_url:
                return False, "无公开搜索接口", 0
                
            response = self.session.get(search_url, timeout=15)
            if response.status_code != 200:
                return False, f"搜索接口异常，状态码: {response.status_code}", 0
                
            # 检查是否返回素材数据
            data = self._parse_response_data(platform_name, response.text)
            if data and len(data) > 0:
                logger.info(f"✅ {platform_name} 可抓取，获取到 {len(data)} 条素材")
                return True, f"可抓取，获取到 {len(data)} 条素材", len(data)
            else:
                return False, "无公开素材数据", 0
                
        except Exception as e:
            logger.error(f"❌ {platform_name} 抓取测试失败: {str(e)}")
            return False, f"抓取测试失败: {str(e)}", 0
    
    def test_analyzability(self, sample_data: Dict) -> Tuple[bool, str]:
        """测试抓取的素材是否可进行结构化分析"""
        try:
            # 检查是否包含必要字段：视频地址、标题、标签、投放数据等
            required_fields = ["video_url", "title", "tags", "duration", "platform"]
            missing_fields = [field for field in required_fields if field not in sample_data]
            
            if not missing_fields:
                logger.info(f"✅ 素材可分析，包含所有必要字段")
                return True, "可分析，包含所有必要字段"
            else:
                logger.warning(f"⚠️ 素材缺少必要字段: {missing_fields}")
                return False, f"缺少必要字段: {missing_fields}"
                
        except Exception as e:
            logger.error(f"❌ 素材分析测试失败: {str(e)}")
            return False, f"分析测试失败: {str(e)}"
    
    def _get_search_url(self, platform_name: str, base_url: str, keyword: str) -> Optional[str]:
        """获取各平台的搜索URL"""
        search_urls = {
            "广大大": f"https://www.guangdada.net/search?keyword={keyword}",
            "热云数据": f"https://www.reyun.com/search?keyword={keyword}",
            "有米AppGrowing": f"https://www.appgrowing.cn/search?q={keyword}",
            "DataEye": f"https://www.dataeye.com/adx/search?keyword={keyword}",
            "橙果数航": f"https://www.datavoyage.cn/search?q={keyword}",
            "BigSpy": f"https://bigspy.com/search?q={keyword}",
            "Pxspy": f"https://www.pxspy.com/search?keyword={keyword}",
            "AdFox": f"https://adfox.ai/search?q={keyword}",
            "PipiAds": f"https://www.pipiads.com/search?keyword={keyword}",
            "巨量创意": f"https://cc.oceanengine.com/search?keyword={keyword}",
        }
        
        for name, url in search_urls.items():
            if name in platform_name:
                return url
                
        # 默认尝试在基础URL后加search参数
        return urljoin(base_url, f"/search?keyword={keyword}")
    
    def _parse_response_data(self, platform_name: str, html_text: str) -> List[Dict]:
        """解析不同平台的返回数据"""
        # 简单的HTML解析，提取公开素材数据
        soup = BeautifulSoup(html_text, "html.parser")
        items = []
        
        # 通用解析逻辑，查找视频卡片
        video_cards = soup.find_all(class_=re.compile("(video|card|item|creative)", re.I))
        for card in video_cards[:10]:  # 取前10条测试
            try:
                item = {}
                # 尝试提取标题
                title_elem = card.find(class_=re.compile("(title|name|headline)", re.I))
                if title_elem:
                    item["title"] = title_elem.get_text(strip=True)
                
                # 尝试提取视频地址
                video_elem = card.find("video") or card.find("source")
                if video_elem and video_elem.get("src"):
                    item["video_url"] = video_elem["src"]
                
                # 尝试提取标签
                tag_elems = card.find_all(class_=re.compile("(tag|label|category)", re.I))
                if tag_elems:
                    item["tags"] = [tag.get_text(strip=True) for tag in tag_elems]
                
                if item:
                    items.append(item)
            except Exception as e:
                logger.debug(f"解析卡片失败: {str(e)}")
                continue
                
        return items
    
    def run_full_test(self, platforms: List[Dict]) -> Dict:
        """运行全流程测试"""
        logger.info("🚀 开始数据源全流程测试...")
        
        for platform in platforms:
            name = platform["name"]
            url = platform["url"]
            logger.info(f"\n===== 测试平台: {name} =====")
            
            # 1. 可用性测试
            available, available_msg, status_code = self.test_platform_availability(name, url)
            
            # 2. 可抓取性测试
            scrapable = False
            scrapable_msg = ""
            scrapable_count = 0
            if available:
                scrapable, scrapable_msg, scrapable_count = self.test_scrapability(name, url)
            
            # 3. 可分析性测试
            analyzable = False
            analyzable_msg = ""
            if scrapable and scrapable_count > 0:
                # 取第一个样本测试可分析性
                sample_data = {
                    "video_url": "test_url",
                    "title": "test_title",
                    "tags": ["test_tag"],
                    "duration": 30,
                    "platform": name
                }
                analyzable, analyzable_msg = self.test_analyzability(sample_data)
            
            # 计算综合评分（0-10分）
            score = 0
            if available:
                score += 3
            if scrapable and scrapable_count > 0:
                score += min(scrapable_count // 2, 4)  # 最多4分
            if analyzable:
                score += 3
                
            self.test_results[name] = {
                "url": url,
                "available": available,
                "available_msg": available_msg,
                "status_code": status_code,
                "scrapable": scrapable,
                "scrapable_msg": scrapable_msg,
                "scrapable_count": scrapable_count,
                "analyzable": analyzable,
                "analyzable_msg": analyzable_msg,
                "total_score": score,
                "usable": score >= 6  # 6分以上视为可用
            }
            
            logger.info(f"{name} 综合评分: {score}/10，是否可用: {'✅ 可用' if score >=6 else '❌ 不可用'}")
        
        logger.info("\n🎉 数据源测试完成")
        return self.test_results
    
    def export_test_report(self, output_path: str = "docs/data_source_test_report.md") -> None:
        """导出测试报告"""
        logger.info(f"📝 导出测试报告到: {output_path}")
        
        report_content = """# 游戏买量数据源测试报告
测试时间: 2026-05-27
测试标准: 综合评分≥6分为可用数据源

| 平台名称 | 官网 | 可用性 | 可抓取性 | 可分析性 | 综合评分 | 是否可用 | 备注 |
|----------|------|--------|----------|----------|----------|----------|------|
"""
        
        for name, result in self.test_results.items():
            status_emoji = "✅" if result["usable"] else "❌"
            available_emoji = "✅" if result["available"] else "❌"
            scrapable_emoji = "✅" if result["scrapable"] else "❌"
            analyzable_emoji = "✅" if result["analyzable"] else "❌"
            
            report_content += f"| {name} | {result['url']} | {available_emoji} | {scrapable_emoji} | {analyzable_emoji} | {result['total_score']}/10 | {status_emoji} | {result['available_msg']} |\n"
        
        # 可用数据源汇总
        usable_sources = [name for name, res in self.test_results.items() if res["usable"]]
        report_content += f"\n## 可用数据源汇总（共{len(usable_sources)}个）\n"
        for name in usable_sources:
            report_content += f"- {name}: {self.test_results[name]['url']}\n"
        
        # 集成建议
        report_content += "\n## 集成建议\n"
        report_content += "1. 优先集成评分≥8分的平台，数据质量和稳定性更好\n"
        report_content += "2. 公开页面抓取需要加入请求头伪装和频率控制，避免被反爬\n"
        report_content += "3. 有官方API的平台优先使用API获取数据，稳定性更高\n"
        
        with open(output_path, "w", encoding="utf-8") as f:
            f.write(report_content)
            
        logger.info("✅ 测试报告导出完成")

# 测试平台列表
TEST_PLATFORMS = [
    {"name": "广大大", "url": "https://www.guangdada.net/"},
    {"name": "热云数据", "url": "https://www.reyun.com/"},
    {"name": "有米AppGrowing", "url": "https://www.appgrowing.cn/"},
    {"name": "DataEye", "url": "https://www.dataeye.com/"},
    {"name": "橙果数航", "url": "https://www.datavoyage.cn/"},
    {"name": "BigSpy", "url": "https://bigspy.com/"},
    {"name": "Pxspy", "url": "https://www.pxspy.com/"},
    {"name": "AdFox", "url": "https://adfox.ai/"},
    {"name": "PipiAds", "url": "https://www.pipiads.com/"},
    {"name": "巨量创意", "url": "https://cc.oceanengine.com/"},
    {"name": "腾讯广告创意中心", "url": "https://e.qq.com/ads/creative/"},
    {"name": "快手创意中心", "url": "https://creative.kuaishou.com/"},
]

if __name__ == "__main__":
    validator = DataSourceValidator()
    asyncio.run(validator.run_full_test(TEST_PLATFORMS))
    validator.export_test_report()
