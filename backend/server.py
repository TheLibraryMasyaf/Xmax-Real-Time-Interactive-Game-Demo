"""Flask 后端主应用 — AI 游戏 Demo 服务器

提供:
- GET  /api/game/init          — 初始化游戏会话
- POST /api/game/interact      — 玩家输入 → LLM 对话生成 → 游戏状态更新
- GET  /api/game/state         — 获取当前游戏状态
- GET  /api/xmax/realtime-key  — 获取 Xmax 临时 API 密钥
- GET  /api/xmax/prompt        — 获取当前 Xmax 视频生成 prompt
"""

import os
import sys
import json
import uuid
import time
import random
import requests
from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS

from config import (
    XMAX_PERMANENT_API_KEY, XMAX_API_BASE,
    DEEPSEEK_API_KEY, DEEPSEEK_API_URL, DEEPSEEK_MODEL,
    HOST, PORT, DEBUG,
    MAX_DIALOGUE_HISTORY, SESSION_TTL_SECONDS,
)
from character_system import CharacterSystem, VALID_EMOTIONS
from drama_manager import DramaManager
from prompt_builder import build_xmax_prompt
from smart_fallback import SmartFallback
from xmax_client import create_temporary_api_key

app = Flask(__name__, static_folder="../frontend", static_url_path="")
CORS(app)

# 全局游戏会话存储
sessions: dict[str, dict] = {}


def _cleanup_sessions():
    """惰性清理：移除空闲超时的会话，避免内存无限增长"""
    now = time.time()
    expired = [
        sid for sid, s in sessions.items()
        if now - s.get("last_active", now) > SESSION_TTL_SECONDS
    ]
    for sid in expired:
        sessions.pop(sid, None)
    if expired:
        print(f"[CLEANUP] 清理 {len(expired)} 个过期会话")

# ============================================================
# 核心：DeepSeek LLM 对话生成
# ============================================================

def call_deepseek(messages: list[dict]) -> str:
    """调用 DeepSeek API 生成对话"""
    response = requests.post(
        DEEPSEEK_API_URL,
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {DEEPSEEK_API_KEY}",
        },
        json={
            "model": DEEPSEEK_MODEL,
            "messages": messages,
            "temperature": 0.8,
            "max_tokens": 1200,
        },
        timeout=30,
    )
    response.raise_for_status()
    return response.json()["choices"][0]["message"]["content"]


def build_system_prompt(char_system: CharacterSystem, drama: DramaManager) -> str:
    """构建 LLM 系统 prompt（参考 SillyTavern 结构化角色卡 + 作者注）"""
    director_instruction = drama.get_director_instruction()
    char_context = char_system.build_context_for_llm()
    examples = char_system.build_examples()
    secrets = drama.state.revealed_secrets
    secrets_text = "\n".join(f"- {s}" for s in secrets) if secrets else "（暂无）"

    return f"""[系统指令]
你是两款 NPC 角色的扮演引擎，同时担任推动剧情的导演。你只扮演林悦和陈远，绝不扮演玩家，绝不跳出角色解释剧情。

[人物卡]
{char_context}

[场景]
一对濒临婚姻破裂的夫妇——林悦（室内设计师）和陈远（科技创业CEO）——邀请玩家（两人的大学老友）到他们的公寓做客。

[示例对话]
学习下面角色各自的语气、措辞和潜台词风格（但不要照搬原文内容）：
{examples}

[当前剧情阶段]
{director_instruction}

[已揭晓的秘密]
{secrets_text}

[输出格式]
你必须以严格的 JSON 格式返回，不得包含任何其他内容：

```json
{{
  "dialogue": {{
    "林悦": "林悦本轮台词（若她说话）或 null",
    "陈远": "陈远本轮台词（若他说话）或 null"
  }},
  "emotions": {{
    "林悦": "本轮林悦的真实情绪（neutral/happy/sad/angry/defensive/hurt/anxious/surprised/cold/guilty/pleading 之一；未出场填 null）",
    "陈远": "本轮陈远的真实情绪（同上）"
  }},
  "stage_direction": "一句话舞台指导：说话者的表情、肢体、位置变化",
  "action_instructions": "可选。仅从这些动作里选：走向吧台、走回沙发、走到画面中央、坐下、起身、倒酒、转身。格式如 '陈远走向吧台倒酒' 或 '林悦坐回沙发' 或 null。",
  "game_state_update": {{
    "affinity_changes": {{
      "林悦": -5 到 5 之间的整数,
      "陈远": -5 到 5 之间的整数
    }},
    "awareness_changes": {{
      "林悦": 0 到 10 之间的整数,
      "陈远": 0 到 10 之间的整数
    }},
    "tension_delta": 0.5 到 3.0 之间的浮点数,
    "secret_revealed": "本轮揭晓的秘密内容，否则 null"
  }},
  "narrative_note": "内部叙事备注（不展示给玩家）"
}}
```

[规则（务必遵守）]
1. 永远保持人设：林悦被动攻击、用暗示和反问；陈远用逻辑和事实辩护、回避情感。
2. 每轮最多一个角色开口说话，另一个用表情/动作回应，交替发言。
3. 记住并延续之前的对话：不重复已经说过的事实，除非剧情需要强调。
4. 对话要有潜台词，不直接说教；玩家冒犯时按人设反应，而非跳出角色解释。
5. 根据本轮说话者的真实情绪填写 emotions，供视频模型生成对应的表情与动作。
6. 只输出 JSON，不要输出任何解释文字。"""


