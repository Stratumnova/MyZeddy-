# Control reference · 0.3.1

Controls appear when available. Use ? for Help and ↻ to refresh.

## MyZeddy

### Home • Your next step

| Control | What happens |
|---|---|
| Hatch Zeddy / Hatch | Review the starting conditions and create a fresh learner at zero learned weights. This does not teach a lesson. |
| Choose a learning path | Generate lessons and an independent exam in either app. Appears after hatching when the plan and draft are empty. Finish or export existing work first. |
| Subject / Optional lesson seed | First steps begins with copies like a → a. Letters and numbers adds cues. Symbols copies punctuation. Unicode uses two and three byte characters. Emoji uses four byte characters. Heavy front load rotates four symbols totaling ten bytes. Shared pathways alternates a target at the end and one byte back. Short words copies two or three letters. Mixed practice combines the eight paths. Blank selects a random lesson seed. The same seed needs the same history and version to repeat a set. |
| Preview lessons / Review lessons | See the proposed material before saving. Changing the seed changes the sample. A lesson seed is separate from the model starting at zero weights. |
| Seal and queue | Prepare 100 lessons in four packets of 25, seal 100 separate exam prompts and attach the exam. Training remains stopped. |
| Review next set in Workshop / Open Workshop | Inspect the plan in the matching edition. A queued set is still editable. |
| Release next reviewed set / Authorize / Release | Grant time-limited local permission if requested, then commit the reviewed set. Check the count and exam first. Release alone does not run it. |
| Review current set | Inspect the released material. Check the active range before starting. |
| Start training / Resume training / Confirm | Start the released lessons or continue saved progress. Confirm only after reading the scope. A set normally ends with Sleep, when Zeddy can revisit earlier lessons. |
| Stop + save / Stop now | Stop + save requests a safe stop. Stop now can replay uncommitted lessons on resume. Wait for the saved checkpoint before closing or changing a plan. Leaving the screen alone does not stop background work. |
| Review waiting Sleep | Inspect the pause before consolidation and decide whether to continue. Changes from a Sleep trial may be rejected. |
| Hold next queued run / Keep queue on hold | Prevent automatic advance after the current set. Use Stop to interrupt current training. |
| Status / ↻ / Try again | Read stage and timing, refresh saved progress or retry a connection. Estimates use recent 25-lesson intervals and past Sleep times. Until there is a local Sleep sample the final interval is estimated at 5.8 ordinary intervals from a reference run. The range is approximate. Speed changes with device, material, history and replay. |

### Chat and Brain

| Control | What happens |
|---|---|
| Chat / Send / Clear chat | The latest 100 exchanges stay on your device until cleared. History is display only. Send your prompt to the current learner. Early answers may be empty, repeated or incomplete. Asking is separate from adding a lesson. |
| Brain / View pathways | View characters, UTF-8 bytes, incident counts and hidden hubs. Raw edge weights retains the paged list. Direct links connect bytes, hidden channels combine signals and recurrent links carry information between steps. A connection alone cannot prove a correct answer. |
| Next page / Back | Move through a long list or return to the prior view. Android Back also returns to the preceding screen. |
| Export X-ray | Choose Brain inventory for counts, Pathways for edges, Characters for byte coverage, Training answers for responses, Sleep events for replay, Checkpoint history for changes or Exam aggregates for held-out scores. |
| Export Observatory scan ZIP / Metrics only / Include lesson text | Create a portable scan. Use metrics for sharing. Including lesson text can expose private material. Review before sharing. |
| Open Observatory / Open Zeddy Observatory | Open the browser viewer. Choose your exported scan to replace the example. Opening the page does not upload your learner. |
| Save run report / Save pre/during/post report | Choose Before run, During run for the latest committed save, or After run for the final report. Save a copy using Android’s file picker. |
| Review exam results | Inspect held-out performance. Compare first byte, whole answer and stopping separately. A correct first byte can still lead to a wrong answer. |

