# WinterCare AI: 3-minute demo video script

**Target length: 2:50** (YouTube limit for the hackathon: 3:00). The narration is about 360 words,
which leaves room for clicks and short pauses at a calm pace. Record scene by scene, then join
the clips: a retake then costs one scene, not the whole video.

The one line the video must leave behind:
**"WinterCare sees the cold wave coming and moves warmth there first."**

---

## Before you record

1. **Settings** in `backend/.env`:
   - `WEATHER=demo`: the invented cold-wave scenario. Delhi is only served first with it.
   - `AI_ENGINE=lambda`: for the AWS moment in scene 7. If you skip the Lambda, leave it as
     `local` and use the alternative line in scene 7.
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
5. **Log in ahead of time.** The app keeps one login per browser profile, so use separate
   windows:
   - Edge: **admin** (`admin@wintercare.demo`).
   - Edge InPrivate window: **Raghav**, the Delhi shelter (`raghav@wintercare.demo`). Open
     **Relief requests → New request**, click **Speak** once, and allow the microphone.
   - Chrome, or a second Edge profile: **Harpreet**, the donor (`harpreet@wintercare.demo`).
   - The password for all of them is `WinterCare@2026`.
6. **Screen.** 1920 × 1080, browser zoom 110 to 125 %. Hide the bookmarks bar and turn on Do not
   disturb.
7. **Recorder.** Clipchamp (built into Windows 11) or OBS Studio. Both are free.
8. **Tab for scene 7.** Open the GitHub README at **How it works**, scrolled to the first
   diagram.

---

## The script

### 1. Hook (0:00 to 0:14)

**Show:** the landing page, scrolled to the public Warmth Map. Hold still.

**Say:**
> Every winter, cold waves sweep across North India. Donated blankets often sit in one city,
> while a night shelter a few hours away runs out on the coldest night. WinterCare AI sees the
> cold wave coming, and moves warmth there first.

### 2. Cold-Wave Radar (0:14 to 0:34)

**Show:** the admin dashboard. Scroll to the **Cold-Wave Radar** and rest the pointer on Delhi's
red cells.

**Say:**
> This is the admin dashboard. The Cold-Wave Radar reads the next seven nights' forecast for
> sixteen cities, using the India Meteorological Department's cold-wave criteria. Today's demo
> forecast puts severe cold waves in Delhi, Manali and Leh, and that raises the priority of
> requests from those cities.

### 3. Warmth Map and the what-if (0:34 to 0:54)

**Show:** scroll up to the **Warmth Map**. Drag **What if it gets colder?** to **−4 °C**. Point at
Jaipur moving to the top of **Matching order under the what-if**. Click **Back to the forecast**.

**Say:**
> The Warmth Map shows every city, coloured by its cold-wave outlook and sized by what it still
> needs. What if it gets four degrees colder? Jaipur's watch becomes a severe cold wave, and its
> request moves to the top of the queue. It's for planning: nothing is saved.

### 4. AI matching (0:54 to 1:32)

**Show:** **AI matching** → **Run AI matching**. Let the success message stay on screen for a
moment: with the Lambda on, it ends "Computed by the AWS Lambda function (run locally with AWS
SAM)". Scroll to **Jackets for rough sleepers at the night shelter** (Delhi). Point at the
recommendation of 40 jackets from Chandigarh and its four score bars. Open **Why this
priority?**, then click **Approve**.

**Say:**
> Delhi and Jaipur both need jackets, and Chandigarh has forty-five. Jaipur has waited longer,
> but Delhi faces a severe cold wave now. I run AI matching. Delhi's night shelter gets forty
> jackets first, and every point of the score is explained: quantity, distance, condition and
> urgency. Here's why Delhi is critical. The AI only recommends. I approve, and the database
> makes sure no item is ever allocated twice.

**Between takes, off camera:**
1. As admin, open **Distribution**, pick **Rohan Verma** for the Delhi allocation, and click
   **Assign volunteer**.
2. Log in as **volunteer** (`volunteer@wintercare.demo`, one click on the login page).
3. In **My tasks**, click **Accept task**, then **Mark picked up**, then **Mark delivered**.

### 5. Bol ke bataiye (1:32 to 1:58)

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

### 6. Donor Warmth Journey (1:58 to 2:18)

**Show:** Harpreet's window. Open **My donations**, reload, and click **Follow its journey** on the
45 jackets. Point at the **Why WinterCare AI sent it here** panel, then down the five ticked
steps.

**Say:**
> Harpreet donated those jackets in Chandigarh, and a volunteer has since delivered them. Her
> Warmth Journey shows every step, and why her jackets went to Delhi: the forecast there showed
> a severe cold wave. Volunteers and contacts stay private.

**If you skipped the volunteer steps:** the journey still shows the cold-wave reason, with
"Volunteer assigned" marked **Next**. Change the first sentence to "Harpreet donated those
jackets in Chandigarh."

### 7. Under the hood (2:18 to 2:40)

**Show:**
1. The GitHub README's architecture diagram, for about 5 seconds.
2. The terminal running `sam local start-api`, with its invoke log lines.
3. A short cut back to the AI matching page, with the **AWS Lambda via SAM local · connected**
   pill and the "Computed by the AWS Lambda function" message.

**Say:**
> Under the hood, the AI is rule-based and explainable, in plain Python. The same engine runs as
> an AWS Lambda function, built with AWS SAM. Here the app calls it through SAM local, with
> automatic fallback. Two hundred and eighty-eight tests, and zero rupees to run.

**Without the Lambda:** show the diagram, then `aws/template.yaml`, and say "The same engine is
also packaged as an AWS Lambda function with AWS SAM, and runs locally with SAM local" in place
of the second and third sentences.

### 8. Close (2:40 to 2:48)

**Show:** the landing page Warmth Map, or the admin map with Delhi's new delivered line. Show the
repository URL as a caption: `github.com/Darshanparmarr/WinterCareAI`.

**Say:**
> WinterCare AI. It sees the cold wave coming, and moves warmth there first.

---

## Uploading

- **Title:** WinterCare AI: sees the cold wave coming, moves warmth there first (Winter Hacks 2026)
- **Description:**
  > WinterCare AI is a winter relief platform for North India. It reads the forecast with IMD's
  > cold-wave criteria, ranks relief requests, and recommends explained donation-to-request
  > matches that an administrator approves. It also takes requests spoken in Hindi, Hinglish or
  > English, and shows donors where their donation went. The AI engine also runs as an AWS
  > Lambda function with AWS SAM (locally). Built for ₹0. The demo forecast in this video is
  > invented and is labelled as such in the app.
  >
  > Code: https://github.com/Darshanparmarr/WinterCareAI
- **Visibility:** whatever the hackathon rules ask for, public or unlisted. Under audience,
  choose "No, it's not made for kids".
- **Afterwards:** put the link in `README.md`, where the comment
  `<!-- TODO before submission: add the YouTube demo link here. -->` is.
