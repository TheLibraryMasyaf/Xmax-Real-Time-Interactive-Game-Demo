"""戏剧管理器 — 对标 Façade 的 Drama Manager / Beat Sequencer

核心职责:
1. 追踪叙事状态向量（张力、角色关系、已揭示信息）
2. 根据玩家输入动态规划下一"节拍"
3. 决定何时推进结局
"""

from dataclasses import dataclass, field
from character_system import CharacterSystem, Character
from config import DRAMA_BEATS_MAX


@dataclass
class NarrativeState:
    """叙事状态向量"""
    tension: float = 0.0              # 全局戏剧张力 (0-100)
    act: int = 1                      # 当前幕 (1-3, 对标三幕结构)
    beat_index: int = 0               # 当前节拍序号
    total_beats: int = 0              # 已用节拍总数
    revealed_secrets: list[str] = field(default_factory=list)  # 已揭示的秘密
    phase: str = "opening"            # opening / affinity / therapy / climax / ending
    ending_type: str | None = None    # reconciliation / separation / unresolved


class DramaManager:
    """AI 导演 — 实时编排叙事"""

    def __init__(self, char_system: CharacterSystem):
        self.char_system = char_system
        self.state = NarrativeState()
        self._beat_memory: list[str] = []  # 已使用的节拍描述

    def get_narrative_phase(self) -> str:
        """根据当前状态判断叙事阶段（阈值随 DRAMA_BEATS_MAX 缩放）"""
        beats = self.state.total_beats
        total = max(DRAMA_BEATS_MAX, 1)

        if beats == 0:
            return "opening"       # 开场：进门寒暄
        elif beats < round(total * 0.33):
            return "affinity"      # 亲和力阶段：试探立场
        elif beats < round(total * 0.66):
            return "therapy"       # 治疗阶段：深挖问题
        elif beats < round(total * 0.93):
            return "climax"        # 高潮：秘密揭露 / 选择立场
        else:
            return "ending"        # 结局

    def update_state(self, player_input: str, nlu_result: dict,
                     char_updates: dict[str, dict]):
        """根据玩家输入更新叙事状态"""
        # 更新角色状态
        for name, updates in char_updates.items():
            char = self.char_system.get_character(name)
            if char:
                if "affinity_delta" in updates:
                    char.update_affinity(updates["affinity_delta"])
                if "awareness_delta" in updates:
                    char.update_awareness(updates["awareness_delta"])
                if "emotion" in updates:
                    char.set_emotion(updates["emotion"], updates.get("intensity", 0.5))

        self.state.tension += nlu_result.get("tension_delta", 0.5)
        self.state.tension = max(0, min(100, self.state.tension))

        self.state.total_beats += 1
        self.state.phase = self.get_narrative_phase()

        if nlu_result.get("secret_revealed"):
            self.state.revealed_secrets.append(nlu_result["secret_revealed"])

        if self.state.phase == "ending" and self.state.ending_type is None:
            self.state.ending_type = self._determine_ending()

    def _determine_ending(self) -> str:
        """根据角色状态决定结局类型"""
        grace = self.char_system.get_character("林悦")
        trip = self.char_system.get_character("陈远")

        if not grace or not trip:
            return "unresolved"

        total_awareness = grace.self_awareness + trip.self_awareness
        total_affinity = grace.affinity_player + trip.affinity_player

        if total_awareness > 140 and total_affinity > 100:
            return "reconciliation"   # 和解结局
        elif total_awareness < 60:
            return "unresolved"       # 无变化结局
        else:
            return "separation"       # 分手结局

    def get_director_instruction(self) -> str:
        """生成 AI 导演指令 — 告诉 LLM 当前节拍的目标"""
        phase_instructions = {
            "opening": "这是开场阶段。你刚按响门铃，陈远开门迎接你进屋。气氛表面友好但暗藏尴尬。林悦在客厅里，正在假装整理装饰品。自然地展开寒暄，但让玩家能隐约感受到两人之间的紧张。",
            "affinity": "亲和力阶段。通过对话中的微妙选边站队——比如你对装修的看法、对创业的理解——来试探玩家偏向谁。你可以在对话中不经意的透露出两人的矛盾点。不要直接问'你站谁'，而是通过具体事件来展现分歧。",
            "therapy": "治疗阶段。对话逐渐深入。林悦开始透露出她对婚姻的不满，陈远则试图为自己辩护。你需要引导玩家介入——他们会支持谁？会追问什么？这个阶段要开始暴露角色的深层缺陷。",
            "climax": "高潮阶段。根据之前的对话累积，真相开始浮出——可能是关于忠诚、关于忽略、关于婚姻的核心问题。角色情绪达到顶点，需要玩家做出关键表态。至少一个角色会直接向玩家求助或质问玩家。",
            "ending": f"结局阶段。当前结局类型: {self.state.ending_type}。根据角色状态推进最终结局。如果是 reconciliation，两人开始真正倾听对方；如果是 separation，一人决定离开；如果是 unresolved，两人陷入沉默，玩家被礼貌请离。",
        }
        return phase_instructions.get(self.state.phase, phase_instructions["opening"])

    def to_state_dict(self) -> dict:
        """导出叙事状态为字典（用于前端展示）"""
        chars = {}
        for char in self.char_system.get_all_characters():
            chars[char.name] = {
                "emotion": char.emotion,
                "intensity": char.emotion_intensity,
                "affinity": char.affinity_player,
                "awareness": char.self_awareness,
            }
        return {
            "phase": self.state.phase,
            "tension": self.state.tension,
            "act": self.state.act,
            "beat": self.state.total_beats,
            "ending_type": self.state.ending_type,
            "revealed_secrets": self.state.revealed_secrets,
            "characters": chars,
        }
