# OPD Setu walkthrough video: script (target 2:55, hard limit 3:00)

Positioning: lead with what happens before and after the consultation. Interpretation is one beat, not the headline. Every claim below matches what the app does today.

## Beat sheet

| Time | On screen | Narration |
|---|---|---|
| 0:00-0:22 | Chrome at `/kiosk`, Tamil. Paati (live, hold-to-talk) says in Tamil: fever, dizziness, sugar tablet. Read-back appears and is spoken in Tamil with "2 days". She says "illa, naalu naal". Only the duration changes, highlighted. Token card appears: General Medicine, spoken in Tamil. (Fallback: `/kiosk?sample=paati`.) | Silent first 5 s so her voice opens the video. Then: "This is Paati. She speaks only Tamil. She talks once. OPD Setu reads it back, she corrects one word, and she hears her token." |
| 0:22-0:38 | `/kiosk?sample=chestpain_ta`: she says chest pain and breathlessness. Screen turns to the emergency stop: "Go to Counter 1 now". Cut to `/desk`: red-flag alert card with alarm tone. | "If she says chest pain, nothing is queued. Intake stops, she is sent to Counter 1, and staff get a handoff card. That decision is plain rules. A model can add a flag. It can never remove one." |
| 0:38-1:05 | `/doctor/general`: click **Call next**. One-screen English summary: complaint, duration (4 days), medicines, allergies, flags. Click the play button beside complaint, duration and medicines; Paati's own Tamil plays. | "The doctor sees one English screen. Every line has a play button: her own words are the evidence, not invented notes. This needs a live-mic session, since scripted samples record no audio." |
| 1:05-1:25 | Same console, **Prescription** tab: enter Metformin, morning and night, after food, 3 days. Press **Approve and send to patient**. Cut to kiosk: Tamil instructions are spoken and she is asked when she will take it. She answers wrongly; flagged and re-explained slowly. She answers correctly; passes. | "The doctor approves every line. Setu explains it in Tamil from templates, then asks her to say it back. Rules check her answer. A wrong answer is re-explained and flagged to the doctor. A right one passes." |
| 1:25-1:37 | `/board` (sound enabled). Token call appears; announced in Tamil, then Hindi, then English. | "The waiting-hall board calls her token in Tamil, Hindi and English." |
| 1:37-1:55 | Kiosk civic step: scheme check ("may be eligible", helpline 14555). Then speak a pharmacy grievance ("pharmacy-la maathirai illa"). Completeness prompts ask for missing details; filing screen shows reference `OPD-GRV-2026-...`. Click print preview or show the record on `/desk`. | "While she waits, Setu checks scheme eligibility, honestly saying cover is for admission, not OPD visits. It turns a spoken complaint into a complete grievance with a reference number. No Aadhaar, no OTP, ever." |
| 1:55-2:10 | `/desk`, **Agent trace** panel: IntakeAgent, RedFlagGate, FollowUpPlanner, TriageAgent, SummaryAgent, TeachBackAgent, each with provider, rules or LLM, latency. | "Agents listen and propose. Rules decide. The doctor approves. Every step is in the trace: which agent, rules or model, how many milliseconds." |
| 2:10-2:20 | 10-second screen capture of building with Wispr Flow: dictating a prompt or spec into the editor / Claude Code. | "We built it by voice, with Wispr Flow and AI coding tools. Wispr Flow is our dev tool here, not a runtime dependency." |
| 2:20-2:42 | Terminal: `git clone ...`, `docker compose up`, build finishes; open http://localhost:8000. Banner reads "Running without API keys: browser speech + rules". Click **Try Paati's visit**. | "Judges run it with one command and no keys. Without keys: browser speech, a rules engine and offline Piper voices. Add a Sarvam, Gemini or OpenAI key and the same flow gets better speech and wording." |
| 2:42-2:55 | Home page with the safety line; end card: repo URL. | "OPD Setu does not diagnose or prescribe. It is a research prototype, not a medical device. Tamil and Hindi wording still needs native review. Agents listen and propose. Rules decide. The doctor approves." |

Total narration is about 300 words. Speak slowly. If over 3:00, cut the Hindi and English board announcements down to one line each, then trim 0:38-1:05.

## Honest-claims checklist (say nothing beyond this)

- No accuracy numbers, no "works in N languages", no pilot or hospital endorsement.
- Scheme lookup and grievance register are mock connectors. Do not say "filed with the government".
- Wispr Flow was used for building, not inside the product.

## Recording checklist

1. **Setup**
   - [ ] macOS screen recorder (QuickTime Player > New Screen Recording, or Cmd+Shift+5) at 1080p, system audio off, mic on for narration. Record narration cleanly, or record the screen first and voice over after.
   - [ ] Google Chrome only (browser speech needs Chrome and internet). Close other tabs, hide bookmarks bar, zoom 100%, turn on Do Not Disturb.
   - [ ] Fresh state: `docker compose down -v && docker compose up`, wait for the healthcheck, open `http://localhost:8000` (not 127.0.0.1, not a LAN IP).
   - [ ] Allow the microphone for localhost once, before recording.
   - [ ] For the `/board` tab, click **Click to enable sound** before recording, and turn the volume up so speakers are captured (or record system audio for this beat).
2. **Tabs, in this order**
   - `http://localhost:8000/kiosk` (live mic run, Tamil)
   - `http://localhost:8000/kiosk?sample=paati` (no-mic fallback, scripted Tamil patient)
   - `http://localhost:8000/kiosk?sample=chestpain_ta` (red-flag stop)
   - `http://localhost:8000/kiosk?sample=toothache_hi` (Hindi, Dental; optional 3-second cutaway)
   - `http://localhost:8000/doctor/general` (queue, summary, prescription, trace)
   - `http://localhost:8000/desk` (alerts, grievances, agent trace)
   - `http://localhost:8000/board` (announcements)
3. **Takes**
   - [ ] Do one **live-mic** Paati take first so recorded clips exist for the play buttons. Scripted samples have no microphone, so their summary play buttons stay inactive.
   - [ ] Keep a no-mic backup of every beat using the sample deep links.
   - [ ] Capture the Wispr Flow clip separately (10 s, dictating into the editor), and the `docker compose up` terminal separately (speed up the build wait; say "first build about 2 minutes").
   - [ ] Re-check the final cut: under 3:00, readable text, no API keys or personal data on screen, banner visible in the `docker compose up` beat.
4. **Upload:** export MP4, check it plays with sound, and confirm it matches the submitted link and the repo README.
