# Round 2 rules: Scaler x Wispr Flow "India Runs on Voice" (Build for Bharat / Build Out Loud)

Research date: 28 Nov 2026, about 12:20 IST. Round 2 opened 27 Nov. Submissions are due **30 Nov 2026, 11:59 pm IST**.

## How to read this

- **DASHBOARD (current)**: text in the public client-side code of https://hackos.scaler.com/wispr/dashboard.html. I downloaded it on 28 Nov 2026 at 06:51 UTC (SHA-256 `883d6fef…9d29`, 549,818 bytes). I did not log in or call any authenticated API.
  - The Round 2 UI is wired to Scaler's live API: `hk.getMySubmission`, `saveSubmission`, `submitSubmission`, `uploadSubmissionFile` and a `form_schema`. So this is production code, not the "test controls" prototype panel.
  - Two values come from the API at runtime, and the page code only holds fallback defaults for them: the **theme list** (`wn('theme').options`) and the **deck size limit** (`wn('deck').max_mb || 10`). Participant repos use the exact fallback theme names (see section C), so the live list very likely matches.
- **LANDING**: https://hackos.scaler.com/wispr/, downloaded the same time (SHA-256 `fca3ce2f…47bf`).
- **ORGANIZER WHATSAPP**: messages relayed by the participant (not independently verifiable).
- **PARTICIPANT / UNOFFICIAL**: public GitHub repos and issues, blogs.
- Local snapshots for diffing (scratchpad, may be cleared):
  - `/private/tmp/claude-501/-Users-kanhaiya-mehta-voxbento/8fa47553-5bdd-47b9-a4fc-dbf3924bba63/scratchpad/fetch_1128/dashboard.html`
  - `/private/tmp/claude-501/-Users-kanhaiya-mehta-voxbento/8fa47553-5bdd-47b9-a4fc-dbf3924bba63/scratchpad/fetch_1128/dash_strings.txt` (all readable strings extracted from the dashboard code)

---

## A. What changed since the 23 Nov research (important)

| Topic | 23 Nov dashboard code | 28 Nov dashboard code (current) |
|---|---|---|
| Problem statement | Landing page: "One problem statement for everyone" | FAQ: "Is there a common problem statement in Round 2? No. Build any idea that fits one of the five themes." |
| Deliverables | 5 items: pain point, impact, 3-min recording, repo, Wispr usage text | 3 required (GitHub repo, YouTube demo, pitch deck PDF) plus an optional live link. The pain, impact and Wispr text fields are gone (they survive only in an unused sample object). |
| Rubric | "Voice-first experience: 30% India relevance: 25% Working product: 25% Originality: 20%" | **Removed.** The strings "Voice-first experience", "India relevance" and "Working product" (as a criterion) no longer appear anywhere. No replacement rubric is published in the client code. |
| R1 weight | "Final score = 90% build + 10% R1 score" | **Conflict.** The new Round 2 FAQ says "Round 1 is not scored and has no effect on your Round 2 score." The old 90/10 string is still in the R1 score card code. |
| Deadline | "Submit by 29 Nov" | "You can submit only once, by 30 Nov, 11:59 pm." Round 2 is labelled "27–30 Nov", day N "of 4". |
| Finale size | "R2 results · Top 1,000" | No number in the code ("R2 results · Finale shortlist"). WhatsApp says 500 spots. |
| Docker | not mentioned | Mandatory `docker-compose.yml`, must start with no keys and no `.env` (section B4). |

---

## B. DASHBOARD (current): everything about Round 2

