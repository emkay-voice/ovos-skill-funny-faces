# <img src='https://raw.githubusercontent.com/emkay-voice/ovos-skill-funny-faces/main/icon.png' card_color='#FF7043' width='50' height='50' style='vertical-align:bottom'/> Funny Faces

The face on the screen shows its faces, one at a time, with a dry remark for each – or makes a face and lets you guess which. Made for [Emkay](https://emkay.ai), works on OpenVoiceOS with a face that answers its messages – today [ovos-gui-web](https://github.com/emkay-voice/ovos-gui-web) (see [Which faces it works with](#which-faces-it-works-with)).

> **Alpha** – it works, but it may still change.

## Examples

- "Show me your faces" – eight faces at random, then it asks whether you want more
- "Show me all your faces" – every face it has
- "Make a funny face" – one face at random
- "Look surprised for me", "Make a sleepy face" – the face you ask for
- "Can you wink?", "Can you cross your eyes?", "Can you roll your eyes?"
- "Guess a face", "Let's play guess the face" – the guessing game
- "Play guess a face", "Play funny faces" – the same through OpenVoiceOS' media player (OCP), which takes every
  sentence that starts with "play"

While the faces are shown:

- "Again" – the same face once more, with another remark
- "Next" – on to the next face
- "Stop" – it stops at once

It always ends with its usual face.

## Guess a face

It asks "What face is this?", makes a face, and listens while the face is big on the screen. Say what you see:
"surprised", "you're winking", "it looks sleepy". A wrong guess gets one more try; "I don't know" or "skip" gives
the answer. A guess close enough counts, such as "tired" for sleepy. Five faces make a round, and then you hear how
many you got and whether you want another.

Only the faces that are easy to tell apart are in the game, and only those the screen can draw.

## How it works

- **The face first, then the remark.** Each face is shown on its own for a couple of seconds, and the remark is
  said with the usual face. A screen that writes what is said in a speech bubble (as [ovos-gui-web](https://github.com/emkay-voice/ovos-gui-web)
  does) makes the face small while it speaks, so the face is seen big first. Each face is sent with `"show": true`,
  which tells such a screen to take away a bubble that is only lingering.
- **The screen says which faces it has.** Before it starts, the skill asks with `ovos.face.get` and reads the list
  of expressions from `ovos.face.state`. When the answer has no list, it uses its own. A face the screen has that the
  skill has no remarks for is shown with its name.
- **No face, no faces.** When nothing answers, there is no face on the screen. The skill says so, with a straight
  face.
- The faces are asked for with `ovos.face.expression`, the names from
  [the expressions sheet](https://github.com/emkay-voice/design/tree/main/faces). A face that can't draw one of
  them draws the nearest it has.
- Every bus message it sends and hears is in
  [docs/bus.yaml](https://github.com/emkay-voice/ovos-skill-funny-faces/blob/main/docs/bus.yaml).

The faces: surprised, laughing, proud, wink, singing, in love, almost, pondering, thinking, out of breath, rolling
its eyes, cross-eyed, dizzy, confused, crazy, evil, happy, sad, shy, skeptical, yawning, tired and sleepy.

## Which faces it works with

The face messages it uses are not an OpenVoiceOS standard yet.

- **Today:** [ovos-gui-web](https://github.com/emkay-voice/ovos-gui-web), the screen Emkay uses. It answers
  `ovos.face.get` with its list of expressions, draws all 23 faces, and knows `"show": true`. visage's names
  (`visage.face.get`, `visage.face.state`) are heard too, but it has not been tried with visage.
- **Other screens and faces** (a Mark 1 faceplate, LEDs, another GUI): nothing answers, so the skill says it is
  making a face you can't see.
- **The proposed standard:** OVOS-FACE-1 in [OpenVoiceOS/architecture#303](https://github.com/OpenVoiceOS/architecture/pull/303)
  is a face spec of its own, not part of GUI-1. It uses `ovos.face.cue` with 11 expressions and fallbacks, and has
  no way to ask a face what it can draw. It is not settled. When it is, the skill will also send a cue with the
  nearest expression, so a face that follows it reacts too
  ([#4](https://github.com/emkay-voice/ovos-skill-funny-faces/issues/4)).

## Languages

All fourteen of Emkay's languages: Basque, Catalan, Danish, Dutch, English, French, Galician, German, Italian,
Norwegian Bokmål, Portuguese (Brazil and Portugal), Spanish and Swedish. English and Danish are written by hand; the
others are machine translated (Norwegian from Danish) and have two remarks for each face instead of three.
Corrections from people who speak them are very welcome, here or through
[OVOS Localize](https://openvoiceos.github.io/ovos-localize/).

## Category

**Entertainment**

## Tags

#face #expressions #fun #kids

## Questions and ideas

Ask, share an idea or show what you made in [Store & Skills](https://github.com/orgs/emkay-voice/discussions/categories/store-skills) in Emkay's discussions – reading needs no account. Something that doesn't work goes in this repo's [issues](https://github.com/emkay-voice/ovos-skill-funny-faces/issues).

## License

Apache-2.0. Made by [emkay-voice](https://github.com/emkay-voice), maintained by Andreas Lorensen.
