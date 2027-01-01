"""Shared fixtures. The package is installed (pip install -e .), so it is
imported as ovos_skill_funny_faces."""
import itertools
import os
import tempfile
from pathlib import Path

_TMP = tempfile.mkdtemp(prefix="funny-faces-tests-")
os.environ["XDG_CONFIG_HOME"] = os.path.join(_TMP, "config")
os.environ["XDG_DATA_HOME"] = os.path.join(_TMP, "data")

import pytest  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
#: Emkay's languages (emkay-voice/design's languages.json) have every text. Other
#: languages come one file at a time from OVOS Localize, so they may be partial.
LANGS = ["ca-ES", "da-DK", "de-DE", "en-US", "es-ES", "eu-ES", "fr-FR", "gl-ES", "it-IT", "nb-NO", "nl-NL",
         "pt-BR", "pt-PT", "sv-SE"]
_ids = itertools.count(1)


@pytest.fixture
def skill(monkeypatch):
    """The skill on a fake bus, with no waiting. ``skill.log`` is what happened, in
    order: ("face", name), ("say", text), ("ask", dialog); ``skill.replies`` answers
    the yes/no questions; ``skill.screen`` is what the face answers (None: no face)."""
    from ovos_utils.fakebus import FakeBus
    import ovos_skill_funny_faces as package
    from ovos_skill_funny_faces import FunnyFacesSkill

    FunnyFacesSkill.__del__ = lambda self: None
    FunnyFacesSkill.lang = property(lambda self: getattr(self, "_test_lang", "en-US"),
                                    lambda self, value: setattr(self, "_test_lang", value))
    monkeypatch.setattr(package, "FACE_ALONE_SECONDS", 0)
    monkeypatch.setattr(package, "AFTER_SECONDS", 0)
    monkeypatch.setattr(package, "FACE_ASK_SECONDS", 0.2)
    monkeypatch.setattr(package.random, "shuffle", lambda items: None)
    monkeypatch.setattr(package.random, "choice", lambda items: items[0])

    bus = FakeBus()
    s = FunnyFacesSkill(bus=bus, skill_id=f"ovos-skill-funny-faces.test{next(_ids)}")
    s.log, s.replies, s.screen = [], [], {"available": {"expression": list(package.FACES)}}
    s.on_say = None  # called after each line: a test says something meanwhile
    original_emit = bus.emit

    def emit(message):
        if message.msg_type == package.FACE_MESSAGE:
            data = message.data
            s.log.append(("face", data["steps"][0]["name"] if "steps" in data else data["name"]))
        elif message.msg_type == package.STOP_SPEAKING:
            s.log.append(("hush", None))
        original_emit(message)
        if message.msg_type == "ovos.face.get" and s.screen is not None:
            original_emit(message.reply("ovos.face.state", s.screen))
    bus.emit = emit

    def speak(text, *a, **k):
        s.log.append(("say", text))
        if s.on_say:
            s.on_say(text)
    s.speak = speak
    s.speak_dialog = lambda key, data=None, *a, **k: s.log.append(("say", key))
    s.ask_yesno = lambda prompt, *a, **k: (s.log.append(("ask", prompt)), s.replies.pop(0) if s.replies else None)[1]
    s.get_response = lambda dialog="", *a, **k: (s.log.append(("listen", dialog)),
                                                 s.replies.pop(0) if s.replies else None)[1]
    monkeypatch.setattr(package.random, "sample", lambda items, n: list(items)[:n])
    yield s
    s.shutdown()


def faces(log):
    return [x for k, x in log if k == "face"]


def shown(log):
    """The faces shown, without the usual face between them."""
    return [x for x in faces(log) if x != "rest"]


def spoken_with_rest(log):
    """True when everything said is said with the usual face."""
    face = "rest"
    for kind, x in log:
        if kind == "face":
            face = x
        elif kind in ("say", "ask") and face != "rest":
            return False
    return True


def said(log):
    return [x for k, x in log if k in ("say", "ask")]
