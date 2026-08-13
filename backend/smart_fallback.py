"""智能 Fallback 对话引擎 — 无 LLM 时的本地对话生成

核心思路: 基于关键词匹配+叙事阶段的状态机驱动对话,
让 fallback 模式下的游戏体验依然合理且具有戏剧性。
"""

import random
import re
from drama_manager import DramaManager
from character_system import CharacterSystem


class SmartFallback:
    """智能 fallback 对话生成器"""

    # ---- 关键词 -> (说话者, 回应台词, 好感变化, 自我认知变化, 情绪) ----
    KEYWORD_RESPONSES = {
        "好久不见|最近怎么样|过得如何|还好吗": [
            ("陈远", "是啊，好久不见！最近公司拿到了B轮，忙得团团转。不过悦悦觉得我太投入工作了……", 1, 0, "neutral"),
            ("林悦", "唉，还好吧。（瞥了陈远一眼）他整天不在家，我一个人也挺清净的。", -1, 2, "cold"),
        ],
        "装修|家居|房子|布置|好看|装饰|设计": [
            ("林悦", "你也觉得好看对吗？这是我花了三个月重新设计的。有人觉得我'只是在打发时间'呢。（意味深长地看着陈远）", 2, 3, "defensive"),
            ("陈远", "（叹气）悦悦每隔几个月就要重新装修一次。我说过，你不需要用这些来证明什么。但她不听。", -2, 0, "neutral"),
        ],
        "喝什么|酒|饮料|喝水|茶|咖啡": [
            ("陈远", "来来来，我开了一瓶意大利的Barolo，去年我们去托斯卡纳的时候带回来的。算是'投资品味'——悦悦是这么讽刺我的。", 2, 0, "neutral"),
            ("林悦", "他买了一柜子的意大利酒，说是'投资'。（冷笑）我只看到一个用花钱来填补空虚的男人。", -1, 1, "cold"),
        ],
        "事业|工作|公司|创业|CEO|忙": [
            ("陈远", "你知道创业有多难。我每天工作十六个小时，不是因为我喜欢，是因为如果不这样，公司就撑不下去。", 0, 0, "defensive"),
            ("林悦", "工作工作工作，他眼里只有工作。（声音突然提高）你知道他上次和我单独吃晚餐是什么时候吗？三个月前！", -2, 5, "angry"),
        ],
        "出轨|外遇|背叛|别人|第三者": [
            ("林悦", "（眼眶突然泛红）你问他……问他上个季度去深圳出差那一个月，到底发生了什么。", 0, 10, "hurt"),
            ("陈远", "（表情瞬间僵硬）那不是你想的那样。我什么都没做。为什么你总是不相信我？", -3, 0, "defensive"),
        ],
        "对不起|抱歉|我的错|理解": [
            ("林悦", "（停顿了一下，表情稍微缓和）有时候……我只是想被听见。不是被解决问题，是被听见。", 3, 5, "sad"),
            ("陈远", "（深吸一口气）我承认我不是一个擅长表达的人。但我真的在努力。", 3, 8, "guilty"),
        ],
        "离婚|分开|分手|过不下去": [
            ("林悦", "（震惊地睁大眼睛）你……你觉得我们该离婚？（转向陈远，声音颤抖）你听到了吗？连我们的朋友都这么觉得。", -5, 8, "surprised"),
            ("陈远", "（双手撑在吧台上，低着头）我从来没想过这个词会出现在今晚的对话里。", -5, 5, "sad"),
        ],
        "爱|感情|在乎|在意|关心": [
            ("林悦", "（眼眶湿润）我当然在乎……你以为我为什么还在这个家里？只是有时候我在想，他还在乎吗？", 2, 5, "sad"),
            ("陈远", "（诚恳地直视玩家）我爱她。我一直爱她。只是……我不知道怎么让她感受到这一点。", 2, 8, "guilty"),
        ],
        "意大利|旅行|托斯卡纳|度假": [
            ("陈远", "那次旅行是我安排的，我想让她开心。但她全程都在看手机，看我有没有收到工作消息。她说我根本没法真正'放假'。", -1, 2, "defensive"),
            ("林悦", "一个连度假都要带着笔记本电脑的人，你告诉我那叫'为我安排的旅行'？（讽刺地笑）", -2, 3, "angry"),
        ],
        "朋友|大学|以前|回忆|过去": [
            ("林悦", "大学时候他多浪漫啊，会在宿舍楼下拿着吉他唱歌。现在的他，只会给我看KPI报表。", 1, 3, "sad"),
            ("陈远", "（苦笑）人总要长大的。我只是希望给她更好的生活。但可能我搞错了'更好'的意思。", 1, 5, "guilty"),
        ],
    }

    GREETING_PATTERNS = re.compile(r"你好|嗨|嘿|hi|hello|晚上好|好久不见|来了")

    @classmethod
    def generate(cls, player_input: str, drama: DramaManager) -> dict:
        """根据玩家输入和当前游戏状态生成回应"""
        inp = player_input.strip().lower() if player_input else ""

        # 1. 尝试关键词匹配
        for pattern, responses in cls.KEYWORD_RESPONSES.items():
            if re.search(pattern, inp):
                resp = random.choice(responses)
                return cls._build_response(resp, drama)

        # 2. 问候匹配
        if cls.GREETING_PATTERNS.search(inp):
            return cls._greeting_response(drama)

        # 3. 根据叙事阶段的上下文回应
        return cls._phase_aware_response(inp, drama)

    @classmethod
    def _build_response(cls, resp: tuple, drama: DramaManager) -> dict:
        """从匹配结果构建完整的响应字典"""
        speaker, line, affinity_delta, awareness_delta, emotion = resp
        dialogue = {"林悦": None, "陈远": None}
        dialogue[speaker] = line

        other = "陈远" if speaker == "林悦" else "林悦"

        return {
            "dialogue": dialogue,
            "stage_direction": cls._get_stage_direction(speaker, emotion),
            "game_state_update": {
                "affinity_changes": {speaker: affinity_delta, other: 0},
                "awareness_changes": {speaker: awareness_delta, other: max(0, awareness_delta // 3)},
                "tension_delta": abs(affinity_delta) * 0.3 + awareness_delta * 0.2,
                "secret_revealed": (
                    "陈远在深圳出差期间可能与别人有暧昧" if "深圳" in line and awareness_delta >= 8
                    else None
                ),
            },
            "narrative_note": f"[fallback·关键词匹配] {speaker}: {emotion}",
        }

    @classmethod
    def _greeting_response(cls, drama: DramaManager) -> dict:
        """生成问候回应"""
        phase = drama.state.phase
        if phase == "opening":
            return {
                "dialogue": {"林悦": None, "陈远": "嘿！快进来！路上堵吗？"},
                "stage_direction": "陈远热情地招呼客人进屋",
                "game_state_update": {
                    "affinity_changes": {"林悦": 0, "陈远": 2},
                    "awareness_changes": {"林悦": 0, "陈远": 0},
                    "tension_delta": 0.5,
                    "secret_revealed": None,
                },
                "narrative_note": "[fallback] 开场问候",
            }
        else:
            return cls._phase_aware_response("你好", drama)

    @classmethod
    def _phase_aware_response(cls, player_input: str, drama: DramaManager) -> dict:
        """根据叙事阶段生成上下文明智的回应"""
        phase = drama.state.phase
        tension = drama.state.tension
        grace = drama.char_system.get_character("林悦")
        trip = drama.char_system.get_character("陈远")

        # 选择一个主导说话者
        if phase in ("opening", "affinity"):
            speaker = random.choice(["林悦", "陈远"])
        elif phase == "therapy":
            speaker = "林悦" if (grace and trip and grace.self_awareness < trip.self_awareness) else "陈远"
        elif phase == "climax":
            speaker = random.choice(["林悦", "陈远"])
        else:  # ending
            speaker = "林悦" if tension > 70 else "陈远"

        other = "陈远" if speaker == "林悦" else "林悦"

        # 按阶段选择台词
        lines = cls._get_phase_lines(phase, speaker, tension)

        dialogue = {"林悦": None, "陈远": None}
        dialogue[speaker] = lines

        aff_d = max(-3, min(3, random.randint(-2, 2)))
        aw_d = random.randint(1, 6) if phase in ("therapy", "climax") else random.randint(0, 3)

        return {
            "dialogue": dialogue,
            "stage_direction": cls._get_stage_direction(speaker, "neutral"),
            "game_state_update": {
                "affinity_changes": {speaker: aff_d, other: 0},
                "awareness_changes": {speaker: aw_d, other: max(0, aw_d - 2)},
                "tension_delta": 0.5 + (abs(aff_d) * 0.2),
                "secret_revealed": None,
            },
            "narrative_note": f"[fallback·阶段感知] {phase} → {speaker}",
        }

    @classmethod
    def _get_phase_lines(cls, phase: str, speaker: str, tension: float) -> str:
        """获取特定阶段的角色台词"""
        if speaker == "林悦":
            phase_lines = {
                "opening": [
                    "（没有转身，继续摆弄花瓶）来了啊。随便坐吧。",
                    "这套沙发是他选的——唯一一件不是我决定的东西。（淡淡地笑了笑）",
                ],
                "affinity": [
                    "你知道吗，有时候我在想，如果当初没有放弃那份设计总监的offer，我现在会是什么样子？",
                    "他总说我太敏感。可是你告诉我，当你丈夫连续三个月不在家吃晚饭，你还能不敏感吗？",
                ],
                "therapy": [
                    "（低头搅动杯中的酒）我以为爱一个人就是无条件地支持他。但我现在不知道，我的支持是不是把我自己弄丢了。",
                    "你知道最可悲的是什么吗？我不是在和一个男人吵架，我是在和他的日程表吵架。他的日程表永远赢。",
                ],
                "climax": [
                    "（突然站起来，声音失控）你有没有想过，也许不是我不够理解你，而是你根本不需要我的理解？你只需要一个不会打扰你的人！",
                    "（眼泪终于滑落）我查了你的手机，陈远。深圳那个叫Kelly的客户——她不只是客户，对吗？",
                ],
                "ending": [
                    "（沉默了很长时间）也许……也许我们都需要停下来，想清楚自己到底要什么。",
                ],
            }
        else:  # 陈远
            phase_lines = {
                "opening": [
                    "进来进来！刚开了瓶酒，你一定会喜欢的。悦悦最近在……呃，重新装修，你懂的。",
                ],
                "affinity": [
                    "我拼了命地工作，不是因为我不在乎这个家。恰恰相反——我是为了让她有更好的生活。但她好像觉得我在逃避什么。",
                    "创业就像是在走钢丝。你不能停下来看风景，一不小心就掉下去了。我承认，我有时候忘了身边的人也在钢丝上。",
                ],
                "therapy": [
                    "（揉了揉太阳穴）我爸以前就是这样——工作到深夜，从不回家吃晚饭。我发誓我不会变成他那样。然后我一看日历，我已经三个月没陪悦悦吃过晚饭了。",
                    "有时候半夜回到家，看着她熟睡的样子，我会想——如果有一天她不再等我了，我会怎样？然后第二天，我照常七点出门。",
                ],
                "climax": [
                    "（一拳砸在吧台上）够了！你以为我不想做一个好丈夫吗？你以为我喜欢每天晚上看着天花板想'我今天又辜负了她'吗？",
                    "（声音沙哑）深圳……那是我这辈子犯的最大的错误。但我没有出轨。我只是……需要有人听我说话。而她只是我的客户。",
                ],
                "ending": [
                    "（长叹一口气）也许你说得对。也许我不应该用'忙'来掩盖所有的问题。",
                ],
            }

        lines = phase_lines.get(phase, phase_lines["affinity"])
        return random.choice(lines)

    @classmethod
    def _get_stage_direction(cls, speaker: str, emotion: str) -> str:
        """生成舞台指导"""
        emotion_dirs = {
            "neutral": f"{speaker}一边说一边自然地做着手势",
            "angry": f"{speaker}的语气变得尖锐，用手势强调每一句话",
            "sad": f"{speaker}声音低沉，时不时停顿下来整理情绪",
            "defensive": f"{speaker}双臂交叉在胸前，表情紧绷",
            "cold": f"{speaker}语气冷淡，刻意与对方保持距离",
            "hurt": f"{speaker}眼眶泛红，说话时声音微微颤抖",
            "surprised": f"{speaker}瞪大眼睛，显然被这番话震惊了",
            "guilty": f"{speaker}不敢直视对方的眼睛，低头看着手中的酒杯",
            "happy": f"{speaker}脸上露出久违的笑容",
            "anxious": f"{speaker}手指不安地敲着桌面，目光飘忽不定",
        }
        return emotion_dirs.get(emotion, emotion_dirs["neutral"])
