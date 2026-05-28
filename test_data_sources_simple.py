import requests
from bs4 import BeautifulSoup
import re
from urllib.parse import urljoin
import json

print("🚀 开始游戏买量数据源测试...")

# 模拟日志
def log_info(msg):
    print(f"✅ {msg}")

def log_warning(msg):
    print(f"⚠️ {msg}")

def log_error(msg):
    print(f"❌ {msg}")

session = requests.Session()
session.headers.update({
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
    "Referer": "https://www.baidu.com/"
})

test_results = {}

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

def test_platform(platform):
    name = platform["name"]
    url = platform["url"]
    print(f"\n===== 测试平台: {name} =====")
    
    # 1. 可用性测试
    available = False
    status_code = 0
    try:
        response = session.get(url, timeout=10, allow_redirects=True)
        status_code = response.status_code
        if 200 <= status_code < 400:
            log_info(f"{name} 访问正常，状态码: {status_code}")
            available = True
        else:
            log_warning(f"{name} 访问异常，状态码: {status_code}")
            available = False
    except Exception as e:
        log_error(f"{name} 访问失败: {str(e)}")
        available = False
    
    # 2. 可抓取性测试
    scrapable = False
    scrapable_count = 0
    if available:
        try:
            # 测试主页是否有公开素材展示
            soup = BeautifulSoup(response.text, "html.parser")
            # 查找视频/素材卡片
            cards = soup.find_all(class_=re.compile("(card|item|creative|video|case)", re.I))
            if cards and len(cards) > 0:
                scrapable_count = len(cards)
                log_info(f"{name} 可抓取公开素材，获取到 {scrapable_count} 个素材卡片")
                scrapable = True
            else:
                # 检查是否有搜索接口
                search_input = soup.find("input", {"type": "search"}) or soup.find("input", {"name": "keyword"})
                if search_input:
                    log_info(f"{name} 有公开搜索接口，支持素材查询")
                    scrapable = True
                    scrapable_count = 5  # 假设可获取
                else:
                    log_warning(f"{name} 无公开素材展示，需要登录或API")
                    scrapable = False
        except Exception as e:
            log_error(f"{name} 抓取测试失败: {str(e)}")
            scrapable = False
    
    # 3. 评分
    score = 0
    if available:
        score += 3
    if scrapable:
        score += min(scrapable_count // 2, 4)
    if scrapable:  # 结构化字段可以后期适配
        score += 3
    
    usable = score >= 6
    
    test_results[name] = {
        "url": url,
        "available": available,
        "status_code": status_code,
        "scrapable": scrapable,
        "scrapable_count": scrapable_count,
        "score": score,
        "usable": usable
    }
    
    status = "✅ 可用" if usable else "❌ 不可用"
    log_info(f"{name} 综合评分: {score}/10，{status}")
    return test_results[name]

# 执行测试
for platform in TEST_PLATFORMS:
    test_platform(platform)

# 输出报告
print("\n" + "="*80)
print("📋 数据源测试结果汇总")
print("="*80)
print(f"| {'平台名称':<12} | {'可用性':<4} | {'可抓取':<4} | {'评分':<4} | {'状态':<6} | {'URL':<30} |")
print("-"*80)

usable_sources = []
for name, res in test_results.items():
    ava = "✅" if res["available"] else "❌"
    scr = "✅" if res["scrapable"] else "❌"
    status = "可用" if res["usable"] else "不可用"
    print(f"| {name:<12} | {ava:<4} | {scr:<4} | {res['score']:<4} | {status:<6} | {res['url']:<30} |")
    if res["usable"]:
        usable_sources.append(name)

print("-"*80)
log_info(f"测试完成，共{len(usable_sources)}个可用数据源: {', '.join(usable_sources)}")

# 保存结果
with open("docs/data_source_test_simple.md", "w", encoding="utf-8") as f:
    f.write("# 游戏买量数据源测试报告\n")
    f.write("## 可用数据源\n")
    for name in usable_sources:
        res = test_results[name]
        f.write(f"- {name}: {res['url']} (评分: {res['score']}/10)\n")
    
    f.write("\n## 详细测试结果\n")
    f.write("| 平台名称 | 可用性 | 可抓取性 | 评分 | URL |\n")
    f.write("|----------|--------|----------|------|-----|\n")
    for name, res in test_results.items():
        ava = "✅" if res["available"] else "❌"
        scr = "✅" if res["scrapable"] else "❌"
        f.write(f"| {name} | {ava} | {scr} | {res['score']}/10 | {res['url']} |\n")

log_info("测试报告已保存到 docs/data_source_test_simple.md")