### B1. Dates and deadlines
- Round 2 window: "Round 2 · 27–30 Nov". Banner states: "Started today" (27), "Day 2 of 4" (28), "Day 3 of 4" (29), "Last day" (30).
- Deadline: "You can submit only once, by 30 Nov, 11:59 pm." The code default is `r2close = Date.UTC(2026,10,30,18,29)`, which is 30 Nov 23:59 IST. The live value comes from the API.
- Last-day alert: "**Last day to submit.** Complete and submit your build before 11:59 pm tonight. Late submissions are not accepted."
- After close: "Round 2 closed on 30 Nov at 11:59 pm. Entries without a submission are no longer part of the hackathon and will not be considered for the finale."
- Unsubmitted drafts: "A draft that is never submitted is submitted automatically at the deadline." (FAQ.) Another state says a never-submitted draft "was not reviewed", so this is a conflict. **Do not rely on auto-submit.**
- Results: "Results will be out on 2 Dec, end of day." Countdown target `Date.UTC(2026,11,1,18,30)`, which is 2 Dec 00:00 IST.
- Keep-alive: "Keep everything public and working until 2 Dec. Our team will open each link and test your product to decide the results."
- Repo visibility: public "Until Round 3 ends if you are shortlisted. Otherwise, at least until the Round 2 results are announced."
- Finale: "in-person finale on 13 Dec at the Scaler campus. You can extend this prototype there or start over." The FAQ adds: "Round 3 continues developing the same idea you build in Round 2."
- R2 eligibility: Round 1's three activities must pass by 29 Nov, 11:59 pm (code default `r1close` is 29 Nov 23:59 IST). "Team changes closed when Round 2 started." "One submission per team. Any member can edit the draft until it is submitted."

### B2. The brief (what to build)
- Headline: "Build a working voice-first prototype for India. One core flow that works end to end. Not a full product."
- Intro: "Not a full product. One core flow that works end to end is enough. The full build happens at the finale, where you can extend it or start over."
- Voice-first: "The main task in your product is done by speaking. Think of something people in India do today by typing, tapping or filling forms, and make it work by voice."
- Problem: "Choose one theme, then a real problem within it. Extend your Round 1 idea or start a new one."
- **Themes (5; code fallback list, live list from API):**
  1. `Public infrastructure and civic services`
  2. `Healthcare access`
  3. `Inclusive education`
  4. `Livelihoods and small business`
  5. `Everyday access for all`
- "How to approach it" (Judge · Design · Build · Test):
  - Judge the idea: "Is the problem real and frequent, who has it, and does voice make it meaningfully better than what people use today?"
  - Design it voice-first: "Plan the main flow so people can finish it by speaking, not by typing, tapping or filling forms."
  - Build a working prototype: "Use a coding tool and Wispr Flow to build one narrow use case that actually works."
  - Test it: "Try it with a few real users. Check they can finish the task unaided."
- There is **no single problem statement** in the client code. The FAQ explicitly says there is none.

### B3. What you submit (3 required + 1 optional)
Summary line: "Your code on GitHub, a YouTube demo of 3 minutes or less, and a pitch deck as a PDF. A live link is optional."

1. **Code on GitHub** (required): "Your code, in a public GitHub project."
   - Card rules: "Includes a Docker setup file, so we can start it with one command" · "Starts and shows its main screen without any secret keys" · "Written by you during the hackathon"
2. **YouTube demo** (required): "A public or unlisted YouTube video." Rules: "Shows your working product" · "3 minutes or less"
3. **Pitch deck** (required): "A PDF. We read the words, not the pictures." It must cover:
   - Problem and solution
   - Who it is for
   - What it depends on, and the risks
   - Launch plan
4. **Live link** (optional): "Optional. A link where anyone can try your product." Rules: "A small bonus if it works. Never a reason to fail" · "You host it yourself"

### B4. Code rules ("All rules for your code"), verbatim list
Intro: "We start your app from this code. If it does not start, your build cannot move ahead, so check each point:"
1. "Keep your GitHub project public, so we can open it."
2. "Add a Docker setup file (`docker-compose.yml`). It lets us start your app with one command."
3. "Open your app on a port in `docker-compose.yml` (for example `ports: - 3000:3000`). We open that port, and it must show your app, not a default server page."
4. "Your app must start and show its main screen without any secret keys (like an OpenAI or Google key). We do not add keys for you. If a feature needs one, it can show a “key not set” message."
5. "If your app uses environment variables, add a `.env.example` with placeholder values. Your app must start without a `.env` file."
6. "Write your own code during the hackathon, about 300 lines or more. A starter template with only small changes will not pass."

Footer: "If your app does not start, your build cannot move ahead." Tip: "before you submit, ask a friend to download your code from GitHub and start it. If it works for them, it will work for us."

ORGANIZER WHATSAPP (build day) agrees: check that "docker compose up" starts your project without any additional steps. "If this check fails, your submission will not be scored."