def call_llm(system_prompt: str, user_message: str, history: list[dict],
             drama_manager=None) -> dict:
    """调用 DeepSeek LLM 生成对话"""
    messages = [{"role": "system", "content": system_prompt}]

    # 添加对话历史
    for h in history[-MAX_DIALOGUE_HISTORY:]:
        messages.append({"role": h["role"], "content": h["content"]})

    messages.append({"role": "user", "content": user_message})

    try:
        content = call_deepseek(messages)
        return _parse_llm_response(content)
    except Exception as e:
        print(f"[WARN] DeepSeek 调用失败，使用 fallback: {e}")
        return _fallback_generate(messages, drama_manager)

def _fallback_generate(messages: list[dict], drama_manager=None) -> dict:
    """当 LLM 不可用时，使用 SmartFallback 生成对话"""
    # 获取最后一条用户消息
    player_input = ""
    for m in reversed(messages):
        if m["role"] == "user":
            player_input = m["content"]
            break

    if drama_manager:
        return SmartFallback.generate(player_input, drama_manager)

    # 没有 drama_manager 时回退到简单的随机模式
    return {
        "dialogue": {"林悦": "嗯……（若有所思地看着你）", "陈远": None},
        "stage_direction": "两人交换了一个意味深长的眼神",
        "game_state_update": {
            "affinity_changes": {"林悦": 0, "陈远": 0},
            "awareness_changes": {"林悦": 0, "陈远": 0},
            "tension_delta": 0.5,
            "secret_revealed": None,
        },
        "narrative_note": "[fallback] 无上下文模式",
    }


def _extract_json_object(text: str) -> str | None:
    """
    用括号平衡法提取最外层完整的 JSON 对象字符串。
    正确处理：嵌套对象、字符串内的 { } 、转义字符。
    示例: "前缀 {\"a\": {\"b\": 1}} 后缀" → '{"a": {"b": 1}}'
    """
    start = text.find('{')
    if start == -1:
        return None
    depth = 0
    in_string = False
    escape = False
    for i in range(start, len(text)):
        ch = text[i]
        if in_string:
            if escape:
                escape = False
            elif ch == '\\':
                escape = True
            elif ch == '"':
                in_string = False
        else:
            if ch == '"':
                in_string = True
            elif ch == '{':
                depth += 1
            elif ch == '}':
                depth -= 1
                if depth == 0:
                    return text[start:i + 1]
    return None


def _parse_llm_response(content: str) -> dict:
    """解析 LLM 返回的 JSON，处理 markdown 代码块、嵌套对象等多种格式"""
    import re

    candidates = []

    # 1. 直接尝试整体解析（如果返回的就是纯 JSON）
    stripped = content.strip()
    candidates.append(stripped)

    # 2. markdown 代码块 ```json ... ```
    code_block = re.search(r'```(?:json)?\s*([\s\S]*?)```', content)
    if code_block:
        candidates.append(code_block.group(1).strip())

    # 3. 括号平衡法提取最外层 JSON（处理嵌套结构）
    balanced = _extract_json_object(content)
    if balanced:
        candidates.append(balanced)

    # 4. 从第一个 { 到最后一个 }
    first_brace = content.find('{')
    last_brace = content.rfind('}')
    if first_brace >= 0 and last_brace > first_brace:
        candidates.append(content[first_brace:last_brace + 1])

    for cand in candidates:
        try:
            return json.loads(cand)
        except (json.JSONDecodeError, TypeError):
            continue

    raise ValueError(f"无法解析 LLM 响应: {content[:300]}")


