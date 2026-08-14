from character_system import CharacterSystem
from drama_manager import DramaManager


def _make_drama():
    return DramaManager(CharacterSystem())


def test_phase_progression():
    d = _make_drama()
    d.state.total_beats = 0
    assert d.get_narrative_phase() == "opening"
    d.state.total_beats = 1
    assert d.get_narrative_phase() == "affinity"
    d.state.total_beats = 4
    assert d.get_narrative_phase() == "affinity"
    d.state.total_beats = 5
    assert d.get_narrative_phase() == "therapy"
    d.state.total_beats = 9
    assert d.get_narrative_phase() == "therapy"
    d.state.total_beats = 10
    assert d.get_narrative_phase() == "climax"
    d.state.total_beats = 13
    assert d.get_narrative_phase() == "climax"
    d.state.total_beats = 14
    assert d.get_narrative_phase() == "ending"


def test_update_state_tension_clamp():
    d = _make_drama()
    d.update_state("hi", {"tension_delta": 500}, {"林悦": {"affinity_delta": 0}})
    assert d.state.tension == 100


def test_ending_reconciliation():
    d = _make_drama()
    d.char_system.get_character("林悦").self_awareness = 80
    d.char_system.get_character("陈远").self_awareness = 80
    d.char_system.get_character("林悦").affinity_player = 60
    d.char_system.get_character("陈远").affinity_player = 60
    assert d._determine_ending() == "reconciliation"


def test_ending_unresolved():
    d = _make_drama()
    d.char_system.get_character("林悦").self_awareness = 10
    d.char_system.get_character("陈远").self_awareness = 10
    assert d._determine_ending() == "unresolved"


def test_ending_separation():
    d = _make_drama()
    d.char_system.get_character("林悦").self_awareness = 50
    d.char_system.get_character("陈远").self_awareness = 50
    assert d._determine_ending() == "separation"
