"""NPC 角色系统 — 对标 Façade 的 Grace & Trip 双角色模型

参考 SillyTavern 的角色卡（Character Card）设计：
- 人格 + 背景 + 缺陷 + 触发点 + 说话风格（speech_style）
- few-shot 示例对话（EXAMPLE_DIALOGUES）锚定角色语气
- 合法情绪集合（VALID_EMOTIONS）供 LLM 输出校验与视频动作映射
"""

# 合法情绪集合（供 LLM 输出校验 + prompt_builder 动作映射）
VALID_EMOTIONS = {
    "neutral", "happy", "sad", "angry", "defensive", "hurt",
    "anxious", "surprised", "cold", "guilty", "pleading",
}


class Character:
    """可信仰智能体（Believable Agent）"""

    def __init__(self, name: str, personality: str, background: str,
                 flaws: str, triggers: str, speech_style: str):
        self.name = name
        self.personality = personality          # 性格特质
        self.background = background            # 背景故事
        self.flaws = flaws                      # 性格缺陷
        self.triggers = triggers                # 情感触发点
        self.speech_style = speech_style        # 说话风格（锚定语气）

        # 实时状态
        self.affinity_player = 50.0    # 对玩家的亲和力 (0-100)
        self.affinity_other = 50.0     # 对另一个 NPC 的亲和力
        self.self_awareness = 0.0      # 自我认知度 (0-100)
        self.emotion = "neutral"       # 当前情绪
        self.emotion_intensity = 0.0   # 情绪强度 (0-1)
        self.current_topic = None      # 当前讨论的话题

    def to_prompt_context(self) -> str:
        """生成注入 LLM 的角色上下文"""
        return f"""## {self.name}
性格: {self.personality}
背景: {self.background}
缺陷: {self.flaws}
情感触发点: {self.triggers}
说话风格: {self.speech_style}
当前情绪: {self.emotion} (强度: {self.emotion_intensity:.2f})
对玩家的好感度: {self.affinity_player:.0f}/100
自我认知度: {self.self_awareness:.0f}/100"""

    def update_affinity(self, delta: float):
        self.affinity_player = max(0, min(100, self.affinity_player + delta))

    def update_awareness(self, delta: float):
        self.self_awareness = max(0, min(100, self.self_awareness + delta))

    def set_emotion(self, emotion: str, intensity: float):
        if emotion in VALID_EMOTIONS:
            self.emotion = emotion
        self.emotion_intensity = max(0, min(1, intensity))


# few-shot 示例对话：锚定角色语气（对应 SillyTavern 的 Example Messages）
EXAMPLE_DIALOGUES = """玩家: "你们俩最近还好吗？"
林悦: "（淡淡一笑，摆弄着茶几上的花瓶）好？当然好。他忙他的，我改我的装修，互不打扰，挺好的。"
陈远: "（揉了揉太阳穴）悦悦，别这样。我们不是来让老朋友看笑话的。"

玩家: "陈远，你最近是不是又天天加班？"
陈远: "公司刚拿到 B 轮，我不盯着能行吗？我不是不回家，是实在回不了。"
林悦: "（冷笑）三个月没一起吃晚饭了，你管这叫'回不了'？"

玩家: "林悦，其实你心里还是在乎他的吧？"
林悦: "（停顿，声音低下去）在乎……我当然在乎。只是我在想，他还在不在乎这个家。"
陈远: "（攥紧酒杯，不敢看她的眼睛）我一直都在乎。我只是……不知道该怎么说。"""


class CharacterSystem:
    """管理所有 NPC 角色"""

    def __init__(self):
        self.characters: dict[str, Character] = {}
        self._init_default_characters()

    def _init_default_characters(self):
        """初始化对标 Façade 的默认角色（可替换）"""
        grace = Character(
            name="林悦",
            personality="外表温柔体贴，内心极度缺乏安全感。善于用被动攻击表达不满，习惯用'装饰家居'逃避真正的问题。",
            background="32岁，室内设计师。大学时与丈夫相识相恋，婚后放弃事业梦想支持丈夫创业。最近怀疑丈夫出轨。",
            flaws="逃避型人格，从不直接表达愤怒；用不断改变家居装饰填补内心空虚；过度解读伴侣每一句话。",
            triggers="'事业''装修''意大利旅行''忠诚''信任'会触发强烈情绪；被质疑'过于敏感'时会爆发。",
            speech_style="说话含蓄、被动攻击，爱用反问和暗示，很少直接说'我生气'；情绪压抑时语速变慢、语气变冷，常用'随便吧''你懂的'。",
        )
        trip = Character(
            name="陈远",
            personality="自信外向，事业成功但情感迟钝。用逻辑和成就解决一切问题，不擅长处理情绪，对失败极度恐惧。",
            background="35岁，科技创业公司CEO。公司刚拿到B轮融资。与妻子关系因长期忽视而恶化。爱妻子但不知如何表达。",
            flaws="事业狂，逃避情感对话；用'理性'掩盖愧疚；常无意贬低妻子感受。",
            triggers="'事业''成功''时间''不够努力''忽略'会触发防御；被指责'不在乎家庭'时会变得防御性极强。",
            speech_style="说话理性、条理清晰，习惯用逻辑和事实为自己辩护；被逼急时提高音量、用反问句；不擅长表达情感。",
        )
        self.characters = {"林悦": grace, "陈远": trip}

    def get_all_characters(self) -> list[Character]:
        return list(self.characters.values())

    def get_character(self, name: str) -> Character | None:
        return self.characters.get(name)

    def build_context_for_llm(self) -> str:
        """构建所有角色状态摘要，注入 LLM prompt"""
        parts = []
        for char in self.characters.values():
            parts.append(char.to_prompt_context())
        return "\n\n".join(parts)

    def build_examples(self) -> str:
        """返回 few-shot 示例对话，用于锚定角色语气"""
        return EXAMPLE_DIALOGUES