### Settings and recovery

| Control | What happens |
|---|---|
| Settings / Save settings / Review owner authorization | Inspect preferences and last changes, save edits or check current authorization. Authorization is local to the device. |
| Choose shared folder / Shared MyZeddy folder / Choose another location | Grant access to a folder for exports, use that folder or pick another destination. Private model data stays in the app unless exported. |
| Create private backup / Restore reviewed backup | Save a recovery copy or inspect an archive before restoring. Protect this file like your lesson history. |
| Archive current and restore / Confirm recovery | Preserve the present state and replace active data with the reviewed recovery copy. Verify the selected version first. |
| Review rollback / Save number / Return to / Archive and roll back | Select an earlier save, check which later work will leave the active history, archive it and return to that checkpoint. |
| Check interrupted rollback / Cancel an interrupted launch request | Inspect an unfinished rollback or clear a pending launch. Neither is the ordinary stop button. |
| Review sealed exam recovery / Recover missing exam evidence | Check missing evaluation records and confirm the proposed recovery for the saved run. |
| Wipe MyZeddy / Wipe private data | Reset private app data after a warning. Make a backup first. Separately exported files may still exist. |
| View hardware guards / Review or adjust hardware guards / Save | Set optional limits for thermal state, battery level and temperature, available RAM, storage and eligible CPU cores. Cooldown controls when work can resume. Check enabled switches before saving. |
| Developer Options / View current engine settings | Reveal advanced controls and inspect active values. Defaults are sufficient for guided practice. |
| Set stop checkpoint / Clear stop request | Plan a stop at a multiple of 25 at or above the current save or remove that request. Clearing does not start a run. |
| Pre-Sleep pause on or off | Toggle whether training waits for review before Sleep. Read the proposed change before confirming. |
| Adjust stop_share / space_share | Change the allowed share for stop or space. These are separate targets. A space is a byte and stop ends an answer. |
| Adjust reward_step_pct / steep_hit_points / steep_hit_cap_per_set | Change the reward step percentage, the point setting for steep hits or their per-set limit. Record prior values before comparing experiments. |
| Allow +50, +200 or +500 growth / Review use-rule pruning | Approve only the displayed growth increment. Confirming pruning schedules a check on next start that may remove weights under the protection and retention rules. Inspect the proposed limits before confirming. |
| Watch pathway add / remove | Add or remove a connection key from monitoring. Removing a watch leaves the weight intact. |
| Intervention and rollback explained | Read the consequences of manual changes and returning to a checkpoint before intervening. |
| Check embedded runtime / Check foreground service / Service diagnostic result / Refresh diagnostics | Check packaged components or test Android background service availability without training. Refresh to see new results. |
| Connect local assistant (15 min) / Connect | Enable a temporary local connection only for an assistant you trust. This is optional. |
| Connection status / Copy credentials / Disconnect assistant | Inspect availability, copy sensitive access details for the trusted client or end access. Never post credentials. |
| Review assistant suggestion / Discard assistant suggestion | Read a proposed change before acting or remove it without applying it. |
| Check for updates / Third-party notices | Visit the release information or read bundled licenses. Updates require Android installation. |

## Workshop

### School and Lessons

