"""The guessing game: it makes a face, you say which."""
from ovos_bus_client.message import Message

from ovos_skill_funny_faces import FACES, GUESS_FACES, ROUND

from conftest import faces, said, spoken_with_rest

FIRST = GUESS_FACES[:ROUND]          # surprised, laughing, proud, wink, singing
RIGHT_EN = ["surprised", "it's laughing", "proud", "you're winking", "singing"]


def test_a_round_all_right(skill):
    skill.replies = RIGHT_EN + ["no"]
    skill.handle_guess(Message("x"))
    s = said(skill.log)
    assert s[0] == "guess_intro"
    assert s.count("guess_right") == ROUND
    assert "guess_score" in s and "guess_all" in s
    assert s[-2:] == ["guess_again", "bye"]
    assert faces(skill.log)[-1] == "rest"


def test_the_question_comes_first_then_the_face_while_it_listens(skill):
    skill.replies = RIGHT_EN + ["no"]
    skill.handle_guess(Message("x"))
    log = skill.log
    first_listen = log.index(("listen", ""))
    assert log[first_listen - 1] == ("face", FIRST[0])
    assert log[first_listen - 2] == ("say", "guess_question")
    # before the question the face rests, so the next face is a surprise
    assert log[first_listen - 3] == ("face", "rest")


def test_a_wrong_guess_gets_one_more_try_then_the_answer(skill):
    skill.replies = ["happy", "sad"] + ["i give up"] * (ROUND - 1) + ["no"]
    skill.handle_guess(Message("x"))
    s = said(skill.log)
    assert s.count("guess_wrong") == 1
    assert s.count("guess_reveal") == ROUND
    assert "guess_none" in s and "guess_right" not in s
    assert s.index("guess_wrong") < s.index("guess_reveal")


def test_close_is_right_enough(skill):
    assert skill.is_right("sleepy", "it's tired")
    assert skill.is_right("yawning", "sleepy")
    assert skill.is_right("happy", "laughing")
    assert not skill.is_right("sad", "happy")
    assert not skill.is_right("sad", None)


def test_guesses_in_danish(skill):
    skill.lang = "da-DK"
    assert skill.is_right("wink", "du blinker")
    assert skill.is_right("eye-roll", "du himler med øjnene")
    assert skill.is_right("sad", "den er ked af det")
    assert skill.is_right("sleepy", "du sover")
    assert not skill.is_right("evil", "glad")


def test_another_round(skill):
    skill.replies = RIGHT_EN + ["yes"] + RIGHT_EN + ["no"]
    skill.handle_guess(Message("x"))
    assert said(skill.log).count("guess_score") == 2


def test_silence_tells_the_answer(skill):
    skill.replies = [None] * ROUND + ["no"]
    skill.handle_guess(Message("x"))
    assert said(skill.log).count("guess_reveal") == ROUND
    assert "guess_wrong" not in said(skill.log)


def test_stop_ends_the_game(skill):
    def stop_on_listen(dialog="", *a, **k):
        skill.log.append(("listen", dialog))
        skill.stop()
        return None
    skill.get_response = stop_on_listen
    skill.handle_guess(Message("x"))
    assert said(skill.log) == ["guess_intro", "guess_question"]
    assert faces(skill.log)[-1] == "rest"


def test_no_face_no_game(skill):
    skill.screen = None
    skill.handle_guess(Message("x"))
    assert said(skill.log) == ["guess_no_face"]


def test_only_faces_the_screen_has(skill):
    skill.screen = {"available": {"expression": ["sad", "happy", "shy"]}}
    skill.replies = ["happy", "sad", "shy", "no"]
    skill.handle_guess(Message("x"))
    shown = [f for f in faces(skill.log) if f != "rest"]
    assert set(shown) == {"happy", "sad", "shy"}
    assert said(skill.log).count("guess_right") == 3


def test_every_game_face_is_a_face():
    assert set(GUESS_FACES) <= set(FACES)


def test_the_game_speaks_with_the_usual_face(skill):
    skill.replies = ["happy", "sad"] + RIGHT_EN[1:] + ["no"]
    skill.handle_guess(Message("x"))
    assert spoken_with_rest(skill.log)
