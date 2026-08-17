import server


def _fake_llm(system_prompt, user_message, history, drama_manager=None):
    return {
        "dialogue": {"林悦": "测试台词", "陈远": None},
        "stage_direction": "测试舞台指导",
        "action_instructions": None,
        "game_state_update": {
            "affinity_changes": {"林悦": 0, "陈远": 0},
            "awareness_changes": {"林悦": 0, "陈远": 0},
            "tension_delta": 0.5,
            "secret_revealed": None,
        },
        "narrative_note": "test",
    }


def test_tick_route_advances_plot(monkeypatch):
    monkeypatch.setattr(server, "call_llm", _fake_llm)
    client = server.app.test_client()

    init = client.get("/api/game/init").get_json()
    sid = init["session_id"]

    r = client.post("/api/game/tick", json={"session_id": sid})
    assert r.status_code == 200
    data = r.get_json()
    assert data["dialogue"]["林悦"] == "测试台词"
    assert data["state"]["beat"] == 1


def test_tick_route_invalid_session():
    client = server.app.test_client()
    r = client.post("/api/game/tick", json={"session_id": "nope"})
    assert r.status_code == 400


def test_interact_requires_text():
    client = server.app.test_client()
    init = client.get("/api/game/init").get_json()
    sid = init["session_id"]
    r = client.post("/api/game/interact", json={"session_id": sid, "text": ""})
    assert r.status_code == 400


def _fake_llm_with_emotion(system_prompt, user_message, history, drama_manager=None):
    return {
        "dialogue": {"林悦": "（冷冷地）随便吧。", "陈远": None},
        "emotions": {"林悦": "cold", "陈远": None},
        "stage_direction": "林悦抱臂",
        "action_instructions": None,
        "game_state_update": {
            "affinity_changes": {"林悦": -1, "陈远": 0},
            "awareness_changes": {"林悦": 2, "陈远": 0},
            "tension_delta": 0.5,
            "secret_revealed": None,
        },
        "narrative_note": "test",
    }


def test_interact_applies_emotion(monkeypatch):
    monkeypatch.setattr(server, "call_llm", _fake_llm_with_emotion)
    client = server.app.test_client()
    init = client.get("/api/game/init").get_json()
    sid = init["session_id"]
    r = client.post("/api/game/interact", json={"session_id": sid, "text": "hi"})
    assert r.status_code == 200
    data = r.get_json()
    assert data["state"]["characters"]["林悦"]["emotion"] == "cold"
