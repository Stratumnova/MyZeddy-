# Hardware guards — MyZeddy 0.2.5

Android 10 (API 29) or later, ARM64. Android 14 ARM64 is the validated device configuration. Android continues to apply its native thermal, power, memory and process protections. MyZeddy does not change OS settings, require root, or prescribe universal thresholds.

Open MyZeddy > Settings > Hardware guards. Workshop can view the same settings; edit them in MyZeddy. All custom limits and automatic cooldown resume are OFF on a fresh installation. Numbers shown while off are editable suggestions, not enforced limits. Changes are permitted only when the engine is stopped and the queue sequence is held. Readings are collected from standard Android APIs; an unavailable enabled reading refuses learning rather than guessing.

| Optional guard | Adjustable value | Behavior when enabled |
|---|---|---|
| Android thermal status | 1–3 | Stop at or above selected severity |
| Battery charge | 1–100% | Stop at or below selected minimum |
| Battery temperature | 25–50°C | Stop at or above selected maximum |
| Available RAM | 64–32,768 MiB | Stop below selected minimum |
| Free private storage | 64–262,144 MiB | Stop below selected minimum |
| Eligible logical CPUs | 1–256 | Restrict worker affinity to that many actually eligible CPUs; refuse unavailable count |
| Cooldown resume | 10–1,800 s stable; 1–120 min maximum wait | Optional wait within an already authorized running foreground worker |

The worker checks enabled limits at lesson boundaries (and before resuming Sleep). A guard cannot interrupt an individual atomic learning operation. When cooldown resume is off, learning stops and the last committed checkpoint remains intact; uncommitted work may replay. When on, a limit reached during an existing foreground run pauses it, waits for all enabled readings to remain acceptable for the selected stable period, and then continues. Missing readings, owner stop, expired authorization, timeout, or unavailable CPU allocation refuse further learning. Startup limits refuse rather than scheduling a future launch. No automatic birth, reboot restart or unattended launch.

Default CPU affinity is unchanged, allowing Android scheduling. The numerical runtime keeps one BLAS thread for reproducibility. Hardware preferences are device-local and excluded from brain backups or Observatory scans; the Wipe operation clears them. The Settings dialog displays live readings, last guard state and reason. No weights or training rules are modified by changing these options.