def _clean_dialogue_text(text: str) -> str:
    """
    清洗台词：剥离括号内的动作/语气提示。
    如 "（转身，声音略带刻意）谢谢。" -> "谢谢。"
    如 "（终于转身，勉强挤出一丝微笑）谢谢……" -> "谢谢……"
    """
    import re
    if not text:
        return text
    cleaned = re.sub(r'[（(][^）)]*[）)]', '', text)
    # 去除开头多余的标点和空格
    cleaned = cleaned.strip(' ，。！？…-—')
    if not cleaned:
        # 若剥离后为空（整句都是动作提示），保留原文本
        cleaned = text
    return cleaned


def _dialogue_to_history_text(result: dict) -> str:
    """把一轮结果转成干净的历史文本（角色名: 台词 + 舞台指导），供 LLM 读取"""
    lines = []
    dialogue = result.get("dialogue", {}) or {}
    for name in ["林悦", "陈远"]:
        line = dialogue.get(name)
        if line:
            lines.append(f"{name}: {_clean_dialogue_text(line)}")
    sd = result.get("stage_direction")
    if sd:
        lines.append(f"[舞台指导] {sd}")
    return "\n".join(lines)


def _extract_speaker(dialogue: dict) -> str | None:
    """从对话结果中提取说话者"""
    for name in ["林悦", "陈远"]:
        if dialogue.get(name):
            return name
    return None


# ===== 动作指令三级兜底 =====
# 1. LLM 直接返回 action_instructions
# 2. 从 stage_direction 提取动作（"走向吧台"、"走回沙发"等）
# 3. 给说话者一个默认移动动作（保证每轮都有动作）
_MOVE_TARGET_KEYWORDS = {
    "吧台": "吧台位置",
    "倒酒": "吧台位置",
    "拿酒": "吧台位置",
    "开酒": "吧台位置",
    "沙发": "沙发",           # 具体左/右按角色分配
    "中央": "画面中央",
    "走近": "画面中央",
    "走向": "画面中央",
    "靠近": "画面中央",
    "走到": "画面中央",
    "回到": None,              # 回原位，按角色
    "返回": None,
    "原位": None,
    "离开": "画面中央",         # 走向门/离开（用画面中央兜底）
}
_DEFAULT_MOVE_TARGETS = ["画面中央", "吧台位置", "沙发"]  # 兜底轮换


def _resolve_action_instructions(llm_action, stage_direction: str,
                                 speaker: str | None, beat: int) -> str:
    """三级兜底生成动作指令，确保每一轮都有角色移动"""
    # 检查 LLM 返回的 action 是否包含明确的移动目标
    llm_text = str(llm_action).strip() if llm_action else ""

    # 如果 LLM 返回的 action 含明确移动目标，直接使用
    if llm_text:
        has_move = any(kw in llm_text for kw in
                       ["吧台", "倒酒", "拿酒", "开酒", "沙发", "走向", "走回",
                        "走到", "靠近", "走近", "中央", "回到", "返回", "原位", "站起", "起身"])
        if has_move:
            return llm_text

    if not speaker:
        return llm_text

    # 级别 2: 从舞台指导中提取动作
    if stage_direction:
        # 提取说话者对应的移动子句
        sd = stage_direction
        for keyword, target in _MOVE_TARGET_KEYWORDS.items():
            if keyword in sd and speaker in sd:
                if target == "沙发":
                    side = "左" if speaker == "林悦" else "右"
                    return f"{speaker}走回沙发{side}"
                if target is None:
                    return f"{speaker}回到原位"
                return f"{speaker}走向{target}"
        # 舞台指导提到角色名+移动动词
        for verb in ["站起", "起身", "站起来", "转身", "走向", "走到", "走回", "回到", "坐回", "坐下"]:
            if verb in sd and speaker in sd:
                if "沙发" in sd:
                    side = "左" if speaker == "林悦" else "右"
                    return f"{speaker}走回沙发{side}"
                return f"{speaker}走到画面中央"

    # 级别 3: 说话者默认动作（按节拍轮换目标，增加动感）
    targets = _DEFAULT_MOVE_TARGETS
    target = targets[beat % len(targets)]
    if target == "沙发":
        side = "左" if speaker == "林悦" else "右"
        return f"{speaker}走向沙发{side}"
    return f"{speaker}走向{target}"


