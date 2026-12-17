# WinterCare AI

**Smart Winter Relief, Donation & Resource Coordination Platform**

WinterCare AI connects donors, volunteers and relief organizations. It uses explainable,
AI-assisted matching to route winter-essential donations (blankets, jackets, sweaters, heaters)
to the community requests that need them most — with a human approving every allocation.

> Built for **Winter Hacks 2026** (17–20 December 2026). Work in progress.

## Tech stack

| Layer    | Technology                                                        |
| -------- | ----------------------------------------------------------------- |
| Frontend | React, Vite, JavaScript (JSX), Tailwind CSS, React Router, Axios  |
| Backend  | Python, FastAPI, Pydantic, SQLAlchemy, SQLite                     |
| AI       | Rule-based classification, priority scoring and matching engine   |
| AWS      | AWS SAM (open source) + Python AWS Lambda, run locally with SAM CLI |

### AWS

The AI engine is also packaged as an **AWS Lambda function with an HTTP API, defined with AWS
SAM** and built and run locally with the SAM CLI (`sam build`, `sam local invoke`,
`sam local start-api`). It runs the same engine code as the backend. It is not deployed to
AWS. See [aws/README.md](aws/README.md).

Full setup instructions, architecture and AI methodology will be added as the project develops.
