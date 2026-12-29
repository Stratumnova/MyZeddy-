# Zero-weight AI training verification

Install Python and NumPy, obtain the source at the pinned GitHub revision, then run python3 docs/verify_zero_weights.py source-engine from the repository root. The test verifies the three source hashes, uses a disposable temporary directory, checks an empty forward pass and gradients, grows a direct a-to-a edge and a two-edge hidden path, verifies rejected zero-learning-rate growth leaves no arrays, checks the ceiling, and verifies exact checkpoint restoration. No live model is touched.

[Source at pinned revision](https://github.com/Stratumnova/MyZeddy-/blob/0bb5725236ef56b669cf42e81ece1d01c09f283c/source-engine/src/core/raw_sparse_engine.py) · [Test](verify_zero_weights.py.txt) · [Recorded JSON](https://myzeddy.neocities.org/data/research/zero-weight-proof.json)

## a → a experiment

| Stage | Learned weights | Hidden width | Adam arrays | Loss |
| --- | --- | --- | --- | --- |
| Cold | 0 | 0 | 0 | 5.545177444480 |
| First accepted grow | 1 | 0 | 2 | 5.543689144687 |
| Second accepted grow | 3 | 1 | 6 | 5.542201603071 |

d:97:97 = 0.001494140625; i:97:0 = 0.03865400235422998; o:0:97 = 0.03865400235422998. The two-stage trial-and-commit test did not demonstrate autonomous STOP or generalization. It demonstrates learned allocation and a lower teacher-forced loss for a single raw byte target.

Cold archive: meta only. Grown: three learned arrays, six Adam arrays, meta. Rejection, ceiling and exact restore passed.

## Owner checkpoints

| Checkpoint | Weights | Hidden width | Adam arrays | SHA-256 |
| --- | --- | --- | --- | --- |
| 0 | 0 | 0 | 0 | dd3827a45a83aee2dc381d21b2f59cc632f9a70b8d62d97866f0c7820b8b88ab |
| 100 | 160 | 10 | 320 | d2ddd598ca08cb6fadee888d4e97e6f4f68046293afced90aefb6472d7fc4f03 |
| 900 | 1526 | 220 | 3052 | 7aa4cb11bd3cfa9cadb47b518cb8ad70b9a3eee115044d462019dc90cc0920fd |
| 1000 | 1617 | 220 | 3234 | fa2a6e400dea441634c8835d2c5f379a57548199fa89ddeedfa4dcf6a5050ab5 |
| 1075 | 1649 | 220 | 3298 | 8e9929c57b0425fa2ce68d466bb1ff543553b3513b2955d15e5de1ed7d21ff21 |

The public engine starts with an empty learned-edge dictionary, not a dense zero-filled tensor. The byte alphabet, mathematical rules, width counter and growth budget exist before learning; this is not zero software, zero memory or proof of intelligence. The base engine uses 256 byte values; the Android CompletionBranch adds a learned STOP action (256), giving 257 actions. Core growth adds edges; pruning is performed by surrounding governance. No independent replication is claimed.
