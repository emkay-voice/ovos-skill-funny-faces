"""OCP takes every sentence that starts with "play": the skill answers its search as a game."""
from ovos_bus_client.message import Message
from ovos_utils.ocp import MediaType

import ovos_skill_funny_faces as package
from ovos_skill_funny_faces import OCP_GAME, OCP_TOUR


def test_play_guess_a_face_is_the_game(skill):
    found = skill.search_faces("guess a face", MediaType.GAME)
    assert [e.uri for e in found] == [OCP_GAME]
    assert found[0].match_confidence == 100


def test_play_funny_faces_is_the_tour(skill):
    assert [e.uri for e in skill.search_faces("funny faces")] == [OCP_TOUR]


def test_in_danish(skill):
    skill.lang = "da-DK"
    assert [e.uri for e in skill.search_faces("gæt et ansigt")] == [OCP_GAME]
    assert [e.uri for e in skill.search_faces("sjove ansigter")] == [OCP_TOUR]


def test_not_music(skill):
    assert skill.search_faces("some jazz", MediaType.MUSIC) == []
    assert skill.search_faces("the news") == []


def test_playing_starts_it(skill, monkeypatch):
    class Now:
        def __init__(self, target, args=(), **k):
            self.run = lambda: target(*args)

        def start(self):
            self.run()
    monkeypatch.setattr(package.threading, "Thread", Now)
    skill.replies = [None] * 5 + ["no"]
    skill._ocp_play(Message("ovos.common_play.play", {"media": {"uri": OCP_GAME}}))
    assert "guess_intro" in [x for k, x in skill.log if k == "say"]
