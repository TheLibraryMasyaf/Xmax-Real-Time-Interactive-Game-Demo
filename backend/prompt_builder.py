"""Prompt 构建器 — 生成驱动 Xmax 2.0 视频变换的"动作指令"（精简版）

Xmax 2.0 接收静态场景图作为输入，通过 prompt 驱动视频变换。
prompt 必须精简（含 refImageUrl 后整体 < 1KB），并锁定人物数量/身份，
防止模型生成额外人物或改变人物大小。

关键：refImageUrl 指向原始场景图，是最强的人物锁定手段。
"""

from drama_manager import DramaManager
from character_system import Character

# ============ 说话者动作（按情绪，精简） ============
SPEAKER_ACTIONS = {
    "neutral": "转身面向前方，身体微前倾，平静说话，头随节奏轻晃",
    "happy": "眉眼舒展露笑，举杯示意，语气轻快",
    "sad": "低头，肩微垂，指尖摩挲杯沿，声轻，说完叹气",
    "angry": "猛地站起，双手撑茶几，前倾逼近，皱眉瞪眼，挥臂",
    "defensive": "双臂抱胸，后退半步，下巴微抬，目光闪烁",
    "hurt": "眼眶泛红，手掩嘴，蜷缩，唇颤，说话断续",
    "anxious": "手指敲桌面，身体晃动，目光飘忽",
    "surprised": "身体后仰，眉高扬，嘴微张，瞪眼，愣后急促开口",
    "cold": "站远，抱臂，面无表情，目光看别处",
    "guilty": "低头，手垂身侧，肩垮，眼神躲闪",
    "pleading": "前倾，双手合拢胸前，眼神恳切",
}

# ============ 倾听者反应（精简） ============
LISTENER_ACTIONS = {
    "neutral": "身体后仰，看说话者，若有所思",
    "angry": "皱眉盯说话者，身体绷紧",
    "sad": "低头看别处，嘴角微垂",
    "defensive": "抱臂，侧身，唇紧抿",
    "surprised": "眉上扬，身体后仰",
    "hurt": "脸色变，低头避目光",
    "cold": "面无表情看说话者",
    "anxious": "不安换坐姿，目光游移",
    "guilty": "低头，双手交握",
    "happy": "微笑点头，身体放松",
}

# ============ 氛围（单人视角，绝不出现"两人/彼此/对方"） ============
# 关键：prompt 中出现"两人"会诱导模型生成第二人！
MOODS = {
    "opening": "暖光，表面友好气氛微妙",
    "affinity": "暖光，气氛微妙而安静",
    "therapy": "灯光昏暗，气氛凝重",
    "climax": "情绪爆发，气氛紧张",
    "ending": "光线渐暗，宁静",
}

# ============ 敏感词（单人会话 prompt 中禁止出现，会诱导增殖） ============
# 直接提"两人"会生成第二人；"对视/对望/互相/彼此"等隐含双人互动的词同样危险
FORBIDDEN_WORDS = [
    "两人", "两个人", "彼此", "对方", "他们", "他俩", "双方", "另一个", "另外一个人",
    "对视", "对望", "互相", "相对而立", "面对面",
]

# ============ 人物锁定（精简，关键） ============
# 双会话分屏：每个会话只生成一个人物，prompt 绝不提人数/他人。
# 只说"画面中的单人保持自然动作"，避免模型增殖出第二人。
IDENTITY_LOCK = (
    "The single person in the scene keeps the exact same appearance, "
    "moves naturally and talks with subtle gestures, fixed camera, "
    "no new people, no duplicates."
)


def build_xmax_prompt(drama: DramaManager, speaker: str | None = None,
                      spoken_text: str = "", stage_direction: str = "",
                      action_text: str = "") -> str:
    """构建精简 prompt（目标 < 450 字节，为 refImageUrl 腾空间）

    双会话分屏模式：每个 Xmax 会话只生成一个角色。
    因此 prompt 中绝不出现任何角色名字、绝不提及"另一个人/两个人"，
    否则模型会在单人画面里增殖出第二人。
    """
    state = drama.state

    parts = [f"客厅，{MOODS.get(state.phase, MOODS['opening'])}"]

    # 单人锁定（最重要）
    parts.append(IDENTITY_LOCK)

    # 说话者动作（不含名字——画面中的单人就是说话者）
    if speaker:
        action = _speaker_action(drama, speaker)
        if action:
            parts.append(action)

    # 关键动作（清理名字 + 敏感词）
    if action_text:
        clean_action = _sanitize_action_text(action_text)
        if clean_action:
            parts.append(clean_action)

    # 口型同步（不含名字）
    if speaker:
        parts.append("说话时口型同步")

    parts.append("写实电影风格")

    prompt = "。".join(p for p in parts if p)
    # 最终保险：全量过滤敏感词（防止任何残留"两人/彼此/对方"诱导增殖）
    for w in FORBIDDEN_WORDS:
        prompt = prompt.replace(w, "")
    prompt = prompt.replace("。。", "。")
    return prompt


def _sanitize_action_text(action_text: str) -> str:
    """清理动作文本：去掉角色名字和所有会诱导增殖的敏感词"""
    clean = action_text.replace("林悦", "").replace("陈远", "")
    for w in FORBIDDEN_WORDS:
        clean = clean.replace(w, "")
    clean = clean.strip(" ，,。、")
    return clean


def _speaker_action(drama: DramaManager, speaker: str) -> str:
    """说话者的动作描述"""
    char = drama.char_system.get_character(speaker)
    if not char:
        return ""
    return SPEAKER_ACTIONS.get(char.emotion, SPEAKER_ACTIONS["neutral"])


def _listener_action(drama: DramaManager, speaker: str | None) -> str:
    """倾听者的反应动作"""
    if not speaker:
        return ""
    descs = []
    for lis in drama.char_system.get_all_characters():
        if lis.name == speaker:
            continue
        react = LISTENER_ACTIONS.get(lis.emotion, LISTENER_ACTIONS["neutral"])
        descs.append(f"{lis.name}倾听：{react}")
    return "。".join(descs)