### B5. Video rules
- YouTube only, "public or unlisted", "3 minutes or less", "showing your product working".
- Form error: "Use a YouTube video link. Videos on Google Drive or other sites are not accepted." FAQ: "Vimeo and Google Drive links are rejected."
- Accepted URL patterns (client regex): `youtube.com/watch?v=…`, `youtube.com/shorts/…`, `youtube.com/live/…`, `youtu.be/…`.
- The automated check verifies privacy and length. The FAQ gives "the video is private or too long" as a failure example. Keep it strictly at or under 3:00.
- FAQ question "Must the video show a live voice interaction?": the answer only repeats the upload rules. It does **not** say yes or no.

### B6. Deck rules
- PDF only (accept `application/pdf,.pdf`). Size limit: "Keep the PDF to {max_mb} MB or less" (default 10 MB). FAQ: "a PDF of at most 30 pages and 10 MB. Only the text is read, not the images."
- The build-requirements dialog asks you to write key points as text and cover:
  - **Problem and solution**: who has the problem and how your product solves it.
  - **Who it is for**: who your users are and how many of them there could be.
  - **What it depends on**: the voice tools, AI models or other services you use, and what happens if they get costly or stop working.
  - **Launch plan**: how you will reach your first users and grow.
- The FAQ wording of the same list is: problem and solution, addressable market, third-party dependencies (voice providers, models, APIs) with cost or availability risks, and go-to-market plan.
- Naming: the dashboard says "Pitch deck", the FAQ says "idea deck" and WhatsApp says "idea deck". These are the same item.

### B7. Live link
- Optional. "A small bonus if it works. Never a reason to fail." "Not having one never counts against you."
- FAQ: "It must be a public URL, show the same prototype as the repo, and stay reachable during evaluation. You host it yourself. No hosting is provided."
- Placeholder: `https://your-project.vercel.app`. It must be a full URL.

### B8. Submission form fields (in order), help text and validation
| Field | Type | Help text / placeholder | Validation message |
|---|---|---|---|
| This build is | radio, default "extend" | "An extension of my Round 1 idea" / "A new idea" | none |
| Project name | text | placeholder "For example, Awaaz Civic" | "Enter a name for your project." · "Keep the name to 60 characters or fewer." |
| Theme | select (5) | "The theme your build addresses. You choose the problem within it." | "Choose the theme your build is for." |
| State | select (36 states/UTs) | "Where you or your team are based." | "Choose the state where you or your team are based." |
| 1 · Code on GitHub | URL | `https://github.com/your-team/your-project`. "Add a Docker setup file, so we can start your app with one command." | Must match `github.com/<owner>/<repo>`: "This is not a GitHub project link…" |
| 2 · YouTube demo | URL | `https://youtu.be/…`. "3 minutes or less, showing your product working." | "Use a YouTube video link…" |
| 3 · Pitch deck (PDF) | file upload | "We read the words, not the pictures. Cover the problem, your users, what it depends on and your launch plan." | "Choose a PDF file." · "Keep the PDF to N MB or less." |
| 4 · Live link (optional) | URL | `https://your-project.vercel.app`. "Make sure it opens and works. A small bonus if it does. Never a reason to fail." | "This is not a full link…" |

API keys behind these fields: `project_name`, `theme`, `state`, `repo`, `demo`, `deck`, `deployed`, `basis`.

**There are no word-limited text fields in Round 2.** No pain-point, impact or "how you used Wispr" text boxes.

"Before you submit" checkboxes (all required):
- "My GitHub project is public, and my app starts without any secret keys"
- "My YouTube demo is public or unlisted"
- "My pitch deck is a PDF"
- "I have read and followed the build instructions". This one is disabled until you scroll the build-requirements dialog to the end ("Read the build requirements to the end first").

Confirm dialog: "You can submit only once, and no changes are accepted after that."

### B9. Automated checks and resubmission
- FAQ: after Submit, "the links and deck are checked within about a minute."
- If something fails, the submission returns to draft and the submitter gets an email, so they can fix it before the deadline. The FAQ's examples are "the repo is not public, or the video is private or too long". Once verified, it is final.
- Status text: "We are running a few checks on your links and your deck. If we find an error, or your GitHub project is not public, we will email the person who submitted…"
- Post-close: "It was checked after Round 2 closed on {date}, and these problems could no longer be fixed". **Submit early**, so the check-and-fix cycle happens before 30 Nov 23:59.
- The automated checks cover links and deck only. Nothing says the `docker compose up` test is automated. That test is done by "Our team", who "will open each link and test your product".

