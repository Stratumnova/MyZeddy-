# Connect an assistant to MyZeddy
MyZeddy 0.2.6 Seed 0 edition — manual owner-confirmed learning controls. No outside assistant is necessary; see Zeddy101 in the app.

## Easiest: no connection needed
1. Install MyZeddy, then Zeddy Workshop. Both use the same private on-device brain.
2. In MyZeddy choose Home > Save run report (Before, During or After), or Export X-ray. Save the Markdown file.
3. Upload the file and AI-HANDOFF.md to GPT or Claude. Ask for a comparison, pathway scan, EOS analysis or suggestions.
4. For lesson suggestions, export a sample lesson pack from Workshop. Ask the AI to return Markdown in the same exact format.
5. Import the draft in Workshop. Check the rows, validate against the saved curriculum and sealed exam catalog, then review the four 25-lesson packets. An import never starts training.

## Optional direct local connection
1. In MyZeddy Settings > Assistant connection, choose Connect local assistant (15 min).
2. The app displays the URL and temporary Bearer token. The listener binds only to 127.0.0.1:18765. Do not post the token in a public chat or expose the port to the internet.
3. In a locally running MCP-capable client, configure a Streamable HTTP connection to http://127.0.0.1:18765/mcp with header Authorization: Bearer YOUR_TEMPORARY_TOKEN. The client must support custom headers and MCP 2025-03-26. PIT can connect using a Python HTTP client on the same phone; individual cloud product connectors need their own authenticated relay.
4. For a trusted desktop client on a development device, optional USB debugging and adb forward tcp:18765 tcp:18765 can forward that desktop's local port. Do not enable debugging solely to use MyZeddy. An ordinary cloud chat cannot reach a phone's localhost. A separately audited, authenticated client-side relay/connector is required for cloud access; none is bundled or necessary for manual file exchange.
5. Optional PIT or desktop loopback CLI: run `python3 Tools/assistant_client.py list`, `python3 Tools/assistant_client.py call status` or `python3 Tools/assistant_client.py propose stop`. It prompts for the temporary token without echoing. Proposals are not commands; review in MyZeddy.
6. Use Disconnect assistant when done. Token expires in 15 minutes and the local listener shuts down. Starting a new session makes a new token.

## What the tools expose
- status: run identity, committed checkpoint, pending Sleep, launch state, dependency versions.
- run_report: pre/during/post Markdown report.
- xray_history: verified checkpoint timeline.
- xray_weight_history: trace an exact pathway key across verified saves.
- xray_brain / xray_pathways: paginated brain inventory, weight signs, families, EOS edges; select save or node.
- xray_characters: UTF-8 exposure and byte connections, not proof of mastery.
- xray_answers: trained questions, autonomous answer bytes, EOS versus cutoff, teacher-forced bytes and EOS margin.
- xray_sleep: active trial telemetry, separately labelled from committed weights.
- xray_exam: aggregate scores only, never sealed questions or answers.
- talk: read-only generation; sealed questions refused.
- propose_control: an assistant can suggest engine controls, release, sequence holds/arms, rollback, exam recovery, draft imports/generation, and queue changes; MyZeddy rechecks the selected operation and presents an owner confirmation. It cannot execute them. Review the suggestion in MyZeddy and independently confirm the engine's fresh approval. Discard anything unexpected.

## Safety and learning controls
Manual training and release require separate explicit local owner confirmations. Automatic progression is held. The local endpoint cannot execute shell commands, write weights, start training, release curriculum, reveal sealed questions, apply rollback, wipe the applications, or access arbitrary files. The exact NumPy 2.2.4 APK and no-training control fixtures pass. Foreground service diagnostic and recovery fixtures do not execute training. Only the owner can authorize and start Seed 0 in MyZeddy. No account or AI connection is required to use the two apps. The optional shared folder is for reports, imports and exports, not the live brain.
