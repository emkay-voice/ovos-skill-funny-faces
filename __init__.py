# Copyright 2027 emkay-voice
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.
"""Funny faces: the face on the screen shows what it can, one face at a time,
with a dry remark for each - or makes a face and lets you guess which.

Each face is shown on its own first, for a moment, and the remark comes after:
a screen that writes what is said in a speech bubble makes the face small while
it speaks, and the face should be seen big.

The faces are asked for with ``ovos.face.expression``. Which ones the screen can
draw is asked with ``ovos.face.get`` and read from ``ovos.face.state``; when the
answer has no list, the skill's own list is used. When nothing answers, there is
no face to show, and the skill says so.
"""
import random
import threading
from typing import List, Optional

from ovos_bus_client.message import Message
from ovos_utils.ocp import MediaEntry, MediaType, PlaybackType, PlayerState
from ovos_workshop.decorators import intent_handler, ocp_search
from ovos_workshop.skills.common_play import OVOSCommonPlaybackSkill
from ovos_workshop.skills.converse import ConversationalSkill

FACE_MESSAGE = "ovos.face.expression"
#: asked, and the answers heard - OpenVoiceOS' names and visage's
FACE_ASK = ("ovos.face.get", "visage.face.get")
FACE_ANSWERS = ("ovos.face.state", "ovos.face.get.response",
                "visage.face.state", "visage.face.get.response")
STOP_SPEAKING = "mycroft.audio.speech.stop"
ICON = "https://raw.githubusercontent.com/emkay-voice/ovos-skill-funny-faces/main/icon.png"
#: what OCP plays: "play guess a face" and "play funny faces" (OCP takes every "play ...")
OCP_GAME = "funny-faces:guess"
OCP_TOUR = "funny-faces:tour"

#: The faces on the tour, each with remarks (``face_<name>.dialog``) and the
#: words for it (``face_<name>.voc``). The names are those on ovos-gui-web's
#: expressions sheet; a screen without one draws its nearest.
FACES = [
    "surprised", "laughing", "proud", "wink", "singing", "loving", "almost",
    "pondering", "thinking", "panting", "eye-roll", "cross-eyed", "dizzy",
    "confused", "crazy", "evil", "happy", "sad", "shy", "skeptical", "yawning",
    "tired", "sleepy",
]
#: What a screen can draw but is no face to show off: looks, blinks and rest.
NOT_FACES = {
    "rest", "neutral", "blink", "double-blink", "waiting", "working",
    "look-left", "look-right", "look-up", "look-down",
    "glance-left", "glance-right", "glance-up", "glance-down",
}

#: Faces for the guessing game: those that are easy to tell apart.
GUESS_FACES = [
    "surprised", "laughing", "proud", "wink", "singing", "loving", "thinking",
    "eye-roll", "cross-eyed", "dizzy", "confused", "crazy", "evil", "happy",
    "sad", "shy", "skeptical", "yawning", "sleepy",
]
#: Guesses close enough to count as right.
CLOSE = {
    "sleepy": {"tired", "yawning"}, "yawning": {"sleepy", "tired"},
    "thinking": {"pondering"}, "happy": {"laughing", "proud", "loving"},
    "laughing": {"happy"}, "proud": {"happy"}, "loving": {"happy"},
    "crazy": {"dizzy"}, "dizzy": {"crazy", "cross-eyed"}, "cross-eyed": {"dizzy"},
    "skeptical": {"confused"}, "confused": {"skeptical"},
}
#: faces in a round of the guessing game
ROUND = 5

#: faces in a row before it asks whether you want more
BATCH = 8
#: how long a face is shown on its own before the remark
FACE_ALONE_SECONDS = 2.5
#: the pause after the remark, before the next face
AFTER_SECONDS = 1.0
#: how long the screen may take to say which faces it has
FACE_ASK_SECONDS = 1.0
#: a face is held at most this long; the skill sends the next, or rest, before
HOLD_SECONDS = 20


