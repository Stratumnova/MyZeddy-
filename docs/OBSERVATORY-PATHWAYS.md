# Reading the MyZeddy Observatory

The Android engine operates on raw UTF-8 bytes. Each allocated scalar weight belongs to a directed edge, identified by its family and source/target indices. The engine adds direct and hidden-output contributions into logits; hidden units combine input and recurrent contributions through tanh. A softmax compares 256 byte outputs plus STOP (256). The graph shows allocated weights, not live activations.

## Pathway families and output actions

### Direct · d:b:y

- **Flow:** Current byte → next-output score
- **Example (illustrative):** `d:65:66` — Reading A (65) contributes to the score for B (66) with no hidden-state step.
- **What to look for:** Compare competing outputs for the same source byte; repeated dominance may signal a last-byte shortcut. Test the same final byte with different preceding context.

### Input · i:b:j

- **Flow:** Current byte → hidden node
- **Example (illustrative):** `i:32:65` — A space (32) contributes to hidden node H65 before its tanh activation.
- **What to look for:** Look for multiple byte inputs feeding a node and changes across checkpoints. A shared node is possible reuse, not proven comprehension.

### Recurrent · r:k:j

- **Flow:** Previous hidden state → next hidden state
- **Example (illustrative):** `r:9:65` — The previous activation of H9 contributes to the next activation of H65. r:65:65 is a self-connection.
- **What to look for:** Look for old-to-new connections, self-loops and changes across lessons. Recurrence can carry context forward, but strong loops can also reinforce repetition.

### Output · o:j:y

- **Flow:** Hidden activation → next-output score
- **Example (illustrative):** `o:65:77` — The current activation of H65 contributes to the score for M (77).
- **What to look for:** Look for several outputs sharing a hidden node, competing scores, and whether correct answers improve when context changes.

### STOP · target 256

- **Flow:** Direct or hidden → end-of-answer score
- **Example (illustrative):** `o:65:256` — STOP is a learned output action, not a UTF-8 byte, character, punctuation mark or extra hidden node.
- **What to look for:** Compare complete answers, empty or premature STOP, and runaway output. A strong STOP pathway can help termination or cut off answers too early.

### Browser feature · b:f:y

- **Flow:** Browser-only feature → output score
- **Example (illustrative):** `b:321:66` — The separate browser lab uses a small feature-based educational model, not the Android recurrent engine.
- **What to look for:** Do not compare its b weights to Android d/i/r/o counts or infer Android learning from its results.

## Weight values

- **Positive (+):** Adds a positive contribution for a positive source activation; for direct/input edges, the active byte supplies the contribution.
- **Negative (−):** Subtracts for a positive source activation; hidden activations can themselves be negative, reversing the sign of recurrent and output contributions.
- **Zero or near zero:** Allocated but currently small in magnitude; an exact zero contributes nothing, and a missing edge is not an allocated weight. A small weight can still matter in combination.
- **Magnitude |w|:** Larger absolute value means stronger potential contribution, not higher confidence, correctness, reward, or guaranteed importance. Hidden activation and competing output logits matter.
- **Birth, change and pruning:** A new key means an allocated edge appeared between included snapshots; a changed value means adjustment. A missing key at a later committed snapshot may indicate removal. Neither a new nor a stronger edge proves learning.

## How to interpret a scan

1. **Start with Brain census:** Compare committed checkpoints: total allocated weights, positive/negative/zero counts, width (hidden units), pathway families, STOP edges, and any reported metrics. Width is not weight count.
2. **Read byte coverage and characters:** UTF-8 uses one to four bytes per Unicode code point; some displayed emojis contain several code points. Shared bytes do not imply shared meaning. Exposure, observed output and mastery are different; missing data is not zero.
3. **Follow individual weight history:** Filter by exact key, such as r:65:65, and compare values at included checkpoints. The graph uses mint for nonnegative weights and red for negative weights (selected edges are white); thickness and opacity reflect magnitude, not activation.
4. **Look for useful reuse vs. sticky pathways:** A node connecting several inputs or outputs, or a new link between old nodes, is structural evidence of sharing. A repeated output across unlike prompts, premature STOP or runaway generation can reveal interference. Compare matched prompts and byte-position accuracy before calling reuse beneficial.
5. **Read Sleep and exams together:** Sleep rehearses selected lessons and may trial growth, corrections or removals under retention checks. A trial is not a committed change. Compare before/after accepted checkpoints and autonomous exact answers, first-byte and position results if available, termination, and independent sealed exam aggregates. Loss improvement alone does not prove better answers.
6. **Know what the export can show:** Only included checkpoints, telemetry and observations can be inspected. A weight is not a stored word or one lesson; many lessons can influence it and many weights can influence one answer. To establish causal impact, use controlled counterfactual tests on isolated copies. Do not infer lesson-to-weight attribution solely from a graph or changed weight.

The examples are illustrative identifiers, not claims about a particular Zeddy's current checkpoint. The Observatory is read-only and local to your browser. See [Architecture](ARCHITECTURE.md) and the [live Observatory](https://myzeddy.neocities.org/observatory.html).
