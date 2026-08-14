from character_system import CharacterSystem
from drama_manager import DramaManager
from prompt_builder import build_xmax_prompt, _clean_action_text


def _drama():
    d = DramaManager(CharacterSystem())
    d.char_system.get_character("林悦").set_emotion("sad", 0.5)
    d.char_system.get_character("陈远").set_emotion("angry", 0.6)
    return d


def test_prompt_contains_both_characters():
    d = _drama()
    p = build_xmax_prompt(d, speaker="林悦", spoken_text="", stage_direction="",
                          action_text="林悦走向吧台")
    assert "林悦" in p
    assert "陈远" in p


def test_prompt_no_speaker_omits_actions():
    d = _drama()
    p = build_xmax_prompt(d)
    assert "林悦：" not in p
    assert "陈远倾听" not in p


def test_clean_action_text_strips_punct():
    assert _clean_action_text("，林悦走向吧台。") == "林悦走向吧台"