def _build_response_payload(sess: dict, dialogue: dict, stage_direction: str,
                            result: dict, is_ending: bool = False) -> dict:
    """
    统一构建前端响应 payload：
    - 台词清洗（剥离括号动作）
    - 提取说话者（供前端气泡显示）
    - 生成包含动作指令的 Xmax prompt
    """
    drama = sess["drama"]

    # 清洗台词
    clean_dialogue = {}
    for name, line in dialogue.items():
        clean_dialogue[name] = _clean_dialogue_text(line) if line else None

    # 说话者
    speaker = _extract_speaker(clean_dialogue)
    spoken_text = clean_dialogue.get(speaker, "") if speaker else ""
    action_text = _resolve_action_instructions(
        llm_action=result.get("action_instructions"),
        stage_direction=stage_direction,
        speaker=speaker,
        beat=drama.state.total_beats,
    )

    return {
        "session_id": sess.get("session_id", ""),
        "dialogue": clean_dialogue,
        "stage_direction": stage_direction,
        "speaking_char": speaker,
        "action_instructions": action_text,
        "state": drama.to_state_dict(),
        "xmax_prompt": build_xmax_prompt(
            drama,
            speaker=speaker,
            spoken_text=spoken_text,
            stage_direction=stage_direction,
            action_text=action_text,
        ),
        "is_ending": is_ending,
        "narrative_note": result.get("narrative_note", ""),
    }


# ============================================================
# API 路由
# ============================================================

@app.route("/")
def serve_index():
    return send_from_directory(app.static_folder, "index.html")


@app.route("/api/game/init", methods=["GET"])
def game_init():
    """初始化新游戏会话"""
    _cleanup_sessions()
    session_id = str(uuid.uuid4())[:8]
    char_system = CharacterSystem()
    drama = DramaManager(char_system)

    sessions[session_id] = {
        "session_id": session_id,
        "char_system": char_system,
        "drama": drama,
        "history": [],
        "last_active": time.time(),
    }

    # 生成开场对话
    opening = _generate_opening(char_system, drama)

    # 添加到历史
    sessions[session_id]["history"].append({
        "role": "assistant",
        "content": _dialogue_to_history_text(opening),
    })

    return jsonify(_build_response_payload(
        sess=sessions[session_id],
        dialogue=opening["dialogue"],
        stage_direction=opening.get("stage_direction", ""),
        result=opening,
    ))


def _generate_opening(char_system: CharacterSystem, drama: DramaManager) -> dict:
    """生成开场对话（玩家按门铃后）"""
    return {
        "dialogue": {
            "林悦": None,
            "陈远": "（开门）哎呀！你可算来了！快进来快进来——（压低声音）呃，悦悦今天心情不太好，你懂的。",
        },
        "stage_direction": (
            "陈远打开公寓大门，面带微笑但眼神略显紧张。"
            "他做了一个夸张的欢迎手势，同时回头瞥了一眼客厅方向。"
            "林悦站在客厅中央，假装在调整花瓶，没有立刻转身。"
        ),
        "game_state_update": {
            "affinity_changes": {"林悦": 0, "陈远": 2},
            "awareness_changes": {"林悦": 0, "陈远": 0},
            "tension_delta": 1.0,
            "secret_revealed": None,
        },
        "narrative_note": "开场：陈远开门迎接。林悦刻意保持距离，暗示她的冷淡态度。",
    }


@app.route("/api/game/interact", methods=["POST"])
def game_interact():
    """玩家输入文本，返回 NPC 回应和游戏状态更新"""
    data = request.get_json()
    session_id = data.get("session_id", "")
    player_input = data.get("text", "").strip()

    if not session_id or session_id not in sessions:
        return jsonify({"error": "无效的会话 ID"}), 400

    if not player_input:
        return jsonify({"error": "请输入内容"}), 400

    return jsonify(_run_turn(sessions[session_id], player_input))


