from typing import Dict, List, Optional
from loguru import logger

class PromptService:
    """提示词工程服务，生成各种场景下的工业级提示词
    由付费媒体创意策略师Agent优化，专注游戏行业买量场景
    覆盖SLG/仙侠/传奇/消除/休闲等主流游戏品类
    """
    
    # 风格库模板，按游戏品类三级分类
    # 一级品类 → 二级子品类 → 三级题材 → 元素类型
    STYLE_TEMPLATES = {
        # ================== 【一级品类】RPG 角色扮演 ==================
        ## 【二级子品类】MMORPG 大型多人在线
        ### 【三级题材】仙侠
        "game_mmorpg_xianxia_swordman": {
            "name": "MMORPG-仙侠-男剑客",
            "positive": "Chinese xianxia style, handsome young swordsman, flowing white robes, holding a glowing blue sword, floating pose, ethereal aura, long hair blowing in wind, isometric view, isolated on black background, 3D render, high detail, for game ad",
            "negative": "modern clothes, glasses, ugly, fat, short, blurry, low quality, western style",
            "category": "game",
            "genere_l1": "rpg",
            "genere_l2": "mmorpg",
            "genere_l3": "xianxia",
            "element_type": "character",
            "ctr_boost_tags": ["flowing clothes", "glowing effects", "ethereal aura"]
        }
    }

    # VLM分析提示词模板
    VLM_PROMPTS = {
        "marketing_segment_classification": """
        你是专业的买量视频分析师，请分析这张视频帧属于哪个营销阶段：
        1. Hook阶段（开头0-3秒）：包含强烈视觉冲击、危机场景、高反差对比、爆炸、城墙倒塌等吸引注意力的内容
        2. Gameplay阶段（中间主体）：包含玩法展示、手势指引、划线选择、数值翻倍、角色移动等游戏玩法内容
        3. CTA阶段（结尾落版）：包含失败弹窗、重试按钮、游戏LOGO、下载引导等转化引导内容
        
        请只返回JSON格式：
        {"type": "hook/gameplay/cta", "confidence": 0.0-1.0, "semantic_type": "描述具体内容，比如Castle_Under_Attack"}
        """,
        
        "element_classification": """
        请识别这张图片中的主要游戏元素，判断属于以下哪类：
        - 角色：玩家控制的角色、小兵、NPC等
        - 建筑：城堡、大门、城墙、房屋等
        - UI：按钮、数字、弹窗、提示文字等
        - 特效：爆炸、光效、烟雾等
        - 背景：天空、地面、山脉等
        
        返回JSON格式：
        {"element_type": "角色/建筑/UI/特效/背景", "description": "元素详细描述", "confidence": 0.0-1.0}
        """
    }
    
    @classmethod
    def generate_inpaint_prompt(cls, element_description: str, style_name: str) -> Dict:
        """生成局部重绘提示词"""
        if style_name not in cls.STYLE_TEMPLATES:
            logger.warning(f"未找到风格模板: {style_name}，使用默认风格")
            style = cls.STYLE_TEMPLATES["game_mmorpg_xianxia_swordman"]
        else:
            style = cls.STYLE_TEMPLATES[style_name]
        
        prompt = f"{style['positive']}, {element_description}"
        return {
            "prompt": prompt,
            "negative_prompt": style["negative"]
        }
    
    @classmethod
    def generate_style_prompt(cls, base_content: str, style_name: str, 
                            controlnet_enabled: bool = True) -> Dict:
        """生成风格化提示词"""
        if style_name not in cls.STYLE_TEMPLATES:
            style = cls.STYLE_TEMPLATES["game_mmorpg_xianxia_swordman"]
        else:
            style = cls.STYLE_TEMPLATES[style_name]
        
        # ControlNet模式下强调轮廓保持
        control_suffix = " strictly follow the edge contour, maintain the original shape and perspective" if controlnet_enabled else ""
        
        prompt = f"{style['positive']}, {base_content}{control_suffix}"
        
        return {
            "prompt": prompt,
            "negative_prompt": style["negative"],
            "style_config": style
        }
    
    @classmethod
    def get_vlm_prompt(cls, prompt_name: str, **kwargs) -> str:
        """获取VLM分析提示词"""
        if prompt_name not in cls.VLM_PROMPTS:
            raise ValueError(f"未知的VLM提示词: {prompt_name}")
        
        prompt = cls.VLM_PROMPTS[prompt_name]
        # 替换参数
        for key, value in kwargs.items():
            prompt = prompt.replace(f"{{{key}}}", str(value))
        
        return prompt
    
    @classmethod
    def add_custom_style(cls, style_name: str, positive_prompt: str, 
                        negative_prompt: str, category: str = "general") -> None:
        """添加自定义风格模板"""
        cls.STYLE_TEMPLATES[style_name] = {
            "name": style_name,
            "positive": positive_prompt,
            "negative": negative_prompt,
            "category": category
        }
        logger.info(f"已添加自定义风格: {style_name}")
    
    @classmethod
    def list_available_styles(cls, category: Optional[str] = None, 
                            sub_category: Optional[str] = None,
                            element_type: Optional[str] = None) -> List[Dict]:
        """列出可用风格，支持多维度筛选"""
        styles = []
        for key, style in cls.STYLE_TEMPLATES.items():
            if category and style.get("category") != category:
                continue
            if sub_category and style.get("sub_category") != sub_category:
                continue
            if element_type and style.get("element_type") != element_type:
                continue
            
            styles.append({
                "id": key,
                "name": style["name"],
                "category": style.get("category"),
                "sub_category": style.get("sub_category"),
                "element_type": style.get("element_type"),
                "description": style["positive"][:100] + "...",
                "ctr_boost_tags": style.get("ctr_boost_tags", [])
            })
        return styles
    
    @classmethod
    def get_styles_by_industry(cls, industry: str) -> List[Dict]:
        """按行业获取风格模板
        industry可选值: game/ecommerce/app/style
        """
        return cls.list_available_styles(category=industry)
    
    @classmethod
    def generate_ab_test_variants(cls, base_prompt: str, num_variants: int = 3) -> List[str]:
        """生成A/B测试用的提示词变体，提升素材测试效率
        自动调整语气、强调点、CTR优化标签组合
        """
        ctr_tags = [
            ["high contrast", "bold colors"],
            ["sharp focus", "vivid details"],
            ["cinematic lighting", "dramatic shadows"],
            ["bright colors", "high saturation"],
            ["soft glow", "premium look"]
        ]
        
        variants = []
        for i in range(min(num_variants, len(ctr_tags))):
            tags = " ".join(ctr_tags[i])
            variant = f"{base_prompt}, {tags}"
            variants.append(variant)
        
        return variants
    
    @classmethod
    def optimize_for_platform(cls, prompt: str, platform: str = "douyin") -> str:
        """针对不同投放平台优化提示词"""
        platform_optimizations = {
            "douyin": "high contrast, bright colors, dynamic composition, eye-catching first frame, suitable for short video ad",
            "kuaishou": "down-to-earth style, realistic, strong emotional appeal, clear benefits",
            "tencent": "elegant design, clear information, no excessive exaggeration, compliant with advertising regulations",
            "xiaohongshu": "aesthetic, life-like, soft lighting, natural looking, suitable for content marketing"
        }
        
        if platform in platform_optimizations:
            return f"{prompt}, {platform_optimizations[platform]}"
        return prompt
    
    @classmethod
    def get_high_ctr_prompt(cls, base_content: str, style_name: str, 
                          platform: str = "douyin", enable_ab: bool = False) -> Dict:
        """一键生成高CTR提示词（投放优化专用）
        自动加入平台优化、CTR提升标签，支持A/B变体生成
        """
        base_result = cls.generate_style_prompt(base_content, style_name)
        
        # 平台优化
        optimized_prompt = cls.optimize_for_platform(base_result["prompt"], platform)
        base_result["prompt"] = optimized_prompt
        
        # 生成A/B测试变体
        if enable_ab:
            base_result["ab_variants"] = cls.generate_ab_test_variants(optimized_prompt)
        
        return base_result

# 全局单例
prompt_service = PromptService()