### B10. Evaluation / rubric
- **No Round 2 rubric or weights are in the current client code.** The 30/25/25/20 rubric found on 23 Nov has been removed.
- What the page does say about evaluation:
  - The run check is a hard gate: "If your app does not start, your build cannot move ahead". WhatsApp: "will not be scored".
  - "Our team will open each link and test your product to decide the results."
  - The deck is read as text only.
  - The live link gives a small bonus.
  - The "How to approach it" steps above.
- R1 weight conflict: the FAQ ("Round 1 is not scored and has no effect on your Round 2 score") vs the R1 card ("Final score = 90% build + 10% R1 score."). The FAQ is the Round 2-specific, newer content.

### B11. Wispr Flow usage evidence
- No Round 2 form field or checkbox asks for Wispr usage evidence.
- The brief says "Use a coding tool and Wispr Flow to build one narrow use case that actually works."
- Wispr sign-up was required to unlock Round 1: "R1 will be unlocked only when you download and sign up on Wispr Flow." The masterclass is optional: "Attendance is optional and does not affect your Round 2 access."
- Suggestion (not a rule): mention Wispr in the README or video anyway. Several participant repos keep a `docs/wispr-flow-log.md`.

### B12. OS, architecture, runtime: what is NOT specified
The page says nothing about:
- the OS or CPU architecture used by the checkers (no "linux", "windows", "arm64" or "amd64" in the Round 2 code);
- the Docker or Compose version;
- whether `--build` is passed;
- a startup time limit;
- the browser used;
- whether README steps are followed (WhatsApp says "without any additional steps", so assume none).

