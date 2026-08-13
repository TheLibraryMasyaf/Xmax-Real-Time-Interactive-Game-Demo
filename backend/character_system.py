"""NPC 角色系统 — 对标 Façade 的 Grace & Trip 双角色模型"""


class Character:
    """可信仰智能体（Believable Agent）"""

    def __init__(self, name: str, personality: str, background: str,
                 flaws: str, triggers: str):
        self.name = name
        self.personality = personality          # 性格特质
        self.background = background            # 背景故事
        self.flaws = flaws                      # 性格缺陷
        self.triggers = triggers                # 情感触发点

        # 实时状态
        self.affinity_player = 50.0    # 对玩家的亲和力 (0-100)
        self.affinity_other = 50.0     # 对另一个 NPC 的亲和力
        self.self_awareness = 0.0      # 自我认知度 (0-100)
        self.emotion = "neutral"       # 当前情绪: neutral, happy, sad, angry, anxious, surprised
        self.emotion_intensity = 0.0   # 情绪强度 (0-1)
        self.current_topic = None      # 当前讨论的话题

    def to_prompt_context(self) -> str:
        """生成注入 LLM 的角色上下文"""
        return f"""## {self.name}
性格: {self.personality}
背景: {self.background}
缺陷: {self.flaws}
情感触发点: {self.triggers}
当前情绪: {self.emotion} (强度: {self.emotion_intensity:.2f})
对玩家的好感度: {self.affinity_player:.0f}/100
自我认知度: {self.self_awareness:.0f}/100"""

    def update_affinity(self, delta: float):
        self.affinity_player = max(0, min(100, self.affinity_player + delta))

    def update_awareness(self, delta: float):
        self.self_awareness = max(0, min(100, self.self_awareness + delta))

    def set_emotion(self, emotion: str, intensity: float):
        self.emotion = emotion
        self.emotion_intensity = max(0, min(1, intensity))


class CharacterSystem:
    """管理所有 NPC 角色"""

    def __init__(self):
        self.characters: dict[str, Character] = {}
        self._init_default_characters()

    def _init_default_characters(self):
        """初始化对标 Façade 的默认角色（可替换）"""
        grace = Character(
            name="林悦",
            personality="外表温柔体贴，内心极度缺乏安全感。她善于用被动攻击表达不满，习惯用'装饰家居'来逃避真正的问题。",
            background="32岁，室内设计师。大学时与丈夫相识相恋，婚后放弃了自己的事业梦想支持丈夫创业。最近发现丈夫可能出轨。",
            flaws="逃避型人格，从不直接表达愤怒；通过不断改变家居装饰来填补内心的空虚；过度解读伴侣的每一句话。",
            triggers="'事业'、'装修'、'意大利旅行'、'忠诚'、'信任'——这些话题会触发她强烈的情感反应。当被质疑'过于敏感'时会爆发。",
        )
        trip = Character(
            name="陈远",
            personality="自信外向，事业成功但情感迟钝。他试图用逻辑和成就解决一切问题，不擅长处理情绪。内心深处对自己的失败感到羞耻。",
            background="35岁，科技创业公司CEO。公司刚拿到B轮融资，正处于事业上升期。与妻子的关系因长期忽视而恶化。他爱妻子但不知如何表达。",
            flaws="事业狂，逃避情感对话；用'理性'掩盖内心的愧疚；经常无意中贬低妻子的感受；对'失败'极度恐惧。",
            triggers="'事业'、'成功'、'时间'、'不够努力'、'忽略'——当被指责'不在乎家庭'时会变得防御性极强。",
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