_SILENCE_INPUTS = [
    "[玩家没有回应，只是安静地喝着酒，环顾四周]",
    "[玩家沉默不语，似乎若有所思]",
    "[一阵短暂的沉默。玩家没有接话，只是观察着两人]",
]


def _run_turn(sess: dict, player_input: str) -> dict:
    """执行一轮对话：玩家输入 → LLM 生成 → 状态更新 → 历史记录，返回响应 payload"""
    sess["last_active"] = time.time()
    char_system = sess["char_system"]
    drama = sess["drama"]
    history = sess["history"]

    # 添加玩家消息到历史
    history.append({"role": "user", "content": player_input})

    # 构建系统 prompt
    system_prompt = build_system_prompt(char_system, drama)

    # 调用 LLM
    try:
        result = call_llm(system_prompt, player_input, history, drama_manager=drama)
    except Exception as e:
        result = _fallback_generate(history, drama_manager=drama)
        print(f"[WARN] LLM 调用失败，使用 fallback: {e}")

    # 更新游戏状态
    gsu = result.get("game_state_update", {})
    emotions = result.get("emotions", {}) or {}
    char_updates = {}
    affinity_changes = gsu.get("affinity_changes", {})
    awareness_changes = gsu.get("awareness_changes", {})

    for name in ["林悦", "陈远"]:
        char_updates[name] = {
            "affinity_delta": affinity_changes.get(name, 0),
            "awareness_delta": awareness_changes.get(name, 0),
        }
        # 应用本轮说话者的情绪，驱动视频模型的表情/动作
        emo = emotions.get(name)
        if emo in VALID_EMOTIONS:
            char_updates[name]["emotion"] = emo
            char_updates[name]["intensity"] = 0.7

    nlu_result = {
        "tension_delta": gsu.get("tension_delta", 0.5),
        "secret_revealed": gsu.get("secret_revealed"),
    }
    drama.update_state(player_input, nlu_result, char_updates)

    # 检查是否结局
    is_ending = drama.state.phase == "ending"

    # 添加 NPC 回复到历史
    history.append({
        "role": "assistant",
        "content": _dialogue_to_history_text(result),
    })

    return _build_response_payload(
        sess=sess,
        dialogue=result.get("dialogue", {}),
        stage_direction=result.get("stage_direction", ""),
        result=result,
        is_ending=is_ending,
    )


@app.route("/api/game/tick", methods=["POST"])
def game_tick():
    """玩家沉默时的剧情自主推进（对标 Façade 的"沉默也是输入"）"""
    data = request.get_json() or {}
    session_id = data.get("session_id", "")
    if not session_id or session_id not in sessions:
        return jsonify({"error": "无效的会话 ID"}), 400

    silence_input = random.choice(_SILENCE_INPUTS)
    return jsonify(_run_turn(sessions[session_id], silence_input))


@app.route("/api/game/state", methods=["GET"])
def game_state():
    """获取当前游戏状态"""
    session_id = request.args.get("session_id", "")
    if not session_id or session_id not in sessions:
        return jsonify({"error": "无效的会话 ID"}), 400

    sess = sessions[session_id]
    drama = sess["drama"]
    return jsonify({
        "state": drama.to_state_dict(),
        "xmax_prompt": build_xmax_prompt(drama),
    })


@app.route("/api/xmax/prompt", methods=["GET"])
def xmax_prompt():
    """获取当前 Xmax 视频生成 prompt"""
    session_id = request.args.get("session_id", "")
    if not session_id or session_id not in sessions:
        return jsonify({"error": "无效的会话 ID"}), 400

    drama = sessions[session_id]["drama"]
    return jsonify({
        "prompt": build_xmax_prompt(drama),
    })


@app.route("/api/scene/image", methods=["GET"])
def scene_image():
    """返回游戏场景图（客厅+两个全身真人，Xmax 输入源 + refImageUrl）

    由 compose_scene.py 把抠图的全身人物照合成到客厅背景，
    模型基于画面中已有的两人做动作/表情变换，锁定人数与全身。
    """
    from flask import send_file
    from generate_scene import SCENE_OUTPUT_PATH, BG_OUTPUT_PATH, generate_scene
    scene_path = SCENE_OUTPUT_PATH
    if not os.path.exists(scene_path):
        scene_path = BG_OUTPUT_PATH
    if not os.path.exists(scene_path):
        scene_path = generate_scene()
    return send_file(scene_path, mimetype="image/png")


