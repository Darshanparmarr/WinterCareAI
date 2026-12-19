# WinterCare AI

**WinterCare sees the cold wave coming and moves warmth there first.**

WinterCare AI is a winter relief platform for North India. It connects donors, relief
organizations, volunteers and administrators. It reads the night-time forecast with the India
Meteorological Department's cold-wave criteria and ranks relief requests with that in mind. It
then recommends which donated blankets, jackets and thermals should go where, and explains
why. Every evening a scheduled watch works out what each city in the cold's path will still be
missing, and asks donors for it in English and Hindi. Each delivery gets a deadline: nightfall on
the night the cold reaches its city. People make every decision: an administrator approves each
allocation, and a volunteer carries it.

Built solo for **Winter Hacks 2026** (17–20 December 2026). It costs **₹0** to run: there are
no paid APIs and no cloud bill, and the AWS part runs locally with AWS SAM.

**Watch the demo (2:53):** [youtu.be/88AYwkbIh6Y](https://youtu.be/88AYwkbIh6Y)

![The Warmth Map on the admin dashboard: cities coloured by cold-wave outlook and sized by need, with lines for delivered, on-the-way and AI-proposed allocations](docs/screenshots/admin-warmth-map.png)

---

## Contents

- [The problem](#the-problem)
- [What WinterCare does](#what-wintercare-does)
- [Try the story in ten minutes](#try-the-story-in-ten-minutes)
- [How it works](#how-it-works)
- [The AI, explained](#the-ai-explained)
- [Safety, transparency and privacy](#safety-transparency-and-privacy)
- [AWS: two Lambda functions and a nightly schedule](#aws-two-lambda-functions-and-a-nightly-schedule)
- [Built for ₹0](#built-for-0)
- [Run it locally](#run-it-locally)
- [Tests](#tests)
- [Project structure](#project-structure)
- [Limitations](#limitations)
- [Credits](#credits)

## The problem

Every winter, cold waves sweep across North India's plains and hills. People who sleep in
night shelters, in temporary housing or outdoors face the worst of it. Many people want to
help, but the help is hard to direct:

- Donated items sit in one city while a shelter a few hours away runs out on the coldest night.
- Requests are ranked by who asked first or loudest, not by who is about to face a cold wave.
- Relief organizations describe their needs the way they would on the phone, often in Hindi or
  Hinglish, not in a tidy form.
- Donors rarely find out where their blanket went, or whether it arrived.

## What WinterCare does

| Feature | What it does |
| --- | --- |
| **Cold-Wave Radar** | Reads the next 7 nights' forecast lows for 16 cities with IMD's cold-wave criteria (watch, cold wave, severe cold wave). A forecast cold wave raises the priority of requests from that city. |
| **AI priority** | Scores every relief request from 0 to 100 using six explained factors: urgency, people affected, winter severity including the forecast, core warmth items, time waiting and stock on hand. |
| **AI matching** | Recommends which donation should go to which request. Proposals are ranked and explained, and the matcher can never promise the same item twice. Items that break hygiene or safety rules are held back, with the reason shown. |
| **Warmth Map** | An SVG map of every city, drawn in the browser: coloured by cold-wave outlook, sized by what is still needed, with lines for delivered, on-the-way and AI-proposed allocations. The public version on the landing page shows city totals only. |
| **What-if cold snap** | Admins drag a slider to make every night up to 8 °C colder. WinterCare re-reads the cold-wave criteria and shows how the matching order would change. Nothing is saved. |
| **Cold-wave watch and warmth appeals** | Every evening at 18:00 IST, a second AWS Lambda function on an EventBridge schedule runs AI matching in memory against the forecast. For each city facing a cold wave, it works out what current stock cannot cover and raises an appeal to donors in English and Hindi, on the landing page and the donor dashboard. A donor answers with one click and a prefilled form, and anyone can forward an appeal on WhatsApp in both languages. The watch never allocates anything. |
| **Deliver before the cold** | Every delivery on its way gets a deadline: nightfall on the first night its city's forecast meets IMD's criteria. WinterCare works out when it must leave the pickup city, lists deliveries soonest cold first for admins and volunteers, and flags any that would arrive after the cold. |
| **Bol ke bataiye** ("say it and tell us") | Organizations speak or type a request in Hindi, Hinglish or English. WinterCare drafts the form (items, quantities, people, urgency, city, kind of place) and quotes the words each field came from. |
| **Donor Warmth Journey** | Donors follow each donation from pledge to delivery: where it went, who it reached, and why WinterCare AI sent it there, including the cold-wave forecast at the time. |
| **The whole relief workflow** | Four roles with their own views. Admins verify organizations and approve donations and requests. Inventory is an append-only ledger. Volunteers accept, pick up and deliver. A request counts as fulfilled only when its items have actually been delivered. |

| | |
| --- | --- |
| ![Cold-Wave Radar: 7 nights for each city, cells coloured where IMD's cold-wave or severe criteria are met](docs/screenshots/cold-wave-radar.png) | ![AI matching: the Delhi shelter's request, marked Severe cold wave, with a recommendation of 40 jackets from Chandigarh, its score breakdown and plain-English explanation](docs/screenshots/ai-matching.png) |
| **Cold-Wave Radar** on the dashboard (demo forecast) | **AI matching**: ranked, scored and explained, waiting for an admin |
| ![Bol ke bataiye: a Hindi request turned into blankets 40, jackets 20, 60 people, critical urgency, Delhi, night shelter, each with the words it came from](docs/screenshots/bol-ke-bataiye.png) | ![Donor Warmth Journey: 40 thermal wear delivered to Chinar Warmth Circle in Srinagar, with the cold-wave forecast at the time of matching and every step from match to delivery](docs/screenshots/donor-journey.png) |
| **Bol ke bataiye**: a Hindi request becomes a draft form | **Donor Warmth Journey**: where it went, and why |

| | |
| --- | --- |
| ![What-if: every night 4 °C colder; the matching order changes and Jaipur's request moves up two places](docs/screenshots/what-if-cold-snap.png) | ![The public Warmth Map on the landing page, with city totals only](docs/screenshots/landing-warmth-map.png) |
| **What-if cold snap**: the matching order 4 °C colder, nothing saved | **Landing page**: the public map, with city totals only |

| | |
| --- | --- |
| ![Tonight's warmth appeals on the landing page: Leh (severe cold wave, 25 pairs of gloves and 5 thermal wear sets missing), Srinagar (cold wave, 30 sleeping bags) and Jaipur (watch, 25 jackets), each in English and Hindi, with Donate warmth and Share on WhatsApp](docs/screenshots/warmth-appeals.png) | ![The admin's cold-wave watch report: three appeals, the cities stock can cover, the cities at risk with no request, the EventBridge schedule, a Run the watch now button and Share on WhatsApp on each appeal](docs/screenshots/cold-wave-watch.png) |
| **Warmth appeals**: what the cold will find missing, in English and Hindi, ready to share on WhatsApp | **Cold-wave watch** for admins: covered cities, cities with no request, the schedule |

| | |
| --- | --- |
| ![Distribution, soonest cold first: Delhi's 40 jackets must leave Chandigarh by 7:30 am on the day the severe cold wave arrives; four deliveries within Shimla, Leh and Lucknow are due by nightfall the day after. Each is marked Ahead of the cold](docs/screenshots/deliver-before-the-cold.png) | ![A volunteer's task: pick up in Chandigarh, deliver to the Delhi night shelter, and a green note: leave Chandigarh by 7:30 am, the trip takes about 10 hours, and the cold reaches Delhi at nightfall](docs/screenshots/volunteer-deadline.png) |
| **Deliver before the cold**: deliveries listed by deadline, with when to leave | **A volunteer's task**: when to leave, and why |

## Try the story in ten minutes

Set up as in [Run it locally](#run-it-locally), with `WEATHER=demo` in `backend/.env`. The demo
forecast is invented: it puts severe cold waves in Delhi, Manali and Leh about three nights
from today. The app labels it "Demo scenario, not a real forecast" wherever it appears. Every
account uses the password `WinterCare@2026`. The four main accounts are also one click away
on the login page.

1. **Admin** (`admin@wintercare.demo`): the dashboard shows the Warmth Map and the Cold-Wave
   Radar. Drag **What if it gets colder?** and watch the matching order change.
2. **AI matching** → **Run AI matching**. Delhi and Jaipur both need jackets, and Chandigarh has
   45. Jaipur has waited longer, but Delhi faces the severe cold wave, so Delhi's night shelter
   gets 40 and Jaipur gets 5. (With `WEATHER=off`, Jaipur goes first.) Open **Why this
   priority?** to see each factor, then **Approve**.
3. **Distribution** lists deliveries by when the cold reaches their city. Delhi's jackets come
   first: they must leave Chandigarh by the morning the cold wave arrives. Assign them to Rohan
   Verma. Log in as **volunteer** (`volunteer@wintercare.demo`): the task says when to leave and
   why. Accept, pick up and deliver it.
4. **Donor** Harpreet (`harpreet@wintercare.demo`) → **My donations** → **Follow its journey**.
   It says the jackets went to Delhi because the forecast there showed a severe cold wave.
   Imran (`imran@wintercare.demo`) has a delivery that is already finished.
5. **Organization** Raghav (`raghav@wintercare.demo`, a Delhi night shelter) → **Relief
   requests** → **New request** → **Speak**, and say a request in Hindi. You can also click the
   **Hindi** example and **Fill the form**.
6. **Warmth appeals.** The landing page and the donor dashboard show tonight's appeals: Leh,
   Srinagar and Jaipur will be short when the cold arrives. As **donor** Priya
   (`donor@wintercare.demo`), press **Donate for Srinagar**: the form opens with the sleeping
   bags Srinagar is missing. Submit it, approve it as admin, then press **Run the watch now** on
   the admin dashboard. Srinagar's appeal closes and the city moves to "Covered by current
   stock". **Share on WhatsApp** on any appeal opens WhatsApp with the appeal in English and
   Hindi and a link to sign up as a donor. To run the watch as the scheduled Lambda instead, see
   [aws/README.md](aws/README.md#the-nightly-cold-wave-watch).

## How it works

```mermaid
flowchart LR
  subgraph browser["Browser: React 19, Vite, Tailwind"]
    ui["Role-based app<br/>donor · organization · volunteer · admin"]
    map["Warmth Map<br/>plain SVG, no map tiles"]
    voice["Bol ke bataiye<br/>browser Web Speech API"]
  end
  subgraph backend["FastAPI backend"]
    api["REST API /api<br/>JWT login, role checks"]
    services["Services<br/>workflow, inventory ledger, matching,<br/>fulfilment, deadlines, warmth map, journey, watch"]
    weather["Weather service<br/>live · demo · off"]
    choice{"AI_ENGINE"}
  end
  db[("SQLite")]
  meteo["Open-Meteo<br/>free forecast API"]
  engine["AI engine, app/ai<br/>pure Python, standard library only"]
  lambda["The same engine as an AWS Lambda<br/>AWS SAM, run locally in Docker"]
  schedule["EventBridge Scheduler<br/>every evening, 18:00 IST"]
  watchfn["Cold-wave watch Lambda<br/>runs the engine's watch"]

  ui --> api
  map --> api
  voice -->|"text only"| api
  api --> services
  services --> db
  services --> weather
  weather -->|"WEATHER=live, one call, cached"| meteo
  services --> choice
  choice -->|"local (default)"| engine
  choice -->|"lambda, falls back to local"| lambda
  schedule --> watchfn
  watchfn -->|"reads needs and stock, posts appeals<br/>WATCH_TOKEN"| api
```

How a donation reaches the people who need it. Every diamond is a person deciding:

```mermaid
flowchart TD
  donor["Donor describes a donation in plain words<br/>AI reads items, quantities and condition"] --> approveDonation{"Admin approves<br/>the donation"}
  approveDonation --> stock[("Inventory<br/>append-only ledger")]
  org["Organization asks for help<br/>typed or spoken: Hindi, Hinglish, English"] --> approveRequest{"Admin approves<br/>the request"}
  approveRequest --> priority["AI priority, 0-100<br/>six factors, including the cold-wave forecast"]
  stock --> matching["AI matching<br/>ranked, explained proposals"]
  priority --> matching
  matching --> approveMatch{"Admin approves<br/>each allocation"}
  approveMatch --> reserve["Stock reserved by a conditional update<br/>never allocated twice"]
  reserve --> volunteer["Volunteer accepts, picks up, delivers<br/>by a deadline set by the forecast"]
  volunteer --> fulfilled["Request fulfilled only<br/>when items are delivered"]
  fulfilled --> journey["Donor follows the journey<br/>and sees why it went there"]
```

**Stack:** React 19, Vite 8, Tailwind CSS 4, React Router 7, Axios and Lucide icons (JavaScript,
no TypeScript); FastAPI, Pydantic 2, SQLAlchemy 2 and SQLite; AWS SAM and AWS Lambda
(Python 3.13).

## The AI, explained

WinterCare's AI is **rule-based and deterministic**. Every score is a sum of named factors that
the app shows, and every recommendation comes with a sentence explaining it. No model is trained
and nothing is sent to an AI service, so the same input always gives the same answer, and an
administrator can check every number. The engine (`backend/app/ai/`) is pure Python with only
the standard library. The backend and the AWS Lambda run exactly the same code.

### Cold-Wave Radar: IMD's criteria

The radar uses the criteria in IMD's
[FAQ on Cold Wave](https://internal.imd.gov.in/section/nhac/dynamic/faq.pdf). WinterCare applies
them to each city's 7-night forecast of night-time lows:

| | Plains (below 1,000 m) | Hills (1,000 m and above) |
| --- | --- | --- |
| A night can count at all | low of 10 °C or less | low of 0 °C or less |
| Cold-wave night | at least 4.5 °C below normal, **or** a low of 4 °C or less | at least 4.5 °C below normal |
| Severe cold-wave night | at least 6.4 °C below normal, **or** a low of 2 °C or less | at least 6.4 °C below normal |

- **Cold wave** or **severe cold wave**: the criteria hold on two nights in a row, as in IMD's
  rule. A single qualifying night is a **watch**.
- **"Normal"** is the city's typical January low, because IMD's daily normals are not available
  offline. January is the coldest month, so in December this understates how far below normal a
  night is. The radar errs towards missing a cold wave rather than inventing one.
- It is WinterCare's reading of a forecast, not an official IMD warning.

### Request priority: a score from 0 to 100

| Factor | Max | Based on |
| --- | ---: | --- |
| Reported urgency | 35 | the organization's rating: critical 35, high 27, medium 18, low 9 |
| People affected | 20 | ≤10 people: 6 · ≤25: 10 · ≤50: 13 · ≤100: 16 · ≤250: 18 · more: 20 · not reported: 6 |
| Winter severity | 15 | the highest of: the typical January low, the coldest forecast night, and a floor of 12 for a forecast cold wave or 15 for a severe one. A mild forecast never lowers it. |
| Core warmth items | 10 | the share of blankets, sleeping bags, jackets, thermals and heaters. Accessories count half. |
| Time waiting | 10 | under 1 day: 2 · under 3 days: 4 · under 7 days: 7 · 7 days or more: 10 |
| Can be served now | 10 | the share of the unmatched need that eligible stock covers |

Levels: **critical** from 75, **high** from 55, **medium** from 35, otherwise **low**. Every
analysis lists its three strongest factors in a one-line summary. It adds caveats, for example
when the AI level differs from the organization's own rating, or when the demo forecast is in
use.

### Matching: who gets what

Open needs are served **in priority order**, so the most urgent requests get first pick of
scarce stock. For each need, every eligible stock lot gets a score out of 100:

| Factor | Max | Rule |
| --- | ---: | --- |
| Quantity fit | 30 | the share of the remaining need this lot can cover |
| Proximity | 30 | great-circle (haversine) distance to the organization: ≤10 km: 30 · ≤25 km: 26 · ≤75 km: 20 · ≤200 km: 13 · ≤500 km: 7 · farther: 3 |
| Condition | 20 | new 20 · like new 18 · good 15 · fair 8 |
| Urgency | 20 | the request's priority score, scaled to 20 |

Lots are taken in score order until the need is covered. Ties go to the nearer lot, then the
older donation. Each lot's remaining stock is tracked across the whole run, so one run never
promises the same item twice and never proposes more than a request still needs.

Hard rules: matching never recommends stock that breaks them, and it shows the reason:

| Items | Minimum condition | Why |
| --- | --- | --- |
| Thermal wear, socks | like new | worn next to the skin (hygiene) |
| Room heaters | good | must work safely |
| Any item | | a pairing an administrator rejected is never proposed again |

### Bol ke bataiye: Hindi, Hinglish and English requests

| Reads | How |
| --- | --- |
| Items | Hindi, Hinglish and English names: कंबल / kambal / blanket, रजाई / razai, स्वेटर, मोजे / moze, दस्ताने / dastane, and others |
| Quantities | digits (Western or Devanagari), number words in all three languages, "दो सौ" (200), "डेढ़ सौ" (150), "two dozen" (24). Words that are also ordinary words, such as "do", only count next to an item. |
| People | a stated total (60 लोग / log / people). Otherwise children, elderly people and other groups are added up. Families are reported but never turned into a head count. |
| Urgency | cue words: तुरंत / turant → critical; जल्दी / jaldi / urgent / aaj raat → high; and "koi jaldi nahi" → low |
| City and place | city names with Hindi spellings, and the kind of place: रैन बसेरा (night shelter), अनाथालय (orphanage) and more |

Spelling variants are normalised (nukta, chandrabindu, Devanagari digits, invisible joiners),
but evidence is quoted exactly as written. The parser only drafts the form: the organization
checks every field, and an administrator reviews the request as usual.

### Cold-wave watch: warmth appeals

The watch (`backend/app/ai/appeals.py`) answers one question each evening: when the cold
arrives, what will still be missing, and where?

1. It reads every city's forecast with the IMD criteria above. A city with a watch, a cold wave
   or a severe cold wave is at risk.
2. It runs the matcher in memory over every open need and all eligible stock, with priorities
   worked out from the same forecast, exactly as **Run AI matching** would. Nothing is saved.
3. Whatever the matcher cannot cover in a city at risk is that city's shortfall. Each city with
   a shortfall gets an appeal: what is missing, for how many people, and when the cold
   arrives, in English and Hindi.

| Appeals are ranked by | then | then |
| --- | --- | --- |
| how severe the cold is: severe cold wave, cold wave, watch | how soon it starts | how much is missing |

The admin's report also lists the cities at risk whose needs current stock can cover (approve
the AI matches) and the cities at risk with no open request (worth a call to partners there).
Donations are not earmarked: a donor who answers an appeal is told that AI matching sends
their items to the request that needs them most, and the next watch counts them.

### Deliver before the cold: delivery deadlines

Matching decides what goes where; the deadline says by when. It is worked out in
`backend/app/services/deadlines.py`, outside the engine, and it only orders and labels
deliveries. It never changes one.

1. **When the cold arrives.** The first night from today on which the destination's forecast
   meets IMD's criteria (a one-night watch counts). The delivery should be handed over by
   nightfall, 18:00 IST, that day.
2. **How long the trip takes.** The straight-line distance times 1.3 for winding roads, at an
   average of 30 km/h with hill roads and stops. Chandigarh to Delhi, 239 km, takes about 10 hours.
3. **When to leave.** Nightfall minus the trip, rounded down to the half hour. For a delivery
   already on the road, WinterCare estimates the arrival from the time it was picked up.

| State | When |
| --- | --- |
| At risk | Even leaving now, it would arrive after nightfall. On the road: it is expected after nightfall. |
| Tight | Less than 12 hours to spare |
| Ahead of the cold | 12 hours or more to spare |
| No cold wave, no forecast | No night in the 7-night forecast meets the criteria, or no forecast is in use |

The admin's Distribution page and each volunteer's **My tasks** list deliveries soonest cold
first. The admin also sees how many deliveries are racing the cold, and a warning when one may
arrive late: send it at once, or cancel it and approve a closer donation.

### Donation check

Donors describe a donation in plain words. The classifier finds item mentions (including local
terms such as razai, monkey cap and muffler), the quantity before or after each item, the
condition, and words that suggest damage. If the donor also filled in item lines, it reports
where the two agree or differ, so the reviewing admin knows what to check. Its confidence is an
agreement score, not a statistical probability.

## Safety, transparency and privacy

- **A person approves every allocation.** Every engine response that ranks or scores says
  `"human_review": "required"`, and nothing is ever approved automatically. The cold-wave watch
  only asks donors for help; it never allocates anything.
- **No item is allocated twice, even under concurrent use.** Stock is reserved with conditional
  database updates that succeed only if enough is still available. Database CHECK constraints
  are a second guard. A partial unique index allows only one active volunteer per allocation.
  The backend tests include two administrators approving at the same moment.
- **Fulfilment means delivery.** A request becomes fulfilled only when every requested item has
  been delivered, not when it has been allocated.
- **A full audit trail.** Every stock change is a row in an append-only inventory ledger.
- **Transparent ranking.** Every factor behind a priority or a match is shown with its points.
  The what-if slider lets an admin see how sensitive the order is to the forecast.
- **Privacy by role.**
  - The public map and the warmth appeals show city-level numbers only, and so does the text
    anyone shares on WhatsApp.
  - The scheduled watch's input, which includes organization names and locations, is served
    only to a caller with `WATCH_TOKEN`, and is switched off without it.
  - Organizations do not see donor names.
  - Donors do not see volunteer names or anyone's contact details.
  - Another user's records are reported as "not found".
- **Honest labels.** The demo forecast is labelled wherever it appears, including in appeals
  shared on WhatsApp. If the live forecast fails, the app says it is using typical January lows.
  The voice panel says that Chrome and Edge send audio to Google or Microsoft for speech
  recognition, and that WinterCare receives only the text.

## AWS: two Lambda functions and a nightly schedule

The AI engine is also packaged for AWS, defined with **AWS SAM** in
[aws/template.yaml](aws/template.yaml). It is built and run locally with the open-source **AWS
SAM CLI** and AWS's Lambda runtime image in Docker.

- **The engine as a Lambda function behind an HTTP API**, with six routes: `/health`,
  `/classify`, `/priority`, `/match`, `/parse-request` and `/watch`.
- **The cold-wave watch as a scheduled Lambda function.** An **EventBridge Scheduler** schedule,
  `cron(0 18 * * ? *)` in the `Asia/Kolkata` time zone, invokes `ColdWaveWatchFunction` every
  evening. It reads the backend's open needs, stock and forecast, runs the watch in the
  function, and posts the appeals back. Both calls carry a shared `WATCH_TOKEN`, and the
  backend checks the report before storing it. Locally, `sam local invoke` runs the function
  against the backend on your machine, and the dashboard then shows "nightly schedule · AWS
  Lambda (SAM local)".
- **Same code.** Both functions share one package: the engine's 14 source files and the watch's
  handler (15 files, about 117 KB). A staging script proves it needs nothing beyond the standard
  library. Backend tests check that the Lambda returns exactly what the in-process engine
  returns, and run the scheduled function against the real API.
- **Switchable.** Set `AI_ENGINE=lambda` in `backend/.env` and the app calls the Lambda (via
  `sam local start-api`) for matching, the request parser, the donation check and **Run the
  watch now**. The AI matching page and the watch report show where the engine ran.
- **Safe fallback.** The backend checks every Lambda answer: the same engine version, every
  need covered, and no proposal beyond a request's need or a donation's stock. If the Lambda is
  down, slow or wrong, the backend uses the built-in engine and says so.
- **Not deployed.** No AWS account or credentials are needed, and the project never runs
  `sam deploy` or `sam sync`.

Commands, routes and sample events are in [aws/README.md](aws/README.md).

## Built for ₹0

| Part | Cost | How |
| --- | --- | --- |
| AI | ₹0 | rule-based Python, with no model API, GPU or key |
| Weather | ₹0 | [Open-Meteo](https://open-meteo.com/): free for non-commercial use, no key, one cached request for all cities. Or the bundled demo scenario, offline. |
| Speech | ₹0 | the browser's built-in Web Speech API (Chrome, Edge). Typing works in any browser. |
| Map | ₹0 | drawn in SVG from latitude and longitude, with no map tiles or geocoding API |
| Sharing | ₹0 | a `wa.me` link: WhatsApp opens with the appeal ready to send, with no API or key |
| AWS | ₹0 | AWS SAM CLI and the Lambda runtime image run locally in Docker, with no AWS account. The nightly schedule is defined in the template; locally the function is invoked by hand. |
| Database | ₹0 | SQLite, a single file |
| Fonts, icons | ₹0 | Fraunces (SIL Open Font License, self-hosted) and Lucide (ISC License) |

## Run it locally

You need **Python 3.13** and **Node.js 22.12 or newer**. Docker and the AWS SAM CLI are only
needed for the Lambda; see [aws/README.md](aws/README.md). The commands are for PowerShell on
Windows. On macOS or Linux, use `.venv/bin/python` and `cp`.

**Backend** (http://127.0.0.1:8000, API docs at `/docs`):

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
Copy-Item .env.example .env        # then set SECRET_KEY in .env (the file shows how to generate one)
.\.venv\Scripts\python.exe -m app.seed --reset
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
```

`python -m app.seed --reset` **deletes and recreates every table**, then loads the demo data:
16 cities, 23 accounts, past deliveries and open needs. Add `--minimal` for only the small worked
example.

**Frontend** (http://localhost:5173; Vite forwards `/api` to the backend):

```powershell
cd frontend
npm install
npm run dev
```

**Settings** in `backend/.env`:

| Setting | Values |
| --- | --- |
| `WEATHER` | `demo`: the bundled cold-wave scenario, which works offline and is the same every time · `live`: Open-Meteo · `off`: typical January lows only |
| `AI_ENGINE` | `local` (default) · `lambda`: the SAM local API at `AI_LAMBDA_URL`, falling back to local |
| `SECRET_KEY` | required, at least 32 characters; signs login tokens |
| `WATCH_TOKEN` | optional, at least 32 characters: lets the scheduled watch function read its input and report back. Without it, admins still run the watch from the dashboard. |

## Tests

```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest      # 355 tests
cd ..\frontend
npm run lint                              # oxlint, warnings fail the check
npm run build
```

The backend tests cover the engine (cold-wave criteria, priority, matching, the Hindi and
Hinglish parser), every API route and role, the workflow from donation to delivery, concurrent
approvals, the Lambda handler and its parity with the in-process engine, the Lambda fallback,
the weather modes, the Warmth Map, the donor journey, the cold-wave watch and its scheduled
function, delivery deadlines, and the demo seed. During development, each
feature was also exercised end to end in Microsoft Edge at desktop and phone widths, with
browser scripts that are not part of this repository.

## Project structure

```
WinterCare/
├── frontend/                React app (JavaScript, JSX)
│   └── src/
│       ├── pages/           public pages and the role-based app under /app
│       ├── components/      ui, weather (radar), warmth (map), appeals, distribution, voice, journey, ai
│       ├── hooks/           data loading, speech recognition
│       └── services/        API calls
├── backend/                 FastAPI app
│   ├── app/
│   │   ├── ai/              the AI engine: pure Python, standard library only
│   │   ├── api/             REST routes under /api
│   │   ├── services/        workflow, inventory, matching, fulfilment, deadlines, weather, warmth map, journey, watch
│   │   ├── models/          SQLAlchemy models
│   │   ├── schemas/         Pydantic request and response models
│   │   ├── core/            settings, security, enums, the city list
│   │   ├── database/        engine, session, base model
│   │   └── seed.py          demo data (seed_story.py adds the cold-wave story)
│   └── tests/               pytest
├── aws/                     AWS SAM template (two functions), the watch's handler, staging script, sample events
└── docs/screenshots/
```

## Limitations

- **Rule-based, not machine learning.** This was a deliberate choice, for explanations and
  repeatable results. The weights are reasoned judgements, not values fitted to data.
- **Approximate climate data.** City coordinates, elevations and typical January lows are
  approximations kept in the code. WinterCare covers 16 cities in North and North-East India.
- **Rough road times.** Delivery deadlines assume 1.3 times the straight-line distance at
  30 km/h. They know nothing of closed passes, snow or traffic, and the roads to Leh usually
  close in winter.
- **Voice needs Chrome or Edge and an internet connection.** Typing works everywhere.
- **Invented demo data.** The people, organizations and the demo forecast are made up. With
  `WEATHER=live`, forecasts are real.
- **Runs locally.** It has not been deployed. SQLite suits one machine; the database layer is
  SQLAlchemy, and the partial unique index is also declared for PostgreSQL. The nightly schedule
  only fires once deployed; locally, run the watch from the admin dashboard or with
  `sam local invoke`.

## Credits

- Weather data by [Open-Meteo.com](https://open-meteo.com/), licensed under
  [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
- Cold-wave criteria from the India Meteorological Department's
  [FAQ on Cold Wave](https://internal.imd.gov.in/section/nhac/dynamic/faq.pdf).
  WinterCare is not affiliated with IMD.
- Icons by [Lucide](https://lucide.dev/) (ISC License). The display font is
  [Fraunces](https://fonts.google.com/specimen/Fraunces) (SIL Open Font License).
- The [AWS SAM CLI](https://github.com/aws/aws-sam-cli) (Apache License 2.0) and the public AWS
  Lambda base image for Python, from Amazon Web Services.
