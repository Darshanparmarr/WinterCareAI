# WinterCare AI

**WinterCare sees the cold wave coming and moves warmth there first.**

## The problem

Every winter, cold waves sweep across North India. People in night shelters, temporary housing
or sleeping outdoors face the worst of it. Help exists, but it is hard to direct: donated
blankets sit in one city while a shelter a few hours away runs out on the coldest night.
Requests are served in the order they arrive, not by who is about to face a cold wave. Relief
groups describe their needs in Hindi or Hinglish, not in tidy forms. And donors rarely learn
where their blanket went.

## What WinterCare does

WinterCare AI connects donors, relief organizations, volunteers and administrators.

- **Cold-Wave Radar:** reads the next seven nights' forecast for 16 cities in North and
  North-East India with the India Meteorological Department's cold-wave criteria. A coming
  cold wave raises the priority of that city's requests.
- **AI matching:** recommends which donation should go to which request, ranked and explained
  point by point. An administrator approves every allocation, and the database makes sure no
  item is ever allocated twice.
- **Cold-wave watch and warmth appeals:** every evening, a scheduled job works out what each
  city in the cold's path will still be missing, and asks donors for it in English and Hindi.
  One click opens a donation form already filled in, and anyone can forward an appeal on
  WhatsApp.
- **Deliver before the cold:** every delivery gets a deadline, nightfall on the night the cold
  reaches its city. Admins and volunteers see deliveries soonest cold first, with when each must
  leave, and any that would arrive too late are flagged.
- **Bol ke bataiye ("say it and tell us"):** organizations speak or type a request in Hindi,
  Hinglish or English, and WinterCare drafts the form, quoting the words each answer came from.
- **Warmth Map, what-if cold snap and Donor Warmth Journey:** see where warmth is moving, test
  how the queue changes if it gets colder, and show each donor where their donation went and why.

## Where AWS fits

The AI engine is packaged with **AWS SAM** as two **AWS Lambda** functions (Python 3.13):

- **The engine behind an HTTP API** (six routes: classify, priority, match, parse a request,
  watch, health). With one setting, the app runs matching, the Hindi parser and the watch on
  the Lambda. If the Lambda is down or returns anything that doesn't add up, the app falls back
  to the built-in engine and says so.
- **The nightly cold-wave watch**, invoked by an **Amazon EventBridge Scheduler** schedule at
  18:00 IST. It reads open needs, stock and the forecast from the backend, runs the watch, and
  posts the appeals back with a shared token.

Both are built and run locally with the open-source **AWS SAM CLI** and AWS's Lambda runtime
image (`sam build`, `sam local invoke`, `sam local start-api`). The backend and the Lambda run
exactly the same code, and the tests check that they give the same answers.

## How it's built

The AI is rule-based and deterministic: every score is a sum of named factors that the app
shows, so an administrator can check every number. React, Vite and Tailwind on the front end;
FastAPI, SQLAlchemy and SQLite on the back end; live forecasts from Open-Meteo. 355 automated
tests. It costs ₹0 to run: no paid APIs, no API keys, no cloud bill.

Honest notes: the demo forecast, people and organizations are invented, and the app labels the
demo forecast wherever it appears. The project runs locally and is not deployed.

**Code:** https://github.com/Darshanparmarr/WinterCareAI

**Demo video (2:53):** https://youtu.be/88AYwkbIh6Y
