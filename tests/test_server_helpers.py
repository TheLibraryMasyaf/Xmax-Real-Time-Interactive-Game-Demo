from server import (
    _parse_llm_response,
    _extract_json_object,
    _clean_dialogue_text,
    _resolve_action_instructions,
    _dialogue_to_history_text,
)


def test_extract_json_object_nested():
    s = 'prefix {"a": {"b": 1}, "c": [1,2]} suffix'
    assert _extract_json_object(s) == '{"a": {"b": 1}, "c": [1,2]}'


def test_parse_llm_markdown_block():
    content = '```json\n{"dialogue": {"林悦": "hi"}}\n```'
    r = _parse_llm_response(content)
    assert r["dialogue"]["林悦"] == "hi"


def test_parse_llm_plain():
    r = _parse_llm_response('{"a": 1}')
    assert r["a"] == 1


def test_clean_dialogue_text():
    # 去掉括号动作提示，并剥离结尾标点
    assert _clean_dialogue_text("（转身）谢谢。") == "谢谢"


def test_resolve_action_uses_llm_move():
    out = _resolve_action_instructions("陈远走到吧台倒酒", "", "陈远", 0)
    assert "吧台" in out


def test_resolve_action_default_move():
    out = _resolve_action_instructions(None, "", "林悦", 0)
    assert out.startswith("林悦走向")


def test_resolve_action_leave_walks_center():
    # "离开" 应走向画面中央，而不是错误地"回到原位"
    out = _resolve_action_instructions(None, "陈远离开", "陈远", 0)
    assert "画面中央" in out


def test_dialogue_to_history_text():
    result = {
        "dialogue": {"林悦": "（转身）你好。", "陈远": None},
        "stage_direction": "林悦转身",
    }
    text = _dialogue_to_history_text(result)
    assert "林悦: 你好" in text
    assert "[舞台指导] 林悦转身" in text