@app.route("/api/scene/bg", methods=["GET"])
def scene_bg():
    """返回纯客厅背景图（供前端合成单画面：背景+两角色色度抠图叠加）"""
    from flask import send_file
    from generate_scene import BG_OUTPUT_PATH, generate_scene
    scene_path = BG_OUTPUT_PATH
    if not os.path.exists(scene_path):
        scene_path = generate_scene()
    return send_file(scene_path, mimetype="image/png")


@app.route("/api/scene/image/<char_name>", methods=["GET"])
def scene_image_single(char_name):
    """【已废弃】返回单角色场景图（客厅 + 单人全身）。

    原用于旧版"双会话分屏"方案；现游戏采用单屏单会话（/api/scene/image 返回两人合图），
    此端点仅保留兜底，前端不再调用。
    """
    from flask import send_file
    import os as _os
    safe = "lin" if "lin" in char_name.lower() else "chen"
    img_path = _os.path.join(
        _os.path.dirname(__file__), "..", "frontend", "assets", f"scene_{safe}.png"
    )
    if not os.path.exists(img_path):
        return send_file(os.path.join(
            _os.path.dirname(__file__), "..", "frontend", "assets", "game_scene.png"
        ), mimetype="image/png")
    return send_file(img_path, mimetype="image/png")


@app.route("/api/scene/char-ref", methods=["GET"])
def scene_char_ref():
    """返回人物设定图（refImageUrl 用）：林悦（女）左、陈远（男）右并排"""
    from flask import send_file
    from generate_scene import SCENE_OUTPUT_PATH, BG_OUTPUT_PATH, generate_scene
    char_ref = os.path.join(
        os.path.dirname(__file__), "..", "frontend", "assets", "char_refs.jpg"
    )
    if not os.path.exists(char_ref):
        char_ref = os.path.join(
            os.path.dirname(__file__), "..", "frontend", "assets", "char_refs.png"
        )
    if not os.path.exists(char_ref):
        return send_file(BG_OUTPUT_PATH if os.path.exists(BG_OUTPUT_PATH) else generate_scene(),
                         mimetype="image/jpeg")
    return send_file(char_ref, mimetype="image/jpeg")


@app.route("/api/scene/points", methods=["GET"])
def scene_points():
    """返回场景关键位置坐标（供前端轨迹控制 sendTracks 使用）"""
    from generate_scene import get_scene_points
    return jsonify(get_scene_points())


@app.route("/api/scene/video", methods=["GET"])
def scene_video():
    """返回游戏场景短视频（客厅+两真人，供 connectMedia 视频输入）

    视频变换模型的帧间一致性远强于图生视频，可大幅降低人物增殖。
    """
    from flask import send_file
    import os as _os
    video_path = _os.path.join(
        _os.path.dirname(__file__), "..", "frontend", "assets", "scene_video.mp4"
    )
    if not _os.path.exists(video_path):
        # 视频不存在时退回图片
        img_path = _os.path.join(
            _os.path.dirname(__file__), "..", "frontend", "assets", "game_scene.png"
        )
        return send_file(img_path, mimetype="image/png")
    return send_file(video_path, mimetype="video/mp4")


@app.route("/api/xmax/realtime-key", methods=["GET"])
def xmax_realtime_key():
    """签发 Xmax 临时 API 密钥"""
    try:
        key_data = create_temporary_api_key()
        return jsonify(key_data)
    except Exception as e:
        return jsonify({"error": str(e)}), 500


# ============================================================
# 启动
# ============================================================

if __name__ == "__main__":
    print(f"🎭 AI 交互式戏剧游戏服务器启动中...")
    print(f"   地址: http://{HOST}:{PORT}")
    if not DEEPSEEK_API_KEY:
        print("⚠️  未配置 DeepSeek API Key（API_KEY_LLM.txt 为空），对话将使用本地 fallback")
    if not XMAX_PERMANENT_API_KEY:
        print("⚠️  未配置 Xmax API Key（API_KEY_XMAX.txt 为空），实时视频生成不可用")
    print(f"   请在浏览器中打开上述地址")
    app.run(host=HOST, port=PORT, debug=DEBUG)
