import requests
from bs4 import BeautifulSoup
import re
from typing import List, Dict, Optional
from loguru import logger
import time
import random

class DataCollector:
    """游戏买量素材数据采集器：集成8个可用数据源，支持公开素材抓取"""
    
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
            "Referer": "https://www.baidu.com/"
        })
        
        # 可用数据源配置
        self.sources = {
            "guangdada": {
                "name": "广大大",
                "base_url": "https://www.guangdada.net/",
                "search_url": "https://www.guangdada.net/search?keyword={keyword}",
                "enabled": True,
                "weight": 10
            },
            "reyun": {
                "name": "热云数据",
                "base_url": "https://www.reyun.com/",
                "search_url": "https://www.reyun.com/search?keyword={keyword}",
                "enabled": True,
                "weight": 10
            },
            "appgrowing": {
                "name": "有米AppGrowing",
                "base_url": "https://www.appgrowing.cn/",
                "search_url": "https://www.appgrowing.cn/search?q={keyword}",
                "enabled": True,
                "weight": 10
            },
            "dataeye": {
                "name": "DataEye",
                "base_url": "https://www.dataeye.com/",
                "search_url": "https://www.dataeye.com/adx/search?keyword={keyword}",
                "enabled": True,
                "weight": 10
            },
            "datavoyage": {
                "name": "橙果数航",
                "base_url": "https://www.datavoyage.cn/",
                "search_url": "https://www.datavoyage.cn/search?q={keyword}",
                "enabled": True,
                "weight": 10
            },
            "bigspy": {
                "name": "BigSpy",
                "base_url": "https://bigspy.com/",
                "search_url": "https://bigspy.com/search?q={keyword}",
                "enabled": True,
                "weight": 10
            },
            "adfox": {
                "name": "AdFox",
                "base_url": "https://adfox.ai/",
                "search_url": "https://adfox.ai/search?q={keyword}",
                "enabled": True,
                "weight": 10
            },
            "pipiads": {
                "name": "PipiAds",
                "base_url": "https://www.pipiads.com/",
                "search_url": "https://www.pipiads.com/search?keyword={keyword}",
                "enabled": True,
                "weight": 10
            }
        }
        
        # 反爬延时配置
        self.min_delay = 1
        self.max_delay = 3
        
    def _random_delay(self):
        """随机延时，避免被反爬"""
        delay = random.uniform(self.min_delay, self.max_delay)
        time.sleep(delay)
        
    def search_creatives(self, keyword: str, sources: Optional[List[str]] = None, limit: int = 20) -> List[Dict]:
        """
        搜索买量素材
        :param keyword: 搜索关键词，比如"传奇 买量"、"SLG 三国"
        :param sources: 指定搜索的数据源ID，默认搜索全部可用源
        :param limit: 返回结果数量限制
        :return: 素材列表
        """
        if not sources:
            sources = [sid for sid, cfg in self.sources.items() if cfg["enabled"]]
            
        results = []
        
        for source_id in sources:
            if source_id not in self.sources or not self.sources[source_id]["enabled"]:
                continue
                
            source_cfg = self.sources[source_id]
            try:
                logger.info(f"🔍 从 {source_cfg['name']} 搜索关键词: {keyword}")
                
                # 构造搜索URL
                search_url = source_cfg["search_url"].format(keyword=keyword)
                response = self.session.get(search_url, timeout=15)
                
                if response.status_code != 200:
                    logger.warning(f"{source_cfg['name']} 搜索失败，状态码: {response.status_code}")
                    continue
                    
                # 解析素材
                creatives = self._parse_creatives(source_id, response.text, keyword)
                logger.info(f"✅ 从 {source_cfg['name']} 获取到 {len(creatives)} 条素材")
                
                for creative in creatives:
                    creative["source"] = source_id
                    creative["source_name"] = source_cfg["name"]
                    results.append(creative)
                    
                # 随机延时
                self._random_delay()
                
                if len(results) >= limit:
                    break
                    
            except Exception as e:
                logger.error(f"{source_cfg['name']} 搜索异常: {str(e)}")
                continue
                
        # 去重并限制数量
        unique_results = []
        seen_urls = set()
        for item in results:
            if "preview_url" in item and item["preview_url"] not in seen_urls:
                seen_urls.add(item["preview_url"])
                unique_results.append(item)
            if len(unique_results) >= limit:
                break
                
        logger.info(f"🎉 搜索完成，共获取 {len(unique_results)} 条有效素材")
        return unique_results[:limit]
        
    def _parse_creatives(self, source_id: str, html_text: str, keyword: str) -> List[Dict]:
        """解析不同平台的素材数据"""
        soup = BeautifulSoup(html_text, "html.parser")
        creatives = []
        
        # 通用解析逻辑，适配大部分平台的素材卡片结构
        card_selectors = [
            "div[class*='card']",
            "div[class*='item']",
            "div[class*='creative']",
            "div[class*='video']",
            "div[class*='case']",
            "div[class*='material']"
        ]
        
        for selector in card_selectors:
            cards = soup.select(selector)
            if cards and len(cards) > 0:
                for card in cards[:10]:  # 每个平台最多取10条
                    try:
                        creative = self._parse_single_card(card, keyword)
                        if creative:
                            creatives.append(creative)
                    except Exception as e:
                        logger.debug(f"解析卡片失败: {str(e)}")
                        continue
                break
                
        return creatives
        
    def _parse_single_card(self, card, keyword: str) -> Optional[Dict]:
        """解析单个素材卡片"""
        creative = {
            "keyword": keyword,
            "title": "",
            "tags": [],
            "preview_url": "",
            "duration": 0,
            "thumbnail": ""
        }
        
        # 提取标题
        title_selectors = ["[class*='title']", "[class*='name']", "[class*='headline']", "h3", "h4"]
        for selector in title_selectors:
            elem = card.select_one(selector)
            if elem:
                creative["title"] = elem.get_text(strip=True)
                break
                
        # 提取标签
        tag_selectors = ["[class*='tag']", "[class*='label']", "[class*='category']", "[class*='type']"]
        for selector in tag_selectors:
            elems = card.select(selector)
            if elems:
                creative["tags"] = [tag.get_text(strip=True) for tag in elems if tag.get_text(strip=True)]
                break
                
        # 提取图片/视频
        img_elem = card.find("img")
        if img_elem and img_elem.get("src"):
            creative["thumbnail"] = img_elem["src"]
            
        video_elem = card.find("video") or card.find("source")
        if video_elem and video_elem.get("src"):
            creative["preview_url"] = video_elem["src"]
            
        # 至少要有标题或缩略图才算有效
        if not creative["title"] and not creative["thumbnail"]:
            return None
            
        return creative
        
    def get_source_list(self) -> List[Dict]:
        """获取可用数据源列表"""
        return [
            {
                "id": sid,
                "name": cfg["name"],
                "url": cfg["base_url"],
                "weight": cfg["weight"]
            }
            for sid, cfg in self.sources.items()
            if cfg["enabled"]
        ]

# 全局单例
data_collector = DataCollector()
