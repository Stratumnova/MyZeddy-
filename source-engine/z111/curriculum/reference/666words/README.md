666words - prototype line. Simple 'see spot run' Zone 1 story, closed word list capped at 666.
Started 2026-12-10. Many prototypes expected; nothing here is final.

RULES (agreed)
- Zone 1 words list = max 666, own folder lists/zone1.txt. Frozen 5N lists are not changed.
- Plain short sentences. MA/R weight comes from events, in plain words. Lore rules apply (no sexual, no nudity, no self-harm, nobody under 21, no real people, 'hell' not 'hall').
- Tense by line type: narration = present only; dialogue = present, 'will' for about-to, rare would/could/might/should (max 1 per scene, real threat/order only), rare was/were/had/did (max 1 per scene, as proof); confession = present habit, past allowed.
- 'can' = present ability with something visible. Adjective forms (broken, burnt) are free but each takes one list slot.
- Checker applies rules per line type, flags and names the broken rule; judgement calls go to the user.

PLAN OF NODES (idea): shared trunk on the 666 list + three line-type writers (action/narration, confession, threat/order), script engine + number log around them, reader node outputs ids only.
FROZEN BEFORE THIS: /var/local/pit/lab/frozen/ring_run1_oldnames, ring_run2_freshnames (read-only).

## Built 2026-12-10 (nothing training)
- lists/symbols.txt (74 symbols/controls, separate from the 666), checks/lexicon.py (audit/enc), checks/check_scenes.py (closure + tense by line type)
- trainer666.py CONFIG.json (organs switch on/off in config), baseline666.py CONFIG.json (same trunk/data/seed, organs off)
- smoke data checks/toy_make.py is random words, not a corpus. Smoke run: runs/smoke.cfg.json (150 steps, ~1 min)
- window: window/serve.sh, then open http://127.0.0.1:8666/window/ ; reads status.json every 5 s
- Dell: not reachable yet (route goes through the Toshiba)