Two contradictory hints about a template:
- An intro card says "Codebase · On the Docker template", and a toast says "Template link to be shared by the organisers."
- The FAQ says "Is there a specific Docker Compose template? No. You are free to follow Docker's official getting started guide." (link: https://docs.docker.com/compose/gettingstarted/#step-2-define-and-start-your-services)

The FAQ is the more specific answer.

### B13. Prototype / simulated markers still in the page
- Test-controls panel text: "Test controls only. Quality results and scores are simulated, not an AI assessment…" This applies to the R1 prototype panel, not the Round 2 form.
- An unused sample object still holds old Round 2 fields (`r2Pain`, `r2Impact`, `r2Wispr`) with civic sample text. They are not rendered in the current form.
- Finale award and certificate text: "TBD".

---

## C. LANDING page (https://hackos.scaler.com/wispr/), now stale for Round 2
- It still says: "One problem statement for everyone, rooted in a real Indian need." It lists "27 Nov Problem statement goes live · 29 Nov Submit your build" and "Round 2 · 27–29 Nov · online".
- Its FAQ says: "In Round 2, everyone gets the same problem statement on 27 Nov."
- These are overridden by the dashboard (themes, no common statement, 30 Nov). Treat the landing page as outdated.
- Track names on the landing page are short forms: Civic services, Healthcare, Education, Small business, Everyday access. Examples given:
  - Civic services: voice-based grievance filing
  - Healthcare: symptom intake in regional languages
  - Education: spoken quizzes
  - Small business: voice bookkeeping for shopkeepers
  - Everyday access: hands-free apps for older users
- Community: Discord https://discord.gg/ppB3sFzDBV, wispr.support@scaler.com, hackathon@scaler.com.

---

## D. Web search, posts from 27–28 Nov 2026

**No official Scaler or Wispr posts** (LinkedIn, X, YouTube, Reddit) describing the Round 2 brief were found. Indexed public material is mostly participants' GitHub repos.

### Corroborated (participant sources that match the dashboard)
- **Theme names match the dashboard list exactly:**
  - "Healthcare access": https://github.com/chandan1005/vanisetu
  - "Public infrastructure and civic services": https://github.com/srujithhn/docagent-voice and https://github.com/sandeep-sakilam/ration-bolo
- **Run-without-keys rule and deliverables**, team issue tracker dated 27 Nov 2026:
  - Issue #84 (https://github.com/Nah-I-d-hack/wispr-hackathon-2026/issues/84) paraphrases the rule as "judges clone the public repo, run `docker compose up` with no keys, and the main screen must start". It also notes a "key not set" note, a ≤3-min demo, a deck PDF with problem/solution, users, dependencies and launch plan, and "30 Nov, 11:59 PM IST, one submission only" (also in issue #85, https://github.com/Nah-I-d-hack/wispr-hackathon-2026/issues/85).
  - **Practical lesson from that team's PR #83** (https://github.com/Nah-I-d-hack/wispr-hackathon-2026/pull/83): a Windows 11 tester's first `docker compose up` **failed because a shell script had CRLF line endings**. They fixed it with `.gitattributes` plus a CR strip in the Dockerfile. They also found that two containers talking to each other failed with "No route to host" on one machine, and merged into one container.
- **Common keyless patterns in public Round 2 repos:**
  - Browser Web Speech API for speech-to-text and text-to-speech.
  - Rule-based fallback when there is no LLM key or the LLM times out (arrival-voice-guide: "with no key, offline, or no reply within 4 seconds, the rules answer").
  - Scripted demo lines that work offline (vanisetu).
  - A status banner or `/api/status` listing services that are "not set" (ration-bolo, Nah-I-d-hack's `/v1/health` `keys_missing`).
  - A "key not set" note (https://github.com/micneeraj/dawashield-voice).
  - Others: https://github.com/SyamKumarN/arrival-voice-guide, https://github.com/shubhsaxena2020/turant, https://github.com/sagar-grv/janawaz.

### Unofficial / outdated (do not rely on)
- Press releases (Tribune/ANI, 18 Nov) and https://www.btecky.tech/blog/scaler-wispr-are-giving-away-30-lakh-india-runs-on-voice-hackathon-2026-build-win/ (11 Nov) say there is one common problem statement and a 29 Nov deadline. The dashboard supersedes this.
- Search-engine summaries repeating "Top 1,000 to the finale" come from older pages. The current dashboard gives no number, and WhatsApp says 500.

### Not found
- Any public copy of the WhatsApp build-day message ("If this check fails, your submission will not be scored").
- Any public statement of the checkers' OS/arch.
- Any published Round 2 rubric.

---

## E. Checklist: what a submission must contain to be scored

**Hard gates** (failing any one means not scored or not accepted):
- [ ] Submitted (clicked **Submit build**, not just saved) before **30 Nov 2026 23:59 IST**. Aim for 29 Nov, so the automated check and email-fix loop can run. One submission per team, and it is final once verified.
- [ ] Form complete:
  - "This build is" (extend / new)
  - Project name (≤60 chars)
  - Theme (one of 5)
  - State
  - GitHub URL
  - YouTube URL
  - Deck PDF
  - All 4 checkboxes (scroll the requirements dialog to the end first)
- [ ] **GitHub repo is public**, and stays public until results (2 Dec), or until Round 3 ends if shortlisted.
- [ ] **`docker-compose.yml` at the repo root.** A fresh `git clone` followed by `docker compose up` starts everything, with no other steps, no `.env` and no keys.
- [ ] A host port is published in `docker-compose.yml` (for example `"3000:3000"`), and opening it shows **your app's main screen**, not a default nginx/Apache/framework page, a 404 or a JSON blob.
- [ ] Main screen renders with no secret keys. Key-dependent features show "key not set" rather than crashing.
- [ ] `.env.example` lists every environment variable with placeholder values. No real keys are committed, anywhere in git history.
- [ ] Code written by you during the hackathon, **about 300 or more lines of your own code**. A lightly modified starter template "will not pass".
- [ ] **YouTube** video, public or unlisted, **≤ 3:00**, showing the working product. Not Drive or Vimeo.
- [ ] **Deck as PDF**, ≤30 pages, ≤10 MB, key points written as text (only text is read). It covers:
  - Problem and solution
  - Who it is for and how many users
  - Dependencies (voice/AI services) and what happens if they get costly or stop working
  - Launch / go-to-market plan

**Strongly advised:**
- [ ] The product is voice-first: the main task is completed by speaking.
- [ ] One core flow that works end to end.
- [ ] README with a one-line run command, port, and a key table (what each key enables and what happens without it).
- [ ] Mention Wispr Flow usage in the README and video.
- [ ] Optional live link: public, no login wall, same prototype as the repo, up until 2 Dec (small bonus).
- [ ] A few real users tried it unaided. Mention this in the deck and video.

---

## F. API keys and `docker compose up`: specific guidance

The rules allow keys, but only as optional upgrades. The judge's local run will have **no keys and no `.env`**, so the version judges see first is your no-key version. Plan the product so the core voice flow still works without keys.

1. **Never make Compose itself fail without `.env`.**
   - `env_file: .env` is a hard error when the file is missing.
   - Use `env_file: [{ path: .env, required: false }]` (Compose ≥ 2.24), or interpolate with defaults: `OPENAI_API_KEY: ${OPENAI_API_KEY:-}`.
   - Never use `${VAR:?…}`. Never use `secrets:` that point to files not in the repo.
2. **Never crash at startup on a missing key.**
   - Read keys with empty defaults and create SDK clients lazily.
   - Expose a status endpoint and a visible banner, for example "Speech: browser (key not set)" or "LLM: rules mode (key not set)". The rules explicitly accept a "key not set" message.
3. **Keep the voice flow working without keys:**
   - **Speech-to-text / text-to-speech:** use the browser Web Speech API (Chrome or Edge), or bundle a small local model (Vosk, whisper-tiny, faster-whisper) baked into the image at **build** time. Do not download it at runtime, so there is no auth, gated model or slow first start.
   - **Understanding:** a deterministic rule or intent engine for the one core flow, upgraded to an LLM when a key is present (with a timeout fallback).
   - **Demo mode:** a clearly labelled "Try a sample" path with pre-recorded audio clips in the repo, so judges can finish the flow even without a microphone.
4. **Microphone access:** browsers only allow `getUserMedia` on secure origins, and `http://localhost` qualifies.
   - Tell judges to open `http://localhost:<port>`. Do not require HTTPS or self-signed certificates.
   - Always offer a typed or button fallback and the sample-audio path.
5. **Ports:** publish exactly one obvious UI port (for example `3000:3000` or `8000:8000`), and make `/` serve the main screen.
   - Keep internal services (database, workers) unpublished, or on unusual ports, to avoid host clashes with 5432 or 6379.
   - If you use several services, add `depends_on` with `condition: service_healthy` and healthchecks. Run migrations and seeding automatically in the entrypoint.
6. **Portability** (checkers' OS/arch unknown):
   - Use multi-arch official base images (python, node, nginx).
   - Do not pin `platform: linux/amd64`. Do not need a GPU.
   - Force LF line endings (`.gitattributes`: `* text=auto eol=lf`, `*.sh text eol=lf`). This was a real Windows failure in a participant repo.
   - Avoid host bind-mounts of files that aren't in the repo.
   - Keep build time and image size reasonable.
7. **Test exactly like the judges:** fresh clone into an empty folder, no `.env`, then `docker compose up`, then open the port.
   - Ideally run it on both an Apple-silicon Mac and an x86 Linux/Windows machine (the dashboard's own tip: "ask a friend to download your code… and start it").
   - Also run `docker compose config` to catch interpolation errors.
8. **Keys for the "full" experience** can still show in:
   - **the video**, which may show keyed features, but should also show or mention the no-key path;
   - **the optional live link**, where you host with your own keys. It must show the same prototype as the repo.
   - Write the dependencies and fallbacks into the deck. The deck must cover "what happens if they get costly or stop working", and the no-key fallbacks answer that directly.
9. **No real keys in git**: `.gitignore` the `.env` file, and scan history before making the repo public.

---

## G. Implications for reusing VoxBento (inference)
- Two rules matter for reuse:
  - "Written by you during the hackathon"
  - "about 300 lines or more. A starter template with only small changes will not pass"
- Reusing large parts of the pre-existing VoxBento codebase as the Round 2 repo is a rule risk. The WhatsApp guidance also says to "start a repo with your own Docker Compose file".
- Safer: a **new repo** with freshly written code for one narrow voice flow, borrowing only small patterns (with attribution if any code is copied).
- VoxBento's stack (MediaMTX, Jitsi, FastAPI, Postgres, several services) is also much heavier than needed. It raises the risk of failing a zero-step, no-key `docker compose up` on an unknown OS/arch. A single-service app (one container serving the UI and API, browser speech as fallback) is the lowest-risk shape.
