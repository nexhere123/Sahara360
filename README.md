# Sahara360 — Speak your need. Find your help.

**Scaler × Wispr Flow | India Runs on Voice | Everyday Access**

Team: Praneet Jena, Tanmay Senapati, Neel Badlani.

Sahara360 connects people with free local assistance, resource pledges and voluntary paid micro-jobs. It is a working demonstration, not an operational assistance service. All organisations, jobs, distances and availability are fictional. No real personal data or money should be entered. Free help is never conditional on work.

## Run with Docker (required submission entry point)

Install Docker Desktop and start its engine. From the directory containing `compose.yaml`:

```sh
docker compose up --build
```

Open http://localhost:8000 in Chrome or Edge. No environment file, API key or paid subscription is required. Docker needs internet on the first build to download the Python base image. Subsequent starts can reuse it. To stop, press Ctrl+C, then `docker compose down` if desired. To reset demo records, use `docker compose down -v` (deletes the demo database volume).

## Run without Docker (quick testing)

Python 3.10+ is sufficient; no pip dependencies.

```sh
python app.py
```

On Windows, `py app.py` also works. Open http://localhost:8000. To reset local records, stop the server and remove `data/sahara.sqlite3`.

## What works

- Guest resource discovery across fictional listings in Vellore, Chennai and Chengalpattu.
- Browser microphone dictation and speech synthesis when supported, with editable text fallback. English, Hindi, Hinglish keywords and Tamil are supported by a deterministic intent router, not a general-purpose LLM. Interface labels are primarily English; assistant responses follow the selected language.
- Need classification, city selection from speech, category filtering, freshness/availability and approximate demo distance ordering; emergency keyword detection is limited and not medical triage.
- Partner desk: create a resource, dictate a numerical availability update, extract a simple quantity, verify and publish with expiry.
- Give desk: submit donation/volunteer pledges and publish paid micro-jobs with pay, skills, schedule, duration and openings. Dictate descriptions/title/skills; structured fields are manually confirmed.
- Request lifecycle: request → partner accepts → citizen confirms receipt/completion; cancel/decline supported. Acceptance atomically reserves one unit or job opening. Cancellation after acceptance restores one unit. Expired/unavailable listings cannot accept requests.
- Donation pledge receipt confirmation; aggregated impact dashboard from SQLite, including agreed pay on completed jobs (not proof of payment).
- Responsive website, local persistence, validated inputs, escaped user content, no external assets or tracking.

## Recommended 2:50 demonstration

1. Open Find help, city Vellore. Pick Hindi and dictate “मुझे खाना चाहिए” (or type if browser speech is unavailable). Confirm the transcript and click Find matching help.
2. Request Sunrise Community Kitchen. Go to Organisation desk; accept the request. Return to Find help and confirm help received.
3. Organisation desk: select Sunrise Community Kitchen, dictate “We have 25 meals available” in English, click Extract quantity, verify 25, choose validity, publish. Return to Find help and refresh.
4. Give & offer work: post a fictional shop job, total pay 400, duration 3 hours, one opening, basic counting skills. Also pledge 10 food items. Return to Find help and choose Paid work to show the listing. Request/accept/confirm a job if time allows.
5. Impact: show confirmed help, jobs, agreed pay and received pledges. Explain that the demo is local and fictional; pilot needs verified partners.

## Architecture

```
Browser (HTML/CSS/JS)
  SpeechRecognition / SpeechSynthesis if supported
       | JSON over same-origin HTTP
Python standard library HTTP server
  multilingual keyword intent + quantity parser
  deterministic matching / transactional requests
       | SQLite (persistent Docker named volume)
  resources | jobs | requests | pledges
```

GET `/api/health`, `/api/state`; POST `/api/interpret`, `/api/quantity`, `/api/resource/create`, `/api/resource/update`, `/api/job/create`, `/api/pledge`, `/api/request`, `/api/request/status`, `/api/pledge/status`. See `app.py` for validated payloads.

## Dependencies, environment variables, costs

| Dependency | Requirement / risk |
|---|---|
| Python 3.12 slim Docker image | Free; first build needs registry access |
| Docker Desktop / Docker Engine + Compose | Local install; check licensing if used commercially |
| Browser Web Speech API | No developer API key; browser support, voice packs, language accuracy, internet and vendor availability vary; speech may be processed by the browser vendor. Use synthetic phrases only. |
| SQLite | Free; persistent local storage; not designed for large distributed deployments |
| Real partner data | Not included; would require NGO verification, consent and freshness processes |

Optional variables: `PORT` (default 8000), `SAHARA_DB` (default `data/sahara.sqlite3`). Compose sets both. No secrets or API keys. Core matching and data workflows operate without external APIs. Voice recognition may need internet, depending on browser; use typed input or Wispr Flow dictation as fallback. Wispr Flow is not a runtime dependency; use it for voice-based development/typing if available.

## Testing

`python -m unittest discover -s tests -v` runs isolated backend tests in a temporary database. `node --check static/app.js` checks JS syntax if Node is installed. Docker itself and actual microphone accuracy must be tested on your machine before submission.

## Safety, scope and rollout

This is an intentionally shared, unauthenticated sandbox. All actions are demo actions; it is not safe to deploy publicly with real data. No real contacts, payments, maps, geolocation, partner verification, user authentication or background notifications are implemented. Approximate distances and schedules are sample values; no true routing or live opening-hours computation. Availability is self-reported with an expiry. The system does not diagnose, guarantee aid, verify wages or offer emergency dispatch. Call 112 for emergencies in India. Real rollout: verified organisations/employers, role-based accounts, secure access, consent, private contact relay, safeguarding, job moderation, wage compliance, complaints, audit logs and independent testing. Paid work must be voluntary, fairly compensated, appropriate for adults and never required for relief.

Initial pilot goal (not achieved): 10 organisations, 50 test users, baseline vs voice-assisted time to find suitable help, confirmed referrals and voluntarily completed paid jobs; validate resource freshness and trust before scaling.

## Sources and inspiration

- United Way 211 impact survey 2025: https://www.unitedway.org/the-facts-about-211-2025-impact-snapshot
- Government of India, multidimensional poverty estimates: https://www.pib.gov.in/PressReleasePage.aspx?PRID=2227484&lang=1&reg=1
- NITI Aayog Voluntary Action Cell (NPO Darpan): https://www.niti.gov.in/divisions/cell/voluntary-action-cell

Not affiliated with 211 or any public agency. No claim of worldwide novelty.
