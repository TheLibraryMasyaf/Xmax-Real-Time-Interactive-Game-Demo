from character_system import CharacterSystem, Character


def test_default_characters_exist():
    cs = CharacterSystem()
    names = {c.name for c in cs.get_all_characters()}
    assert names == {"林悦", "陈远"}


def test_affinity_clamps():
    c = Character("A", "", "", "", "")
    c.update_affinity(999)
    assert c.affinity_player == 100
    c.update_affinity(-999)
    assert c.affinity_player == 0


def test_awareness_clamps():
    c = Character("A", "", "", "", "")
    c.update_awareness(999)
    assert c.self_awareness == 100
    c.update_awareness(-999)
    assert c.self_awareness == 0


def test_emotion_intensity_clamps():
    c = Character("A", "", "", "", "")
    c.set_emotion("angry", 5.0)
    assert c.emotion_intensity == 1.0
    c.set_emotion("sad", -1.0)
    assert c.emotion_intensity == 0.0
