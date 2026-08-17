from character_system import CharacterSystem, Character, VALID_EMOTIONS


def test_default_characters_exist():
    cs = CharacterSystem()
    names = {c.name for c in cs.get_all_characters()}
    assert names == {"林悦", "陈远"}


def test_speech_style_present():
    cs = CharacterSystem()
    ctx = cs.build_context_for_llm()
    assert "说话风格" in ctx
    assert "被动攻击" in ctx  # 林悦的说话风格


def test_examples_present():
    cs = CharacterSystem()
    ex = cs.build_examples()
    assert "林悦" in ex and "陈远" in ex


def test_valid_emotions():
    assert "neutral" in VALID_EMOTIONS
    assert "cold" in VALID_EMOTIONS


def test_affinity_clamps():
    c = Character("A", "", "", "", "", "")
    c.update_affinity(999)
    assert c.affinity_player == 100
    c.update_affinity(-999)
    assert c.affinity_player == 0


def test_awareness_clamps():
    c = Character("A", "", "", "", "", "")
    c.update_awareness(999)
    assert c.self_awareness == 100
    c.update_awareness(-999)
    assert c.self_awareness == 0


def test_emotion_intensity_clamps():
    c = Character("A", "", "", "", "", "")
    c.set_emotion("angry", 5.0)
    assert c.emotion_intensity == 1.0
    c.set_emotion("sad", -1.0)
    assert c.emotion_intensity == 0.0


def test_set_emotion_validates():
    c = Character("A", "", "", "", "", "")
    c.set_emotion("not_a_real_emotion", 0.5)
    assert c.emotion == "neutral"  # 非法情绪被忽略，保持默认
