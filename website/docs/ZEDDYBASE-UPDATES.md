# Zeddybase updates — research journal through Sleep 1,000

The first 1,000 lessons grew the model from 0 to 1,617 weights across 220 hidden channels. The separate scan timeline continues through save 1,075 with 1,649 weights. Set 11 is incomplete in this snapshot.

[Full scan ZIP](https://myzeddy.neocities.org/assets/explorer/owner-reference.zip) · [Training.zip](https://myzeddy.neocities.org/Training.zip)

## When did Zeddy first answer correctly?

Checkpoint 200 was the first saved point with a complete training response (1 of 200) and the first scheduled exam with correct autonomous answers (2 of 200, both on packet 2). Correct means every requested byte followed by STOP. Earlier checkpoints cannot tell us which exact lesson first enabled it.

At 1,000 the learner completed 8 of 1,000 training prompts. Across ten sealed packets it got the first byte right 46 times and the entire answer plus STOP twice. Both complete scores came from packet 4. The new packet scored 0 of 100. Older packets are retested. These are repeated evaluations, not 1,000 newly unseen prompts. Performance fell to zero at 800 before returning to two at 900.

| Checkpoint | Full training responses | Full exam responses | Exam items |
| --- | --- | --- | --- |
| 100 | 0 | 0 | 100 |
| 200 | 1 | 2 | 200 |
| 300 | 1 | 2 | 300 |
| 400 | 1 | 2 | 400 |
| 500 | 1 | 2 | 500 |
| 600 | 4 | 4 | 600 |
| 700 | 1 | 2 | 700 |
| 800 | 4 | 0 | 800 |
| 900 | 0 | 2 | 900 |
| 1000 | 8 | 2 | 1000 |

## What changed during Sleep 1,000?

Set 10 kept 95 new keys and lost four relative to 900, a net gain of 91. Sleep itself took 8 h 45 min 30 s and moved from 1,599 to 1,617 weights. The accepted ordinary replay added 20 connections. The structural trial was rejected. Replay events can include repeated lessons and rejected work.

At 1,000, 99 hidden channels had multiple input bytes. Separately, 36 channels participated in 58 directed links between different channels, up from 29 channels and 45 links at 900. The other 184 had no cross-link. They could still receive inputs, feed outputs or retain a self-loop.

| Save | Weights | Linked channels | Cross-links | Training completions |
| --- | --- | --- | --- | --- |
| 900 | 1526 | 29 | 45 | 0 |
| 925 | 1551 | 32 | 48 | 0 |
| 950 | 1575 | 32 | 48 | 0 |
| 975 | 1574 | 32 | 48 | 0 |
| 1000 | 1617 | 36 | 58 | 8 |

## How H59 joined the network

H59 and H62 first appeared at save 200, H147 at 500 and H219 at 800. All four first showed a cross-link at 1,000. H59 gained four outgoing links during accepted replay. H1 and H5 first appeared at 100 and still had self-loops without cross-links at 1,000. These timings describe the saved graph. They do not establish which connection caused a correct answer.

To test whether shared connections help, compare the same saved model with and without the selected links on a disposable copy. Score new prompts with the target at the end and one byte back separately. A single trajectory cannot show that front-loading multibyte prompts caused the result.

| H59 connection | Weight at 1,000 |
| --- | --- |
| r:59:3 | -0.010913 |
| r:59:56 | +0.018413 |
| r:59:65 | -0.041582 |
| r:59:9 | -0.032193 |

One set is 100 lessons with checkpoints every 25 and one Sleep at the end. The journal compares parameter keys at successive committed 100-lesson boundaries. Replay counts come from Sleep event logs, include repeated and rejected attempts, and are not unique lesson counts. Reward replay often accompanies ordinary/structural replay; it is not an additional independent dataset pass. Durations are measured from cycle_start to cycle_end. No automatic claim of improvement is made from graph size. The set tables end at completed Sleep 1,000.

| Set | Training focus | Before Sleep | After Sleep | New keys / lost keys | Net | Hidden | Sleep result | Duration (s) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | Four Unicode characters, 10 raw answer bytes, exact repetition | 100 | 160 | 160 / 0 | +160 | 10 | Accepted | 6 |
| 2 | Multibyte prefix + ASCII single-byte target | 298 | 388 | 228 / 0 | +228 | 66 | Accepted | 25 |
| 3 | Single bytes with varied suffixes; seven 3-byte answers | 491 | 586 | 198 / 0 | +198 | 88 | Accepted | 399 |
| 4 | Single bytes and seven 2-character pairs | 719 | 820 | 235 / 1 | +234 | 142 | Accepted | 1441 |
| 5 | One- and two-byte targets | 921 | 1012 | 192 / 0 | +192 | 162 | Accepted | 3199 |
| 6 | Copy/repeat commands, single-byte answers | 1131 | 1206 | 195 / 1 | +194 | 197 | Accepted | 6962 |
| 7 | Short words with varied commands | 1306 | 1407 | 202 / 1 | +201 | 215 | Accepted | 10940 |
| 8 | Mixed words and earlier byte tasks | 1486 | 1503 | 96 / 0 | +96 | 220 | Accepted | 15228 |
| 9 | Mixed words, symbols and earlier byte tasks | 1527 | 1526 | 25 / 2 | +23 | 220 | Rolled back | 29242 |
| 10 | Mixed reinforcement with five literal punctuation targets | 1599 | 1617 | 95 / 4 | +91 | 220 | Accepted | 31530 |


## Replay counts

| Sleep | Ordinary replay events by set | Structural replay events by set | Ordinary added | Structural added |
| --- | --- | --- | --- | --- |
| 100 | 1: 10 | 1: 96 | 10 | 50 |
| 200 | 2: 10 | 1: 54, 2: 48 | 25 | 65 |
| 300 | 3: 10 | 2: 54, 3: 48 | 25 | 70 |
| 400 | 4: 10 | 2: 24, 3: 78 | 22 | 80 |
| 500 | 5: 10 | 1: 6, 2: 18, 3: 78 | 21 | 70 |
| 600 | 6: 10 | 1: 6, 2: 24, 3: 42, 4: 6, 6: 42 | 0 | 75 |
| 700 | 7: 10 | 1: 6, 2: 6, 3: 48, 6: 18, 7: 24 | 22 | 80 |
| 800 | 8: 10 | 2: 240, 3: 270, 4: 60, 8: 30 | 17 | 0 |
| 900 | 9: 10 | 2: 150, 3: 270, 4: 30, 9: 30 | 0 | 0 |
| 1000 | 10: 10 | 2: 180, 3: 270, 4: 150, 5: 30, 9: 60, 10: 30 | 20 | 0 |


## Sleep 900

Sleep 900 ordinary replay was rejected: local loss improved 5.565568 → 5.533208, but retention loss rose 5.151780 → 5.312510. Structural levels 1–5 were tested; levels 4 and 5 produced three correct training answers and failed the context-margin guard. Rehabilitation was also rejected. No trial learning was retained; the final checkpoint has 1,526 weights versus 1,527 before Sleep. This is a separate measure from a sealed exam, and we do not publish its prompts or answers. Across the set, 25 surviving keys were added and two prior keys disappeared; these are checkpoint differences, not all attempted births or prunes.

## Front-loaded multibyte questions

Set 1 presented 100 exact-repeat prompts, each containing four Unicode characters totaling ten UTF-8 bytes, in mixed order; 75 began with a non-ASCII character. Set 2 presented 100 prompts beginning with non-ASCII characters and ending with single-byte answers plus punctuation. For example lesson 13 was “,¨믻🧳” (input bytes include 2C, BB, EB), lesson 11 “ᚲ𓎹iź” (contains B2, B9, 69), and lesson 148 “ꜰݼ𱅩 V?” (contains DD, B0, 56). Those inputs overlap H1, H5 and H59 pathways. Repeated UTF-8 bytes create many shared learning opportunities while the target position varies. This is consistent with emerging reuse of recurrent paths; it does not prove front-loading caused better generalization. A matched curriculum with reordered prefixes and held-out target positions is the next causal test.

## Earlier observations through 900

### H1

Born Sleep 100; comma (44), BB (187), EB (235) inputs; comma output and self-loop. No cross recurrence at 900. Self-loop 0.385033. Candidate for recruitment; test if earlier bytes predict different later targets.

### H5

Born Sleep 100; i (105), B2 (178), B9 (185) inputs; E1 (225) output, self-loop 0.334656. No cross recurrence at 900. Its shared UTF-8 byte inputs offer a different possible context route; test rather than force connections.

### H59

Born Sleep 200; V (86), B0 (176), DD (221) inputs; V output, self-loop 0.365463. STOP edge born lesson 453 (0.015822 at 900). Still no cross recurrence at 900; potential bridge from prefix context to other hidden channels.

### H8 and H9

Both born Sleep 100. H8 gained outgoing cross-links in Sleep 300 (H8→H9 and H8→H69); H9 acquired outgoing cross-links in Sleep 700. H48→H9 is −1.082316 at 900. Candidate context selection/competition; measure ablations and changed target positions.

### H65

Born Sleep 200 with F0 output and space/9D/AD inputs; linked to H3/H7/H8/H9 and others during Sleep 300. Self-loop +1.064641, space→H65 −0.779488 at 900, and negative STOP output. Shared recurrent hub can support or compete with other routes; monitor saturation and premature STOP.

### STOP / EOS

88 learned output pathways target action 256 (85 positive, 3 negative). This is not a byte or guaranteed termination. The model needs to learn both when to write and when to stop. Signed weights are not proof of inhibition/excitation absent activation and intervention.

191 of 220 channels have no cross-channel recurrence at 900. [Structured data](https://myzeddy.neocities.org/data/research/zeddybase-journal.json).
