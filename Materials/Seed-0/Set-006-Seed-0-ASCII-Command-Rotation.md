# Set 006 — Seed 0 — ASCII command rotation

Lessons 501–600. Four packets of 25. Covers all 95 printable single-byte ASCII characters including U+0020 space, with five additional reviews (A, a, 0, !, ~). Commands copy/repeat/say with lowercase and initial-capital variants. Separators rotate colon, semicolon, period, space, question mark; exactly five each per packet. Optional trailing period on questions only. Answers are exactly one byte, followed by the learned STOP action 256; no STOP glyph is included. Space target is followed by a period in its question to preserve visibility.

```json
{
  "schema": "zeddy-lessons-v1",
  "rows": [
    [
      "manual",
      "copy: +.",
      "+"
    ],
    [
      "manual",
      "repeat; M",
      "M"
    ],
    [
      "manual",
      "Say. \"",
      "\""
    ],
    [
      "manual",
      "Copy Y.",
      "Y"
    ],
    [
      "manual",
      "Repeat? Q",
      "Q"
    ],
    [
      "manual",
      "say: %",
      "%"
    ],
    [
      "manual",
      "copy; ~.",
      "~"
    ],
    [
      "manual",
      "repeat. &",
      "&"
    ],
    [
      "manual",
      "Say G",
      "G"
    ],
    [
      "manual",
      "Copy? ).",
      ")"
    ],
    [
      "manual",
      "Repeat: \\",
      "\\"
    ],
    [
      "manual",
      "say; 9",
      "9"
    ],
    [
      "manual",
      "copy. o.",
      "o"
    ],
    [
      "manual",
      "repeat q",
      "q"
    ],
    [
      "manual",
      "Say? E",
      "E"
    ],
    [
      "manual",
      "Copy: j.",
      "j"
    ],
    [
      "manual",
      "Repeat; e",
      "e"
    ],
    [
      "manual",
      "say. m",
      "m"
    ],
    [
      "manual",
      "copy F.",
      "F"
    ],
    [
      "manual",
      "repeat? S",
      "S"
    ],
    [
      "manual",
      "Say: 7",
      "7"
    ],
    [
      "manual",
      "Copy; n.",
      "n"
    ],
    [
      "manual",
      "Repeat. ?",
      "?"
    ],
    [
      "manual",
      "say 8",
      "8"
    ],
    [
      "manual",
      "copy? r.",
      "r"
    ],
    [
      "manual",
      "repeat: !",
      "!"
    ],
    [
      "manual",
      "Say; V",
      "V"
    ],
    [
      "manual",
      "Copy. T.",
      "T"
    ],
    [
      "manual",
      "Repeat <",
      "<"
    ],
    [
      "manual",
      "say? A",
      "A"
    ],
    [
      "manual",
      "copy: z.",
      "z"
    ],
    [
      "manual",
      "repeat; x",
      "x"
    ],
    [
      "manual",
      "Say. H",
      "H"
    ],
    [
      "manual",
      "Copy @.",
      "@"
    ],
    [
      "manual",
      "Repeat? d",
      "d"
    ],
    [
      "manual",
      "say: N",
      "N"
    ],
    [
      "manual",
      "copy; l.",
      "l"
    ],
    [
      "manual",
      "repeat. $",
      "$"
    ],
    [
      "manual",
      "Say W",
      "W"
    ],
    [
      "manual",
      "Copy? c.",
      "c"
    ],
    [
      "manual",
      "Repeat: B",
      "B"
    ],
    [
      "manual",
      "say; t",
      "t"
    ],
    [
      "manual",
      "copy. 5.",
      "5"
    ],
    [
      "manual",
      "repeat {",
      "{"
    ],
    [
      "manual",
      "Say? #",
      "#"
    ],
    [
      "manual",
      "Copy: 0.",
      "0"
    ],
    [
      "manual",
      "Repeat; [",
      "["
    ],
    [
      "manual",
      "say. g",
      "g"
    ],
    [
      "manual",
      "copy '.",
      "'"
    ],
    [
      "manual",
      "repeat? !",
      "!"
    ],
    [
      "manual",
      "Say: ^",
      "^"
    ],
    [
      "manual",
      "Copy; i.",
      "i"
    ],
    [
      "manual",
      "Repeat. v",
      "v"
    ],
    [
      "manual",
      "say 6",
      "6"
    ],
    [
      "manual",
      "copy? R.",
      "R"
    ],
    [
      "manual",
      "repeat: f",
      "f"
    ],
    [
      "manual",
      "Say; 2",
      "2"
    ],
    [
      "manual",
      "Copy. U.",
      "U"
    ],
    [
      "manual",
      "Repeat 3",
      "3"
    ],
    [
      "manual",
      "say? I",
      "I"
    ],
    [
      "manual",
      "copy: a.",
      "a"
    ],
    [
      "manual",
      "repeat; y",
      "y"
    ],
    [
      "manual",
      "Say. }",
      "}"
    ],
    [
      "manual",
      "Copy O.",
      "O"
    ],
    [
      "manual",
      "Repeat? X",
      "X"
    ],
    [
      "manual",
      "say: _",
      "_"
    ],
    [
      "manual",
      "copy; D.",
      "D"
    ],
    [
      "manual",
      "repeat. *",
      "*"
    ],
    [
      "manual",
      "Say /",
      "/"
    ],
    [
      "manual",
      "Copy? ;.",
      ";"
    ],
    [
      "manual",
      "Repeat: Z",
      "Z"
    ],
    [
      "manual",
      "say; -",
      "-"
    ],
    [
      "manual",
      "copy. a.",
      "a"
    ],
    [
      "manual",
      "repeat .",
      "."
    ],
    [
      "manual",
      "Say? ,",
      ","
    ],
    [
      "manual",
      "Copy: A.",
      "A"
    ],
    [
      "manual",
      "Repeat; 4",
      "4"
    ],
    [
      "manual",
      "say. >",
      ">"
    ],
    [
      "manual",
      "copy w.",
      "w"
    ],
    [
      "manual",
      "repeat? ]",
      "]"
    ],
    [
      "manual",
      "Say: 1",
      "1"
    ],
    [
      "manual",
      "Copy; s.",
      "s"
    ],
    [
      "manual",
      "Repeat.  .",
      " "
    ],
    [
      "manual",
      "say `",
      "`"
    ],
    [
      "manual",
      "copy? p.",
      "p"
    ],
    [
      "manual",
      "repeat: h",
      "h"
    ],
    [
      "manual",
      "Say; C",
      "C"
    ],
    [
      "manual",
      "Copy. =.",
      "="
    ],
    [
      "manual",
      "Repeat 0",
      "0"
    ],
    [
      "manual",
      "say? (",
      "("
    ],
    [
      "manual",
      "copy: P.",
      "P"
    ],
    [
      "manual",
      "repeat; u",
      "u"
    ],
    [
      "manual",
      "Say. :",
      ":"
    ],
    [
      "manual",
      "Copy |.",
      "|"
    ],
    [
      "manual",
      "Repeat? ~",
      "~"
    ],
    [
      "manual",
      "say: b",
      "b"
    ],
    [
      "manual",
      "copy; k.",
      "k"
    ],
    [
      "manual",
      "repeat. J",
      "J"
    ],
    [
      "manual",
      "Say K",
      "K"
    ],
    [
      "manual",
      "Copy? L.",
      "L"
    ]
  ]
}
```
