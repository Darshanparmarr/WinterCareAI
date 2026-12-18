# WinterCare AI: 3-minute demo video script

**Target length: 2:55** (YouTube limit for the hackathon: 3:00). The narration is about 360 words,
which leaves room for clicks and short pauses at a calm pace. Record scene by scene, then join
the clips: a retake then costs one scene, not the whole video.

The one line the video must leave behind:
**"WinterCare sees the cold wave coming and moves warmth there first."**

---

## Before you record

1. **Settings** in `backend/.env`:
   - `WEATHER=demo`: the invented cold-wave scenario. Delhi is only served first with it.
   - `AI_ENGINE=lambda`: for the AWS moments in scenes 4 and 7. If you skip the Lambda, leave it
     as `local` and use the alternatives in scenes 7 and 8.
   - `WATCH_TOKEN=<a long random string>`: lets the nightly watch function report back in scene
     7. Generate it like `SECRET_KEY`.
2. **Lambda** (only with `AI_ENGINE=lambda`): start Docker Desktop, then in PowerShell from the
   repository root:
   ```powershell
   $env:SAM_CLI_TELEMETRY = '0'
   backend\.venv\Scripts\python.exe aws/stage_engine.py
   cd aws
   sam build
   sam local start-api --port 3000
   ```
   Warm it up from a second terminal. The first call starts a container and is slow:
   ```powershell
   curl.exe http://127.0.0.1:3000/health
   curl.exe http://127.0.0.1:3000/health
   ```
3. **Fresh demo data, right before recording.** This deletes your local database and reloads the
   demo data:
   ```powershell
   cd backend
   .\.venv\Scripts\python.exe -m app.seed --reset
   ```
4. **Start the app.** Run the backend (`uvicorn ... --port 8000`) and the frontend
   (`npm run dev`), as in the README.
5. **The watch terminal for scene 7.** Open a third PowerShell window in `aws/`, set the token
   there so it never appears on screen, and run the watch once as a warm-up:
   ```powershell
   $env:SAM_CLI_TELEMETRY = '0'
   $env:WATCH_TOKEN = '<the same value as in backend/.env>'
   sam local invoke ColdWaveWatchFunction -e events/nightly_watch.json --parameter-overrides WatchToken=$env:WATCH_TOKEN
   ```
   It should end with `"status": "ok"` and three appeals. Clear the screen (`cls`) and leave the
   command in the history (press the up arrow on camera).
6. **Log in ahead of time.** The app keeps one login per browser profile, so use separate
   windows:
   - Edge: **admin** (`admin@wintercare.demo`).
   - Edge InPrivate window: **Raghav**, the Delhi shelter (`raghav@wintercare.demo`). Open
     **Relief requests → New request**, click **Speak** once, and allow the microphone.
   - Chrome, or a second Edge profile: **Harpreet**, the donor (`harpreet@wintercare.demo`).
   - The password for all of them is `WinterCare@2026`.
7. **Screen.** 1920 × 1080, browser zoom 110 to 125 %. Hide the bookmarks bar and turn on Do not
   disturb.
8. **Recorder.** Clipchamp (built into Windows 11) or OBS Studio. Both are free.
9. **Tab for scene 8.** Open the GitHub README at **How it works**, scrolled to the first
   diagram.

---

## The script

### 1. Hook (0:00 to 0:13)

**Show:** the landing page, scrolled to the public Warmth Map. Hold still.

**Say:**
> Every winter, cold waves sweep across North India. Donated blankets often sit in one city,
> while a night shelter a few hours away runs out on the coldest night. WinterCare AI sees the
> cold wave coming, and moves warmth there first.

### 2. Cold-Wave Radar (0:13 to 0:29)

**Show:** the admin dashboard. Scroll to the **Cold-Wave Radar** and rest the pointer on Delhi's
red cells.

**Say:**
> This is the admin dashboard. The Cold-Wave Radar reads a week of forecasts for sixteen cities
> with the India Meteorological Department's cold-wave criteria. Severe cold waves are coming to
> Delhi, Manali and Leh, and that raises the priority of their requests.

### 3. Warmth Map and the what-if (0:29 to 0:45)

**Show:** scroll up to the **Warmth Map**. Drag **What if it gets colder?** to **−4 °C**. Point at
Jaipur moving to the top of **Matching order under the what-if**. Click **Back to the forecast**.

**Say:**
> The Warmth Map colours every city by its outlook and sizes it by what it still needs. Four
> degrees colder? Jaipur's request jumps to the top of the queue. It's for planning: nothing is
> saved.

### 4. AI matching and the deadline (0:45 to 1:20)

**Show:** **AI matching** → **Run AI matching**. Let the success message stay on screen for a
moment: with the Lambda on, it ends "Computed by the AWS Lambda function (run locally with AWS
SAM)". Scroll to **Jackets for rough sleepers at the night shelter** (Delhi). Point at the
recommendation of 40 jackets from Chandigarh and its four score bars. Open **Why this
priority?**, then click **Approve**. Open **Distribution**: the Delhi jackets are first, and
**Before the cold** says "Leave Chandigarh by …, 7:30 am". Rest the pointer there.

**Say:**
> Delhi and Jaipur both need jackets, and Chandigarh has forty-five. Jaipur has waited longer,
> but Delhi faces a severe cold wave now. I run AI matching. Delhi's night shelter gets forty
> jackets first, and every point of the score is explained. The AI only recommends; I approve.
> And the delivery gets a deadline: leave Chandigarh by the morning the cold reaches Delhi.

