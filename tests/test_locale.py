"""Every language has every text, and the sentences don't take others' sentences."""
import json
import re

import pytest

from ovos_skill_funny_faces import FACES

from conftest import LANGS, ROOT

TEXTS = ["intro.dialog", "intro_all.dialog", "more.dialog", "bye.dialog", "all_shown.dialog", "unnamed.dialog",
         "unknown_face.dialog", "no_face.dialog", "again.voc", "next.voc", "stop.voc", "tour.intent",
         "tour_all.intent", "funny.intent", "named.intent", "verb.intent", "face.entity", "skill.json",
         "guess.intent", "give_up.voc", "guess_intro.dialog", "guess_question.dialog", "guess_next.dialog",
         "guess_wrong.dialog", "guess_right.dialog", "guess_reveal.dialog", "guess_score.dialog",
         "guess_all.dialog", "guess_none.dialog", "guess_again.dialog", "guess_no_face.dialog",
         "play_game.voc", "play_faces.voc", "title_game.dialog", "title_tour.dialog"]
INTENTS = ["tour.intent", "tour_all.intent", "funny.intent", "named.intent", "verb.intent", "guess.intent"]


def lines(lang, name):
    text = (ROOT / "locale" / lang / name).read_text(encoding="utf-8")
    return [line.strip() for line in text.splitlines() if line.strip() and not line.startswith("#")]


def fields(text):
    return set(re.findall(r"{(\w+)}", text))


@pytest.mark.parametrize("lang", LANGS)
def test_every_text(lang):
    for name in TEXTS:
        assert lines(lang, name), f"{lang}/{name}"
    for face in FACES:
        assert len(lines(lang, f"face_{face}.dialog")) >= 2, f"{lang}: face_{face}.dialog"
        assert lines(lang, f"face_{face}.voc"), f"{lang}: face_{face}.voc"
        assert len(lines(lang, f"name_{face}.dialog")) == 1, f"{lang}: name_{face}.dialog"


@pytest.mark.parametrize("lang", LANGS)
def test_the_same_fields_as_english(lang):
    for name in TEXTS:
        if name.endswith(".dialog"):
            assert {frozenset(fields(x)) for x in lines(lang, name)} == \
                   {frozenset(fields(x)) for x in lines("en-US", name)}, f"{lang}/{name}"


def words_of(lang, face):
    return lines(lang, f"face_{face}.voc")


@pytest.mark.parametrize("lang", LANGS)
def test_every_face_name_is_a_face(lang):
    """A name the intent may hear is one of the faces' words, so the skill knows which."""
    for name in lines(lang, "face.entity"):
        assert any(re.search(rf"\b{re.escape(w)}\b", name) for f in FACES for w in words_of(lang, f)), name


@pytest.mark.parametrize("lang", LANGS)
def test_every_verb_names_a_face(lang):
    for line in lines(lang, "verb.intent"):
        assert any(re.search(rf"\b{re.escape(w)}\b", line) for f in FACES for w in words_of(lang, f)), line


@pytest.mark.parametrize("lang", LANGS)
def test_no_line_is_one_word_and_a_slot(lang):
    for name in INTENTS:
        for line in lines(lang, name):
            assert not re.fullmatch(r"\S+ {\w+}|{\w+} \S+|{\w+}", line), f"{lang}/{name}: {line}"


@pytest.mark.parametrize("lang", LANGS)
def test_skill_json(lang):
    data = json.loads((ROOT / "locale" / lang / "skill.json").read_text(encoding="utf-8"))
    assert data["skill_id"] == "ovos-skill-funny-faces.emkay-voice"
    assert data["author"] == "emkay-voice" and data["license"] == "Apache-2.0"
    assert "emkay" in data["tags"]
    assert data["icon"].endswith("/main/icon.png")
    assert data["name"] and data["description"] and data["examples"]


def expand(line):
    """Every sentence an .intent line stands for, without slots."""
    m = re.search(r"\(([^()]*)\)", line)
    if not m:
        return [re.sub(r"\s+", " ", line).strip()]
    return [s for alt in m.group(1).split("|") for s in expand(line[:m.start()] + alt + line[m.end():])]


@pytest.mark.parametrize("lang", LANGS)
def test_golden_utterances_are_the_skills_own(lang):
    rows = [json.loads(x) for x in
            (ROOT / "test" / "end2end" / f"golden_utterances_{lang}.jsonl").read_text(encoding="utf-8").splitlines()]
    intents = {r["intent_label"] for r in rows}
    assert intents == set(INTENTS)
    entity = lines(lang, "face.entity")
    for row in rows:
        assert row["lang"] == lang and row["skill_id"] == "ovos-skill-funny-faces.emkay-voice"
        sentences = [s for line in lines(lang, row["intent_label"]) for s in expand(line)]
        filled = [s.replace("{face}", e) for s in sentences for e in entity]
        assert row["utterance"] in sentences + filled, row["utterance"]


#: Sentences other skills Emkay has must keep: knockknock, about-emkay, fart, and the other guessing games
#: (draw and guess has "let's guess {category}", code breaker "guess my code").
#: None of them may be one of ours.
OTHERS = {
    "da-DK": ["sig noget sjovt", "få mig til at grine", "den var sjov", "fortæl en vittighed", "hvem er du",
              "hvad er du", "prut", "lav en prut", "kan du prutte", "stop prutterne", "lad os gætte dyr",
              "gæt tegningen", "gæt min kode", "tegn og gæt"],
    "en-US": ["say something funny", "make me laugh", "that was funny", "tell me a joke", "who are you",
              "what are you", "fart", "can you fart", "stop farting", "let's guess animals",
              "guess the drawing", "guess my code", "draw and guess"],
}


#: How draw and guess's "let's guess {category}" starts in each language (ovos-skill-drawing).
DRAW_AND_GUESS = {
    "ca-ES": "endevinem", "da-DK": "lad os gætte", "de-DE": "lass uns", "en-US": "let's guess", "es-ES": "adivinemos",
    "eu-ES": "asma ditzagun", "fr-FR": "devinons", "gl-ES": "adiviñemos", "it-IT": "indoviniamo",
    "nb-NO": "la oss gjette", "nl-NL": "laten we", "pt-BR": "vamos adivinhar", "pt-PT": "vamos adivinhar",
    "sv-SE": "låt oss gissa",
}


@pytest.mark.parametrize("lang", LANGS)
def test_none_of_the_other_skills_sentences_are_ours(lang):
    ours = {s for name in ("tour.intent", "tour_all.intent", "funny.intent", "verb.intent", "guess.intent")
            for line in lines(lang, name) for s in expand(line)}
    for sentence in OTHERS.get(lang, []):
        assert sentence not in ours
    # draw and guess's "let's guess {category}" would take "let's guess faces": none of ours starts that way
    assert not any(s.startswith(DRAW_AND_GUESS[lang]) for s in ours)
