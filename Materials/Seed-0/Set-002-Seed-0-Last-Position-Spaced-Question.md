# Set 002 — Seed 0 — Last-position target with space and question mark

Approved preparation: 100 lessons, 4 packets of 25, questions have three multibyte distractors in cyclic order followed by one ASCII space, one alphanumeric target, and a literal question mark. Each input is 12 UTF-8 bytes. Answer contains only the target (one byte); STOP is action 256, not literal text. The target is the final content character but not final raw input byte. Neither delimiter is an answer.

Target order: abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ1234567890abcdefghijklmnopqrstuvwxyzABCDEFGHIJKL.

Distinct input bytes: 171; distinct target bytes: 62; total input bytes: 1200; 100 spaces and 100 question marks appear in inputs only. Same 300 distinct distractors and frequency distribution as the previous last-position draft. Zero within-question duplicate byte values. Independent exam includes earlier-position challenges.

```json
{
  "schema": "zeddy-lessons-v1",
  "rows": [
    [
      "manual",
      "🏅↰Ø a?",
      "a"
    ],
    [
      "manual",
      "啤ϔ𒉀 b?",
      "b"
    ],
    [
      "manual",
      "г𝁢䪿 c?",
      "c"
    ],
    [
      "manual",
      "𓈯㖶Ĵ d?",
      "d"
    ],
    [
      "manual",
      "⚽ڹ𛱼 e?",
      "e"
    ],
    [
      "manual",
      "ޜ🌋ꙮ f?",
      "f"
    ],
    [
      "manual",
      "𐂎ᛊŠ g?",
      "g"
    ],
    [
      "manual",
      "⑲Χ𦭨 h?",
      "h"
    ],
    [
      "manual",
      "Ɨ𘣸緺 i?",
      "i"
    ],
    [
      "manual",
      "𥕻묍Ń j?",
      "j"
    ],
    [
      "manual",
      "ℇª🫵 k?",
      "k"
    ],
    [
      "manual",
      "Ρ𔒞찏 l?",
      "l"
    ],
    [
      "manual",
      "𘧩⚾ϋ m?",
      "m"
    ],
    [
      "manual",
      "榎ד𝁼 n?",
      "n"
    ],
    [
      "manual",
      "ʶ𐂅Ꙭ o?",
      "o"
    ],
    [
      "manual",
      "🤽ᚢҲ p?",
      "p"
    ],
    [
      "manual",
      "螦ÿ𒇯 q?",
      "q"
    ],
    [
      "manual",
      "ݴ𐀣ญ r?",
      "r"
    ],
    [
      "manual",
      "𑵱툄ܭ s?",
      "s"
    ],
    [
      "manual",
      "⏳Ė𩜮 t?",
      "t"
    ],
    [
      "manual",
      "º🥊ᛉ u?",
      "u"
    ],
    [
      "manual",
      "𝆺𝅥ꙭو v?",
      "v"
    ],
    [
      "manual",
      "憎Ͱ𓌡 w?",
      "w"
    ],
    [
      "manual",
      "Ɣ𘫊ᚠ x?",
      "x"
    ],
    [
      "manual",
      "𤯀ꝗز y?",
      "y"
    ],
    [
      "manual",
      "𒂖酏ۑ z?",
      "z"
    ],
    [
      "manual",
      "⌃հ🆕 A?",
      "A"
    ],
    [
      "manual",
      "ɋ𝔄ꜱ B?",
      "B"
    ],
    [
      "manual",
      "𪘓ᚷ϶ C?",
      "C"
    ],
    [
      "manual",
      "➗և𐤖 D?",
      "D"
    ],
    [
      "manual",
      "ý𢩮乥 E?",
      "E"
    ],
    [
      "manual",
      "🫴ᛃѬ F?",
      "F"
    ],
    [
      "manual",
      "⁾Ļ𘦨 G?",
      "G"
    ],
    [
      "manual",
      "ŉ㞁㺀 H?",
      "H"
    ],
    [
      "manual",
      "𛰵쭓ȿ I?",
      "I"
    ],
    [
      "manual",
      "ꝏΠ𐼑 J?",
      "J"
    ],
    [
      "manual",
      "߂🍳怈 K?",
      "K"
    ],
    [
      "manual",
      "𣢤♎ƒ L?",
      "L"
    ],
    [
      "manual",
      "끺Ӝ𧅽 M?",
      "M"
    ],
    [
      "manual",
      "ԑ𝕫牿 N?",
      "N"
    ],
    [
      "manual",
      "𐲊帗д O?",
      "O"
    ],
    [
      "manual",
      "ᚨ͵🍾 P?",
      "P"
    ],
    [
      "manual",
      "¯𬇙蔁 Q?",
      "Q"
    ],
    [
      "manual",
      "𘩭㹷ã R?",
      "R"
    ],
    [
      "manual",
      "✊Ÿ𮓆 S?",
      "S"
    ],
    [
      "manual",
      "ό𡪺磻 T?",
      "T"
    ],
    [
      "manual",
      "🦠ᛞބ U?",
      "U"
    ],
    [
      "manual",
      "ꜰݼ𱅩 V?",
      "V"
    ],
    [
      "manual",
      "ċ𒇖∧ W?",
      "W"
    ],
    [
      "manual",
      "ᚲƂ𓎹 X?",
      "X"
    ],
    [
      "manual",
      "𘱶↳ڦ Y?",
      "Y"
    ],
    [
      "manual",
      "믠ϴ𝡅 Z?",
      "Z"
    ],
    [
      "manual",
      "Ս🗻ᛇ 1?",
      "1"
    ],
    [
      "manual",
      "𔒖琕Ύ 2?",
      "2"
    ],
    [
      "manual",
      "♉؏𫵀 3?",
      "3"
    ],
    [
      "manual",
      "ă𜾸쭞 4?",
      "4"
    ],
    [
      "manual",
      "𰈷ᚹݽ 5?",
      "5"
    ],
    [
      "manual",
      "⌢Ë🥪 6?",
      "6"
    ],
    [
      "manual",
      "Ҵ𝂑ᛏ 7?",
      "7"
    ],
    [
      "manual",
      "𒁗㺆ߕ 8?",
      "8"
    ],
    [
      "manual",
      "謤Ů𘣩 9?",
      "9"
    ],
    [
      "manual",
      "є𓂀♊ 0?",
      "0"
    ],
    [
      "manual",
      "🧨䡦ƈ a?",
      "a"
    ],
    [
      "manual",
      "歚މ𠼶 b?",
      "b"
    ],
    [
      "manual",
      "ο𒐲껇 c?",
      "c"
    ],
    [
      "manual",
      "𓅍濫¸ d?",
      "d"
    ],
    [
      "manual",
      "ᛖτ𑁯 e?",
      "e"
    ],
    [
      "manual",
      "О🧃⌋ f?",
      "f"
    ],
    [
      "manual",
      "𘱰ᛗ۳ g?",
      "g"
    ],
    [
      "manual",
      "⏫ל𨼚 h?",
      "h"
    ],
    [
      "manual",
      "ŷ𓎩ꟿ i?",
      "i"
    ],
    [
      "manual",
      "𝄞⁽Ԗ j?",
      "j"
    ],
    [
      "manual",
      "煮Ī🥣 k?",
      "k"
    ],
    [
      "manual",
      "õ𭬰劼 l?",
      "l"
    ],
    [
      "manual",
      "ƙ𐂯‾ m?",
      "m"
    ],
    [
      "manual",
      "𒔫ᚦՌ n?",
      "n"
    ],
    [
      "manual",
      "↮ζ𞺴 o?",
      "o"
    ],
    [
      "manual",
      "ø𖿠ᛜ p?",
      "p"
    ],
    [
      "manual",
      "🥹㋡Ţ q?",
      "q"
    ],
    [
      "manual",
      "⏬ӑ𘣃 r?",
      "r"
    ],
    [
      "manual",
      "ϲ𒐍땝 s?",
      "s"
    ],
    [
      "manual",
      "𓇁쭵ڂ t?",
      "t"
    ],
    [
      "manual",
      "∳ۅ𔗉 u?",
      "u"
    ],
    [
      "manual",
      "љ🎻瀯 v?",
      "v"
    ],
    [
      "manual",
      "𝄢ᚱތ w?",
      "w"
    ],
    [
      "manual",
      "䷳Џ𘫪 x?",
      "x"
    ],
    [
      "manual",
      "ټ𛉊✨ y?",
      "y"
    ],
    [
      "manual",
      "𑀆旈ħ z?",
      "z"
    ],
    [
      "manual",
      "获ߞ🤾 A?",
      "A"
    ],
    [
      "manual",
      "ع𘦴⍩ B?",
      "B"
    ],
    [
      "manual",
      "𒐽ᛈƖ C?",
      "C"
    ],
    [
      "manual",
      "Ⅺ¨𓉣 D?",
      "D"
    ],
    [
      "manual",
      "ή𚿱塻 E?",
      "E"
    ],
    [
      "manual",
      "🥃₰ʝ F?",
      "F"
    ],
    [
      "manual",
      "♋ו𑌸 G?",
      "G"
    ],
    [
      "manual",
      "Ͷ𔒧ﺇ H?",
      "H"
    ],
    [
      "manual",
      "𐰭ᛚÊ I?",
      "I"
    ],
    [
      "manual",
      "閼ń𘠿 J?",
      "J"
    ],
    [
      "manual",
      "Ĳ🤬ꕯ K?",
      "K"
    ],
    [
      "manual",
      "𓀣↵ύ L?",
      "L"
    ]
  ]
}
```
