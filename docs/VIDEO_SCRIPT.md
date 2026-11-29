# OPD Setu walkthrough video: script (target 2:45, hard limit 3:00)

Positioning: lead with what happens before and after the consultation. Interpretation is one beat, not the headline. Every claim below matches what the app does today, and every beat below works when recorded in this order.

## Before you record

1. **Reset to a clean desk.** Run `docker compose down -v && docker compose up` and wait for the healthcheck. **`down -v` deletes the `opd_data` volume: every demo session, token, grievance and recorded clip is gone.** That is what you want, so Paati gets token GM-001 and the desk starts empty. (Port 8000 busy? Prefix both commands with `HOST_PORT=8080` and use http://localhost:8080 below.)
2. Open `http://localhost:8000` in **Google Chrome** (not 127.0.0.1, not a LAN IP). Allow the microphone for localhost once.
3. On `/desk`, click **Enable alarm sound** first. The red-flag alarm only plays after this click.
4. On `/board`, click **Click to enable sound**, and turn the speakers up (or record system audio for that beat).
5. Tabs, in this order:
   - `/kiosk`: the **live-mic** Paati session (Tamil). This is the one session that records clips, so it drives the summary play buttons and the teach-back.
   - `/kiosk?sample=chestpain_ta`: red-flag stop.
   - `/doctor/general`: queue, summary, prescription, trace.
   - `/desk`: alerts, grievances, agent trace.
   - Second window, side by side: `/kiosk?sample=toothache_hi`, `/doctor/dental` and `/board` for the board beat.

## Beat sheet

| Time | On screen | Narration |
|---|---|---|
| 0:00-0:20 | **Live mic**, `/kiosk`, Tamil. Paati holds the button and says "ரெண்டு நாளா காய்ச்சல், தலை சுத்துது" (fever for two days, dizzy) and that she takes a sugar tablet. Read-back is spoken with "2 days". She says "இல்லை, நாலு நாள்" (no, four days). Only the duration changes, highlighted. Token card: General Medicine GM-001, spoken in Tamil. Use hard cuts: the full intake takes longer than 20 s. | Silent first 5 s so her voice opens the video. Then: "This is Paati. She is seventy-two and speaks only Tamil. She talks once, Setu reads it back, she corrects one word, and she hears her token." |
| 0:20-0:36 | Same live session, still on the token screen: scheme check ("may be eligible", helpline 14555). Then she speaks a pharmacy grievance ("pharmacy-la maathirai illa"). Completeness prompts ask for missing details; the filing shows `OPD-GRV-2026-...`. | "While she waits, Setu checks scheme eligibility honestly: cover is for admission, not OPD visits. A spoken complaint becomes a complete grievance with a reference number." |
| 0:36-0:50 | `/kiosk?sample=chestpain_ta`: chest pain and breathlessness. The screen turns to "Go to Counter 1 now". Cut to `/desk`: the red-flag card arrives with the alarm tone. | "Chest pain is never queued. She is sent to Counter 1 and staff get an alert. Plain rules decide. A model can add a flag, never remove one." |
| 0:50-1:10 | `/doctor/general`: click **Call next** (calls Paati's live session). One English screen: complaint, duration (4 days), medicines, allergies, flags. Click the play button beside complaint and duration; Paati's own Tamil plays. | "The doctor sees one English screen: complaint, duration, medicines, allergies, flags. Each line plays her own recorded words, so the evidence is hers, not invented notes." |
| 1:10-1:34 | **Prescription** tab, enter exactly: Medicine `Metformin 500 mg`, Dose `1 tablet`, **Morning on, Noon off, Night on**, **After food**, Days `3`. Press **Approve and send to patient**. Cut to the live kiosk: Tamil instructions are spoken. **Wrong answer first**, spoken into the mic or typed in the kiosk **Type instead** box: "காலையில மட்டும், சாப்பாட்டுக்கு முன்னால" (only morning, before food). It is flagged and re-explained slowly. **Then the right answer**: "காலையிலும் இரவிலும் சாப்பாட்டுக்குப் பிறகு, மூணு நாள்" (morning and night, after food, three days). It passes. | "The doctor approves the plan. Setu explains it in Tamil and asks her to say it back. Rules check her answer. A wrong answer is re-explained and flagged. A right one passes." |
| 1:34-1:46 | **Separate take, second window.** Run `/kiosk?sample=toothache_hi` until token DN-001 appears. Then click **Call next** on `/doctor/dental` with `/board` visible beside it: the call is announced in Tamil, Hindi and English. | "The waiting-hall board calls each token aloud in Tamil, Hindi and English, so nobody misses their turn." |
| 1:46-2:00 | `/desk`, **Agent trace** panel: IntakeAgent, RedFlagGate, FollowUpPlanner, TriageAgent, SummaryAgent, TeachBackAgent, each with provider, rules or LLM, and latency. | "Agents listen and propose. Rules decide. The doctor approves. The trace shows every step: which agent, rules or model, and how long." |
| 2:00-2:10 | 10-second screen capture of building with Wispr Flow: dictating a prompt or spec into the editor. | "We built it by voice with Wispr Flow and AI coding tools; Wispr Flow is not a runtime dependency." |
| 2:10-2:32 | Terminal: `git clone ...`, `docker compose up`, build finishes (speed up the wait); open http://localhost:8000. Banner reads "Running without API keys — browser speech + rules". Click **Try Paati's visit**. | "Judges run it with one command and no keys: browser speech, a rules engine and offline Piper voices. Add a Sarvam, Gemini or OpenAI key and the same flow gets better speech and wording." |
| 2:32-2:45 | Home page with the safety footer; end card: repo URL. | "OPD Setu does not diagnose or prescribe. It is a research prototype, not a medical device, and its Tamil and Hindi wording still needs native review." |

Narration is about 260 words for 2:45 (about 95 words a minute, with silent stretches). Speak slowly. If the cut runs over 2:50, shorten the board beat to the Tamil announcement only.

## If a live take fails

- **Speech misheard in the intake:** type the same Tamil lines in the kiosk **Type instead** box. Typed turns have no clip, so only the spoken lines get a play button. Keep at least the complaint spoken.
- **No working mic at all:** `/kiosk?sample=paati` runs the intake (read-back "2 days", correction to 4, GM-001). It records no audio, so **the play-button beat cannot be shown**, and it auto-plays only the correct teach-back answer, so **the wrong-answer moment cannot be shown** either. Drop those two moments rather than fake them.

## Honest-claims checklist (say nothing beyond this)

- No accuracy numbers, no "works in N languages", no pilot or hospital endorsement.
- Scheme lookup and grievance register are mock connectors. Do not say "filed with the government".
- The play buttons exist only for answers recorded with the microphone.
- Wispr Flow was used for building, not inside the product. **Keep the 2:00 Wispr beat only if you really recorded yourself building with Flow; otherwise cut it and say nothing about Flow.**

## Recording checklist

1. **Setup**
   - [ ] macOS screen recorder (QuickTime Player > New Screen Recording, or Cmd+Shift+5) at 1080p, system audio off, mic on for narration. Record narration cleanly, or record the screen first and voice over after.
   - [ ] Google Chrome only (browser speech needs Chrome and internet). Close other tabs, hide the bookmarks bar, zoom 100%, turn on Do Not Disturb.
   - [ ] Clean desk: `docker compose down -v && docker compose up` (deletes the demo data volume), wait for the healthcheck.
   - [ ] Mic allowed for localhost; desk **Enable alarm sound** clicked; board **Click to enable sound** clicked.
2. **Takes, in this order**
   - [ ] Take A, live mic: Paati intake, civic step while she waits, chest-pain sample with the desk alert, doctor **Call next**, play buttons, prescription, teach-back wrong then right, desk trace.
   - [ ] Take B, second window: `toothache_hi`, then **Call next** on `/doctor/dental` with `/board` visible.
   - [ ] Take C: the Wispr Flow clip (10 s, dictating into the editor).
   - [ ] Take D: the `docker compose up` terminal (say "about 1–2 minutes on first build").
   - [ ] Re-check the final cut: under 3:00, readable text, no API keys or personal data on screen, banner visible in the `docker compose up` beat.
3. **Upload:** export MP4, check it plays with sound, and confirm it matches the submitted link and the repo README.