| Control | What happens |
|---|---|
| School / Open MyZeddy to hatch / Open MyZeddy / Return to Zeddy | Go to the planning overview or the matching learner for hatching, releasing and running. Workshop edits the plan. |
| Choose a learning path / Preview lessons / Seal and queue | Use the same nine paths described under MyZeddy. This handles the exam too. Return to MyZeddy to release the set. |
| Lessons / Add lesson / Copy one character exactly | Enter a question and expected answer or use a single character as both. Check spaces and punctuation before adding. |
| Load optional starter character set / Load | Bring starter material into the editor. Review the draft before accepting any replacement. |
| Generate checked questions / Check preview | Choose digits, arithmetic, letters or mixed basics. Review the exact draft. Byte drills remain optional. Use the guided path for an automatically attached exam. |
| Import Markdown lesson pack / Export draft as Markdown / Export lesson pack | Read a compatible lesson file, save editable text or export the pack. Exports leave the draft in place. |
| Review / Packet 1–4 / View questions | Inspect each group of 25. Check that each expected answer matches the question, including capitalization. |
| Add from Review / Edit / Save / Delete | Add from Review opens the completed draft for queuing. Edit changes a row, Save keeps the edit and × or Delete removes a lesson. Review again before queuing. |
| Validate draft / Add complete set to queue | Check the draft against app rules, then add the finished 100 lessons to upcoming runs. |

### Sealed exams

| Control | What happens |
|---|---|
| Sealed exams / Sealed exam library | Open exam tools or browse saved exam names. Keep test prompts out of lessons and replay. |
| Add one exam question / Make or edit exam in bulk | Enter an individual test item or review several together in a private draft. |
| Generate exam · RNG + rules / Import exam JSON | Create randomized test items or load a compatible exam file. Random generation can produce different results each time. |
| Review private draft / seal / Seal | Review the test before locking it. Sealing separates it from ordinary lesson editing. Assign it to the intended set. |
| Assign exam in Workshop queue / Choose sealed exam | Pick the exam by label for that run. Confirm the assignment on the queue card. |

### Queue and Settings

| Control | What happens |
|---|---|
| Queue / Review the set / Export set | Inspect upcoming runs in order, open their lesson details or save a separate copy. |
| Move earlier / Move later | Move a planned set one position. Recheck the order and exam assignment afterwards. |
| Remove / return to draft / Return to draft / Archive | Take a planned set out of the queue for editing or archive the plan. Check for an existing draft before replacing it. |
| Recheck entire queue | Validate planned sets together after edits or changes in order. This does not start training. |
| Choose advance mode / Review first / Sequential after checks | Require a decision between sets or permit checked runs to follow one another. Each 100 retains its own Sleep. |
| Review automatic sequence / Arm reviewed sequence / Arm sequence | Read the exact sets covered before enabling automatic continuation. Use Hold to prevent the next launch. |
| Release next reviewed set | Open MyZeddy to complete release under the learner’s local controls. |
| Back up or restore in MyZeddy / Manage connection in MyZeddy / Wipe MyZeddy (open app) | Switch to the learner for sensitive controls. Opening it does not itself restore, connect or erase. |

### Both apps • Help and appearance

| Control | What happens |
|---|---|
| ? / Zeddy101 help / Read Zeddy101 / Zeddy101 exam help | Open in-app help. The exam section explains independent testing. Close with ×. |
| Button guide / Technical guide on GitHub | Open this reference at the matching app or read the Markdown version on GitHub. |
| Install or update / Questions and email support / Open Zeddy101 website | Open downloads, choose an email topic in FAQ or read the beginner guide in your browser. |
| Choose emojis / Personalize in MyZeddy / Choose / Emoji kitchen / Browse first emoji / Browse second emoji / Select | Before hatching, choose a single symbol or combine a pair for appearance. Avatar and menu choices do not train the model. |
| Copy pair as text / Save PNG | Copy the two characters or save the rendered image. Text and pictures are different formats. |
| OK / Understood / Close / Cancel / Confirm | Dismiss a message, abandon the proposed action or accept the specific action described in the dialog. Read destructive warnings before confirming. |

## Answer cutoff

In MyZeddy Settings between runs, hold automatic progression and choose Auto, Manual or Fixed. Auto uses the longest target in the released curriculum plus extra characters, within your minimum and maximum. Manual applies through the next normal set completion and then returns to Auto. Fixed persists. Each field accepts 1–512, with zero also allowed for extra. A low ceiling can prevent valid answers. Larger values can increase Sleep time. Settings are device-local. A forced cutoff never earns STOP.