def tour_faces(expressions: Optional[List[str]]) -> List[str]:
    """The faces to show, from what the screen says it can draw.

    The skill's own faces the screen has, then new ones it has that are no look
    or blink. Without a list from the screen: the skill's own faces.
    """
    if not expressions:
        return list(FACES)
    known = [f for f in FACES if f in expressions]
    new = [e for e in expressions if e not in FACES and e not in NOT_FACES]
    return known + list(dict.fromkeys(new))


class FunnyFacesSkill(ConversationalSkill, OVOSCommonPlaybackSkill):
    """Show the screen's faces: all of them, some, one at random, or one asked for - or
    play guess a face. Also a game for OCP, which takes every sentence that starts with "play"."""

    def __init__(self, *args, **kwargs):
        self._ocp_uri = OCP_GAME
        kwargs.setdefault("supported_media", [MediaType.GAME, MediaType.GENERIC])
        kwargs.setdefault("skill_icon", ICON)
        super().__init__(*args, playback_handler=self._ocp_play, pause_handler=self._ocp_pause,
                         resume_handler=self._ocp_resume, **kwargs)

    def initialize(self):
        self._expressions: Optional[List[str]] = None
        self._answered = threading.Event()
        # the show going on, and what was said while it runs
        self._running = False
        self._stopped = False
        self._command: Optional[str] = None
        self._wake = threading.Event()
        self._last_line = {}
        for name in FACE_ANSWERS:
            self.add_event(name, self.handle_face_state)
        try:
            names = [w for voc in ("play_game", "play_faces")
                     for words in self.resources.load_vocabulary_file(voc) for w in words]
            self.register_ocp_keyword(MediaType.GAME, "funny_faces_name", names)
        except Exception as e:                      # an older OCP, or none
            self.log.debug(f"no OCP keywords: {e}")

    # ------------------------------------------------------------------
    # which faces the screen has
    def handle_face_state(self, message: Message):
        available = (message.data or {}).get("available") or {}
        expressions = available.get("expression") if isinstance(available, dict) else None
        self._expressions = list(expressions) if isinstance(expressions, list) else []
        self._answered.set()

    def available_faces(self) -> Optional[List[str]]:
        """The faces to show, or None when no face answers."""
        self._answered.clear()
        self._expressions = None
        for name in FACE_ASK:
            self.bus.emit(Message(name))
        if not self._answered.wait(FACE_ASK_SECONDS):
            return None
        return tour_faces(self._expressions)

    # ------------------------------------------------------------------
    # what is said
    def _face_from(self, utterance: str) -> Optional[str]:
        """The face named in what was said (its words in ``face_<name>.voc``)."""
        for face in FACES:
            if self.voc_match(utterance, f"face_{face}"):
                return face
        return None

    def _faces_in(self, utterance: str) -> set:
        """Every face named in what was said."""
        return {face for face in FACES if self.voc_match(utterance, f"face_{face}")}

    def _remark(self, face: str) -> str:
        """A remark for the face, not the one said last time for it."""
        if face not in FACES:
            return self.resources.render_dialog("unnamed", {"name": face.replace("-", " ")})
        lines = self.resources.load_dialog_file(f"face_{face}") or [face]
        fresh = [line for line in lines if line != self._last_line.get(face)] or lines
        line = random.choice(fresh)
        self._last_line[face] = line
        return line

    # ------------------------------------------------------------------
    # the face
    def _show_face(self, face: str):
        # show: a screen that writes speech bubbles takes a lingering one away, so the face is seen big
        self.bus.emit(Message(FACE_MESSAGE, {"steps": [{"name": face, "seconds": HOLD_SECONDS}], "show": True}))

    def _rest(self):
        self.bus.emit(Message(FACE_MESSAGE, {"name": "rest"}))

    def _pause(self, seconds: float) -> bool:
        """Wait, unless something is said; True when it was."""
        return self._wake.wait(seconds)

    def _show(self, face: str) -> Optional[str]:
        """One face: on its own, then its remark with the usual face, since the face is small
        behind a speech bubble. Returns what was said meanwhile."""
        self._wake.clear()
        self._command = None
        self._show_face(face)
        if self._pause(FACE_ALONE_SECONDS):
            return self._command
        self._rest()
        self.speak(self._remark(face), wait=True)
        if self._command or self._pause(AFTER_SECONDS):
            return self._command
        return None

    def _begin(self):
        self._running = True
        self._stopped = False
        self._command = None

    def _end(self):
        self._running = False
        self._rest()
        # started by OCP: tell it the game is over, so "next", "pause" and "play" are its own again
        playing = getattr(self, "_playing", None)
        if playing is not None and playing.is_set():
            playing.clear()
            self.bus.emit(Message("ovos.common_play.player.state", {"state": PlayerState.STOPPED}))

    def show(self, faces: List[str], batch: Optional[int] = None):
        """Show the faces in turn. With a batch, asks after each whether you want more."""
        self._begin()
        try:
            shown = 0
            i = 0
            while i < len(faces) and not self._stopped:
                if batch and shown and shown % batch == 0:
                    if self.ask_yesno("more") != "yes":
                        if not self._stopped:
                            self.speak_dialog("bye")
                        return
                    if self._stopped:
                        return
                command = self._show(faces[i])
                if self._stopped:
                    return
                if command == "again":
                    continue
                i += 1
                shown += 1
            if len(faces) > 1 and not self._stopped:
                self.speak_dialog("all_shown")
        finally:
            self._end()

    # ------------------------------------------------------------------
    # the guessing game: it makes a face, you say which
    def is_right(self, face: str, answer: Optional[str]) -> bool:
        guessed = self._faces_in(answer or "")
        return face in guessed or bool(guessed & CLOSE.get(face, set()))

    def _guess(self, face: str, question: str) -> Optional[int]:
        """One face: the question, then the face, big, while it listens. Two tries.
        Whatever is said, is said with the usual face. 1 when guessed, 0 when not, None when stopped."""
        for attempt in (1, 2):
            self._rest()
            self.speak_dialog(question, wait=True)
            if self._stopped:
                return None
            self._show_face(face)
            answer = self.get_response(num_retries=0)
            self._rest()
            if self._stopped:
                return None
            if answer and not self.voc_match(answer, "give_up"):
                if self.is_right(face, answer):
                    self.speak_dialog("guess_right", wait=True)
                    self.speak(self._remark(face), wait=True)
                    return 1
                if attempt == 1:
                    question = "guess_wrong"
                    continue
            break
        self.speak_dialog("guess_reveal", {"name": self.resources.render_dialog(f"name_{face}")}, wait=True)
        return 0

    def play_round(self, pool: List[str], count: int) -> Optional[int]:
        """A round of ``count`` faces from ``pool``: the score, or None when stopped."""
        score = 0
        for i, face in enumerate(random.sample(pool, count)):
            result = self._guess(face, "guess_question" if i == 0 else "guess_next")
            if result is None:
                return None
            score += result
        return score

    def play(self, pool: List[str]):
        count = min(ROUND, len(pool))
        self._begin()
        try:
            self.speak_dialog("guess_intro", {"count": count}, wait=True)
            while not self._stopped:
                score = self.play_round(pool, count)
                if score is None:
                    return
                self._rest()
                self.speak_dialog("guess_score", {"score": score, "count": count}, wait=True)
                if score == count:
                    self.speak_dialog("guess_all", wait=True)
                elif score == 0:
                    self.speak_dialog("guess_none", wait=True)
                if self.ask_yesno("guess_again") != "yes":
                    if not self._stopped:
                        self.speak_dialog("bye")
                    return
        finally:
            self._end()

    # ------------------------------------------------------------------
    # OCP: "play guess a face", "play funny faces"
    def _entry(self, uri: str, confidence: int) -> MediaEntry:
        title = self.resources.render_dialog("title_game" if uri == OCP_GAME else "title_tour")
        return MediaEntry(uri=uri, title=title, image=ICON, skill_icon=ICON, playback=PlaybackType.SKILL,
                          media_type=MediaType.GAME, match_confidence=confidence)

    @ocp_search()
    def search_faces(self, phrase, media_type=MediaType.GENERIC):
        """"play guess a face" -> the game, "play funny faces" -> the faces in turn."""
        for voc, uri in (("play_game", OCP_GAME), ("play_faces", OCP_TOUR)):
            if self.voc_match(phrase, voc, lang=self.lang):
                game = media_type in (MediaType.GAME, MediaType.GENERIC)
                confidence = 100 if game else 60
                self._ocp_uri = uri
                return [self._entry(uri, confidence)]
        return []

    def _ocp_play(self, message=None):
        media = (message.data.get("media") or {}) if message else {}
        uri = media.get("uri") or self._ocp_uri
        handler = self.handle_guess if uri == OCP_GAME else self.handle_tour
        # in a thread of its own: OCP hears at once that it plays, and "stop" reaches the game
        threading.Thread(target=handler, args=(message or Message("ocp"),), daemon=True).start()

    def _ocp_pause(self, message=None):
        self.stop()
        return True

    def _ocp_resume(self, message=None):
        return True

    # ------------------------------------------------------------------
    # intents
    @intent_handler("guess.intent")
    def handle_guess(self, message: Message):
        faces = self.available_faces()
        if faces is None:
            return self.speak_dialog("guess_no_face")
        pool = [f for f in GUESS_FACES if f in faces] or list(GUESS_FACES)
        self.play(pool)

    @intent_handler("tour.intent")
    def handle_tour(self, message: Message):
        faces = self.available_faces()
        if faces is None:
            return self.speak_dialog("no_face")
        random.shuffle(faces)
        self.speak_dialog("intro", wait=True)
        self.show(faces, batch=BATCH)

    @intent_handler("tour_all.intent")
    def handle_tour_all(self, message: Message):
        faces = self.available_faces()
        if faces is None:
            return self.speak_dialog("no_face")
        self.speak_dialog("intro_all", {"count": len(faces)}, wait=True)
        self.show(faces)

    @intent_handler("funny.intent")
    def handle_funny(self, message: Message):
        faces = self.available_faces()
        if faces is None:
            return self.speak_dialog("no_face")
        self.show([random.choice(faces)])

    @intent_handler("named.intent")
    @intent_handler("verb.intent")
    def handle_named(self, message: Message):
        said = " ".join(filter(None, [message.data.get("face"), message.data.get("utterance")]))
        face = self._face_from(said)
        if face is None:
            return self.speak_dialog("unknown_face")
        if self.available_faces() is None:
            return self.speak_dialog("no_face")
        self.show([face])

    # ------------------------------------------------------------------
    # "again", "next" and "stop" while the faces are shown
    def _command_in(self, message: Message) -> Optional[str]:
        lang = message.data.get("lang") or self.lang
        for utterance in message.data.get("utterances") or []:
            for command in ("stop", "again", "next"):
                if self.voc_match(utterance, command, lang=lang):
                    return command
        return None

    def can_converse(self, message: Message) -> bool:
        return self._running and self._command_in(message) is not None

    def converse(self, message: Message) -> bool:
        command = self._command_in(message) if self._running else None
        if command is None:
            return False
        if command == "stop":
            self.stop()
        else:
            self._command = command
            self.bus.emit(Message(STOP_SPEAKING))
            self._wake.set()
        return True

    def can_stop(self, message: Message) -> bool:
        return self._running

    def stop(self):
        if not self._running:
            return False
        self._stopped = True
        self._command = "stop"
        self.bus.emit(Message(STOP_SPEAKING))
        self._wake.set()
        return True