**Between takes, off camera:**
1. As admin, on **Distribution**, click **Assign** on the Delhi allocation, pick **Rohan Verma**,
   and click **Assign volunteer**.
2. Log in as **volunteer** (`volunteer@wintercare.demo`, one click on the login page).
3. In **My tasks**, click **Accept task**, then **Mark picked up**, then **Mark delivered**.

### 5. Bol ke bataiye (1:20 to 1:45)

**Show:** Raghav's window. **Relief requests → New request**. Choose **हिन्दी**, click **Speak**,
say the Hindi line, then click **Stop** and **Fill the form**. Point down the **Understood**
cards.

**Say:**
> Relief organizations don't think in forms. They talk. This Delhi shelter just says what it
> needs, in Hindi:

**Speak:**
> हमें दिल्ली के रैन बसेरे में साठ लोगों के लिए चालीस कंबल और बीस जैकेट चाहिए। आज रात बहुत ठंड है,
> तुरंत ज़रूरत है।
>
> *Hamein Dilli ke rain basere mein saath logon ke liye chaalis kambal aur bees jacket chahiye.
> Aaj raat bahut thand hai, turant zaroorat hai.*
>
> (We need 40 blankets and 20 jackets for 60 people at Delhi's night shelter. It's very cold
> tonight; we need them urgently.)

**Say:**
> WinterCare fills the form: forty blankets, twenty jackets, sixty people, critical, in Delhi,
> at a night shelter. And it shows the words each answer came from.

**If the microphone mishears:** click the **Hindi** example instead, then **Fill the form**. It
is the same sentence.

### 6. Donor Warmth Journey (1:45 to 2:01)

**Show:** Harpreet's window. Open **My donations**, reload, and click **Follow its journey** on the
45 jackets. Point at the **Why WinterCare AI sent it here** panel, then down the five ticked
steps.

**Say:**
> Harpreet's Warmth Journey shows every step of her donation, and why her jackets went to Delhi:
> the forecast there showed a severe cold wave.

**If you skipped the volunteer steps:** the journey still shows the cold-wave reason, with
"Volunteer assigned" marked **Next**. The line works as it is.

### 7. The nightly watch on AWS Lambda (2:01 to 2:37)

**Show:**
1. The watch terminal: press the up arrow and Enter. Let the final line appear, with
   `"status": "ok"` and the three appeals: Leh, Srinagar and Jaipur.
2. Harpreet's window: open the **Dashboard** and reload. **Tonight's warmth appeals** now says
   "nightly schedule · AWS Lambda (SAM local)". Rest the pointer on Srinagar's Hindi line.
3. Click **Donate for Srinagar**. The form opens with the sleeping bags already in it. Point at
   "Answering the Srinagar appeal", then close the form without submitting. (Each card also has
   **Share on WhatsApp**; leave it on screen, there is no need to click it.)

**Say:**
> And WinterCare doesn't wait to be asked. Every evening at six, a second AWS Lambda function
> on an EventBridge schedule runs AI matching against the forecast, and finds what the cold will
> find missing. Here I run it with SAM local. Leh, Srinagar and Jaipur will be short, so donors
> get appeals, in English and Hindi. One click, and the form is ready.

**Without the Lambda:** as admin, press **Run the watch now** on the dashboard instead of step 1,
and say "Every evening at six, an AWS Lambda function on an EventBridge schedule runs this
watch. Here I run it from the dashboard." in place of the second and third sentences.

### 8. Under the hood and close (2:37 to 2:55)

**Show:**
1. The GitHub README's architecture diagram, for about 5 seconds.
2. The landing page, scrolled to **Tonight's warmth appeals**, with the repository URL as a
   caption: `github.com/Darshanparmarr/WinterCareAI`.

**Say:**
> Under the hood, the AI is rule-based and explainable, in plain Python, and the same engine runs
> in the backend or as AWS Lambda functions built with AWS SAM. Over three hundred tests, and
> zero rupees to run. WinterCare AI sees the cold wave coming, and moves warmth there first.

---

## Uploading

- **Title:** WinterCare AI: sees the cold wave coming, moves warmth there first (Winter Hacks 2026)
- **Description:**
  > WinterCare AI is a winter relief platform for North India. It reads the forecast with IMD's
  > cold-wave criteria, ranks relief requests, and recommends explained donation-to-request
  > matches that an administrator approves, each with a deadline to arrive before the cold.
  > Every evening a scheduled watch raises appeals to donors, in English and Hindi and ready to
  > share on WhatsApp, for whatever the cities in the cold's path will still be missing. It also takes requests spoken in Hindi,
  > Hinglish or English, and shows donors where their donation went. The AI engine also runs as AWS Lambda functions with AWS SAM (locally),
  > including the nightly watch on an EventBridge schedule. Built for ₹0. The demo forecast in
  > this video is invented and is labelled as such in the app.
  >
  > Code: https://github.com/Darshanparmarr/WinterCareAI
- **Visibility:** whatever the hackathon rules ask for, public or unlisted. Under audience,
  choose "No, it's not made for kids".
- **Afterwards:** put the link in `README.md`, where the comment
  `<!-- TODO before submission: add the YouTube demo link here. -->` is.
