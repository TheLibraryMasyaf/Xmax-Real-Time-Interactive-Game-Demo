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

# ============ 氛围（单屏：两人同框） ============
MOODS = {
    "opening": "暖光，表面友好气氛微妙",
    "affinity": "暖光，气氛微妙而安静",
    "therapy": "灯光昏暗，气氛凝重",
    "climax": "情绪爆发，气氛紧张",
    "ending": "光线渐暗，宁静",
}

# ============ 人物锁定（单屏双人） ============
# 单屏单会话：林悦（左）与陈远（右）同在一个画面，所有对话与动作都发生在此画面。
IDENTITY_LOCK = (
    "画面中的林悦和陈远保持原有外貌与站位，自然动作与交谈，镜头固定，"
    "不新增人物，不复制人物"
)


def build_xmax_prompt(drama: DramaManager, speaker: str | None = None,
                      spoken_text: str = "", stage_direction: str = "",
                      action_text: str = "") -> str:
    """构建单屏 prompt（目标精简，为 refImageUrl 腾空间）

    单屏单会话：林悦、陈远同框，prompt 明确两人身份与站位，
    驱动说话者动作 + 倾听者反应，锁定人物防止增殖。
    """
    state = drama.state

    parts = [f"客厅，{MOODS.get(state.phase, MOODS['opening'])}"]

    # 双人锁定（最重要）
    parts.append(IDENTITY_LOCK)

    # 说话者动作（含名字）
    if speaker:
        action = _speaker_action(drama, speaker)
        if action:
            parts.append(f"{speaker}：{action}")

    # 倾听者反应（含名字）
    if speaker:
        listener = _listener_action(drama, speaker)
        if listener:
            parts.append(listener)

    # 关键动作（保留角色名字，清理多余标点）
    if action_text:
        clean_action = _clean_action_text(action_text)
        if clean_action:
            parts.append(clean_action)

    # 口型同步
    if speaker:
        parts.append("说话时口型同步")

    parts.append("写实电影风格")

    prompt = "。".join(p for p in parts if p)
    prompt = prompt.replace("。。", "。")
    return prompt


def _clean_action_text(action_text: str) -> str:
    """清理动作文本：去掉首尾多余标点，保留角色名字"""
    return action_text.strip(" ，,。、")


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
