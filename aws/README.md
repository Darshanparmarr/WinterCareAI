# WinterCare AI engine on AWS Lambda (AWS SAM, run locally)

The WinterCare AI engine handles donation classification, request priority scoring and
donation-to-request matching. This folder packages it as an **AWS Lambda function behind an
HTTP API**, defined with **AWS SAM** (`template.yaml`) and built and run locally with the
open-source **AWS SAM CLI**.

> **Not deployed to AWS.** Everything here runs on your machine in Docker, using AWS's
> Lambda runtime image. No AWS account, credentials or paid services are needed. The project
> never runs `sam deploy` or `sam sync`.

## How it fits together

```
backend/app/ai/          the engine: pure Python functions, standard library only
  classifier.py          free-text donation -> items, quantities, conditions, checks
  coldwave.py            night-time low forecast -> cold-wave outlook by IMD's criteria
  priority.py            relief request (+ its city's forecast) -> score 0-100 with explained factors
  matching.py            needs + stock -> ranked, explained recommendations
  request_parser.py      a request in Hindi, Hinglish or English -> a draft of the request form
  lambda_handler.py      Lambda entry point: HTTP event -> engine -> JSON response
aws/
  stage_engine.py        copies only the engine's modules into .build/engine (the CodeUri)
  template.yaml          SAM template: one function, five HTTP API routes
  events/*.json          sample events for sam local invoke
```

The FastAPI backend and the Lambda function run **the same engine code**. The Lambda package
holds only the engine's 13 source files (about 98 KB), with no web framework, database layer,
`.env` or database file. `stage_engine.py` proves this before every build: it imports the staged
package with site-packages disabled, so any third-party import fails the build.

| Route            | Input                                                  | Output                                   |
| ---------------- | ------------------------------------------------------ | ---------------------------------------- |
| `GET /health`    | none                                                   | engine name and version                  |
| `POST /classify` | `description`, optional `items` the donor listed       | items, conditions, consistency checks    |
| `POST /priority` | urgency, people affected, city, dates, items, stock, optional `forecast` | score, level, six factors, caveats, cold-wave outlook |
| `POST /match`    | open `needs`, available `lots`, optional `blocked_pairs` | recommendations, unmet quantity, exclusions |
| `POST /parse-request` | `text`: a request said or typed in Hindi, Hinglish or English | draft request: items, people, urgency, city, place, title, English summary |

Every response that ranks or scores says `"human_review": "required"`. The engine only
recommends, and an administrator approves every allocation in the app. Invalid input returns
HTTP 400 with a readable message. Unexpected errors return a generic 500, and the details go
only to the function log.

## Run it

Prerequisites: [Docker Desktop](https://www.docker.com/products/docker-desktop/) running,
[AWS SAM CLI](https://docs.aws.amazon.com/serverless-application-model/latest/developerguide/install-sam-cli.html),
and Python 3.13 (or add `--use-container` to `sam build`).

PowerShell, from the repository root:

```powershell
$env:SAM_CLI_TELEMETRY = '0'                      # optional: no usage metrics sent to AWS
python aws/stage_engine.py                        # stage the engine (re-run after engine changes)
cd aws
sam validate --lint                               # check the template (local)
sam build                                         # build into .aws-sam/
sam local invoke AiEngineFunction -e events/match.json
sam local start-api --port 3000                   # local HTTP API; Ctrl+C to stop
```

In a second terminal, while `start-api` is running:

```powershell
curl.exe http://127.0.0.1:3000/health
curl.exe -X POST http://127.0.0.1:3000/classify -H "Content-Type: application/json" `
  -d '{\"description\": \"12 woollen caps, brand new, and 3 blankets in good condition\"}'
```

The first `sam local` command downloads the public Lambda Python image (about 800 MB, no
account needed). On bash or zsh, the commands are the same apart from the environment
variable syntax and quoting.

## Use it from the app

By default the backend runs the engine in-process. To make the app use the Lambda instead,
keep `sam local start-api --port 3000` running and start the backend with:

```powershell
cd backend
$env:AI_ENGINE = 'lambda'          # or set AI_ENGINE=lambda in backend/.env
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
```

AI matching and the donation form's "Fill items from description" then call the Lambda. The
AI matching page shows where the engine runs ("AWS Lambda via SAM local · connected") and
which runtime produced the last run.

Before any result from the Lambda is used, the backend checks it: the same engine version,
every open need covered, and no proposal beyond a request's need or a donation's stock. If the
Lambda is not running, times out or answers with anything unexpected, the backend falls back
to the built-in engine and the page says why. Approving a recommendation is the same either way:
an administrator decides, and the database's conditional updates reserve the stock.

## What the sample events show

| Event            | Result                                                                                       |
| ---------------- | -------------------------------------------------------------------------------------------- |
| `health.json`    | `200`, `rules-v3`                                                                            |
| `classify.json`  | `review`: the description mentions 10 pairs of socks that are missing from the item list     |
| `priority.json`  | `81/100`, critical: reported critical, severe cold wave forecast in Leh (IMD criteria met 3 nights in a row), 60 people affected |
| `match.json`     | Shimla shelter's 20 blankets: 15 from donation 1 (4 km) + 5 from donation 2 (9 km). Leh: 25 new thermal sets; 5 used sets held back by the hygiene rule |
| `parse_request.json` | Hindi: 40 blankets and 20 jackets for 60 people at a night shelter in Delhi, critical (“तुरंत”) |
| `invalid.json`   | `400`: `urgency must be one of: low, medium, high, critical.`                                |

The same events are checked in the backend test suite (`backend/tests/test_lambda_handler.py`),
together with parity tests showing that the Lambda returns exactly what the in-process engine returns.
