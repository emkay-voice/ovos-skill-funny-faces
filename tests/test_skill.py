"""What the skill does: the faces in turn, each on its own before its remark."""
from ovos_bus_client.message import Message

import ovos_skill_funny_faces as package
from ovos_skill_funny_faces import FACES, tour_faces

from conftest import faces, said, shown, spoken_with_rest


def remarks(skill, face):
    return skill.resources.load_dialog_file(f"face_{face}")


def test_the_tour_shows_eight_then_asks(skill):
    skill.replies = ["no"]
    skill.handle_tour(Message("x"))
    assert shown(skill.log) == FACES[:8]
    assert faces(skill.log)[-1] == "rest"
    assert said(skill.log)[0] == "intro"
    assert said(skill.log)[-2:] == ["more", "bye"]


def test_each_face_comes_before_its_remark(skill):
    skill.replies = ["no"]
    skill.handle_tour(Message("x"))
    for face in FACES[:8]:
        i = skill.log.index(("face", face))
        assert skill.log[i + 1] == ("face", "rest")
        kind, text = skill.log[i + 2]
        assert kind == "say" and text in remarks(skill, face)


def test_yes_shows_the_next_eight_and_says_when_all_are_shown(skill):
    skill.replies = ["yes", "yes"]
    skill.handle_tour(Message("x"))
    assert shown(skill.log) == FACES
    assert faces(skill.log)[-1] == "rest"
    assert said(skill.log).count("more") == 2
    assert said(skill.log)[-1] == "all_shown"


def test_all_faces_without_asking(skill):
    skill.handle_tour_all(Message("x"))
    assert shown(skill.log) == FACES
    assert faces(skill.log)[-1] == "rest"
    assert "more" not in said(skill.log)


def test_a_funny_face_is_one_face(skill):
    skill.handle_funny(Message("x"))
    assert shown(skill.log) == [FACES[0]]
    assert "all_shown" not in said(skill.log)


def test_no_face_says_so_and_shows_nothing(skill):
    skill.screen = None
    skill.handle_tour(Message("x"))
    skill.handle_funny(Message("x"))
    assert faces(skill.log) == []
    assert said(skill.log) == ["no_face", "no_face"]


def test_a_face_asked_for(skill):
    skill.handle_named(Message("x", {"face": "surprised", "utterance": "can you look surprised"}))
    assert shown(skill.log) == ["surprised"]


def test_a_face_asked_for_in_danish(skill):
    skill.lang = "da-DK"
    skill.handle_named(Message("x", {"utterance": "kan du blinke"}))
    skill.handle_named(Message("x", {"face": "ked af det", "utterance": "se ked af det ud"}))
    skill.handle_named(Message("x", {"utterance": "kan du himle med øjnene"}))
    assert shown(skill.log) == ["wink", "sad", "eye-roll"]


def test_a_face_it_does_not_know(skill):
    skill.handle_named(Message("x", {"face": "purple", "utterance": "look purple for me"}))
    assert faces(skill.log) == []
    assert said(skill.log) == ["unknown_face"]


def test_the_screens_list_without_looks_and_with_new_faces():
    assert tour_faces(None) == FACES
    assert tour_faces([]) == FACES
    shown = tour_faces(["rest", "blink", "look-left", "proud", "sneezing", "surprised"])
    assert shown == ["surprised", "proud", "sneezing"]


def test_a_new_face_is_shown_with_its_name(skill):
    skill.screen = {"available": {"expression": ["proud", "sneezing"]}}
    skill.handle_tour_all(Message("x"))
    assert shown(skill.log) == ["proud", "sneezing"]
    assert "This one is called sneezing." in said(skill.log)


def test_an_answer_without_a_list_uses_the_skills_own(skill):
    skill.screen = {"preset": "emkay"}
    skill.handle_tour_all(Message("x"))
    assert shown(skill.log) == FACES
    assert faces(skill.log)[-1] == "rest"


def say_meanwhile(skill, words, after=1):
    """Says ``words`` while the ``after``-th remark is spoken."""
    count = {"n": 0}

    def on_say(text):
        count["n"] += 1
        if count["n"] == after:
            message = Message("x", {"utterances": [words], "lang": skill.lang})
            assert skill.can_converse(message)
            skill.converse(message)
    skill.on_say = on_say


def test_stop_ends_it_at_once(skill):
    say_meanwhile(skill, "stop", after=2)
    skill.handle_tour_all(Message("x"))
    assert shown(skill.log) == FACES[:2]
    assert faces(skill.log)[-1] == "rest"
    assert ("hush", None) in skill.log
    assert said(skill.log)[-1] in remarks(skill, FACES[1])     # nothing more is said


def test_stop_from_ovos_stops_it_too(skill):
    skill.on_say = lambda text: skill.stop()
    skill.handle_tour_all(Message("x"))
    assert shown(skill.log) == [FACES[0]]
    assert not skill.can_stop(Message("x"))


def test_again_shows_the_same_face_with_another_remark(skill, monkeypatch):
    monkeypatch.setattr(package.random, "choice", lambda items: items[0])
    say_meanwhile(skill, "again")
    skill.handle_funny(Message("x"))
    assert shown(skill.log) == [FACES[0], FACES[0]]
    first, second = [t for k, t in skill.log if k == "say"]
    assert first != second


def test_next_moves_on(skill):
    say_meanwhile(skill, "next")
    skill.handle_tour_all(Message("x"))
    assert shown(skill.log) == FACES
    assert faces(skill.log)[-1] == "rest"
    assert ("hush", None) in skill.log


def test_it_only_listens_while_the_faces_are_shown(skill):
    message = Message("x", {"utterances": ["next"], "lang": "en-US"})
    assert not skill.can_converse(message)
    assert not skill.converse(message)
    assert not skill.can_stop(message)


def test_a_face_asks_to_be_seen_big(skill):
    sent = []
    skill.bus.on(package.FACE_MESSAGE, lambda m: sent.append(m.data))
    skill.handle_funny(Message("x"))
    assert sent[0]["show"] is True
    assert "show" not in sent[-1]        # rest


def test_everything_is_said_with_the_usual_face(skill):
    skill.replies = ["yes", "yes"]
    skill.handle_tour(Message("x"))
    assert spoken_with_rest(skill.log)
