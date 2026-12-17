import { CircleStop, Mic, Sparkles } from 'lucide-react'
import { useId, useState } from 'react'
import { useSpeechRecognition } from '../../hooks/useSpeechRecognition'
import { parseRequestText } from '../../services/matchingService'
import { cn } from '../../utils/cn'
import { getErrorMessage } from '../../utils/errors'
import Alert from '../ui/Alert'
import Button from '../ui/Button'

const LANGUAGES = [
  { code: 'hi-IN', label: 'हिन्दी', name: 'Hindi' },
  { code: 'en-IN', label: 'English', name: 'English (India)' },
]

/** Sentences to try without a microphone (for example in a demo or a quiet office). */
const EXAMPLES = [
  {
    label: 'Hindi',
    text: 'हमें दिल्ली के रैन बसेरे में 60 लोगों के लिए 40 कंबल और 20 जैकेट चाहिए। आज रात बहुत ठंड है, तुरंत ज़रूरत है।',
  },
  { label: 'Hinglish', text: 'Shelter mein 35 bachche aur 10 buzurg hain. 25 sweater aur 35 jodi moze chahiye, jaldi bhejiye.' },
  { label: 'English', text: 'We need 30 blankets and 2 room heaters for 50 people at our old-age home in Shimla, urgent.' },
]

const URGENCY_LABEL = { low: 'Low', medium: 'Medium', high: 'High', critical: 'Critical' }

function Understood({ label, value, evidence }) {
  return (
    <li className="rounded-xl bg-white px-3 py-2 ring-1 ring-cream-300 ring-inset">
      <span className="block text-[11px] font-medium tracking-wide text-charcoal-500 uppercase">{label}</span>
      <span className="block text-sm font-semibold text-charcoal-900">{value}</span>
      {evidence && (
        <span className="block text-xs text-charcoal-500">
          from “<span className="text-charcoal-700">{evidence}</span>”
        </span>
      )}
    </li>
  )
}

/** What the AI read from the text, each value next to the words it came from. */
function DraftReadout({ draft }) {
  const people = draft.people_affected
    ? `${draft.people_affected} people`
    : draft.families
      ? `${draft.families} ${draft.families === 1 ? 'family' : 'families'}`
      : null
  return (
    <div className="mt-4 border-t border-orange-200/70 pt-4" aria-live="polite">
      <p className="text-sm font-semibold text-charcoal-900">
        Understood <span className="font-normal text-charcoal-500">({draft.language_label})</span>
      </p>
      <ul className="mt-2 grid gap-2 sm:grid-cols-2">
        {draft.items.map((item) => (
          <Understood
            key={item.category}
            label={item.label}
            value={item.quantity ? `${item.quantity}` : 'How many?'}
            evidence={item.evidence}
          />
        ))}
        {people && <Understood label="People affected" value={people} evidence={draft.people_evidence.join('; ')} />}
        {draft.urgency && <Understood label="Urgency" value={URGENCY_LABEL[draft.urgency]} evidence={draft.urgency_evidence} />}
        {draft.city && <Understood label="City" value={draft.city} evidence={draft.city_evidence} />}
        {draft.place && <Understood label="Place" value={draft.place.charAt(0).toUpperCase() + draft.place.slice(1)} />}
      </ul>
      {draft.notes.length > 0 && (
        <Alert tone="warning" className="mt-3">
          <ul className="list-disc space-y-0.5 pl-4">
            {draft.notes.map((note) => (
              <li key={note}>{note}</li>
            ))}
          </ul>
        </Alert>
      )}
    </div>
  )
}

/**
 * "Bol ke bataiye" (say it and tell us): an organization says or types its need in Hindi,
 * Hinglish or English, and the AI drafts the request form from it. The browser turns speech
 * into text; only the text is sent to WinterCare. Calls onDraft(draft, text) to fill the form.
 */
export default function VoiceRequestPanel({ onDraft }) {
  const id = useId()
  const [text, setText] = useState('')
  const [lang, setLang] = useState(LANGUAGES[0].code)
  const [parsing, setParsing] = useState(false)
  const [error, setError] = useState('')
  const [draft, setDraft] = useState(null)
  const speech = useSpeechRecognition({ lang, onText: setText })

  function toggleListening() {
    if (speech.listening) speech.stop()
    else speech.start(text)
  }

  async function fill() {
    if (speech.listening) speech.stop()
    if (text.trim().length < 3) {
      setError('Say or type what you need first.')
      return
    }
    setParsing(true)
    setError('')
    try {
      const result = await parseRequestText(text.trim())
      setDraft(result)
      onDraft(result, text.trim())
    } catch (err) {
      setError(getErrorMessage(err))
    } finally {
      setParsing(false)
    }
  }

  return (
    <section
      aria-labelledby={`${id}-title`}
      className="rounded-2xl border border-orange-200 bg-gradient-to-br from-amber-50 to-cream-50 p-4 sm:p-5"
    >
      <h3 id={`${id}-title`} className="flex flex-wrap items-baseline gap-x-2 font-display text-lg font-semibold text-charcoal-900">
        <span className="inline-flex items-center gap-2">
          <Mic className="size-4.5 self-center text-orange-700" aria-hidden="true" />
          Bol ke bataiye
        </span>
        <span lang="hi" className="font-sans text-sm font-normal text-charcoal-500">
          बोल के बताइए
        </span>
      </h3>
      <p className="mt-1 text-sm text-charcoal-600">
        Say or type what you need, in Hindi, Hinglish or English. WinterCare AI fills in the form below for you to check.
      </p>

      <div className="mt-3 flex flex-wrap items-center gap-2">
        {speech.supported ? (
          <>
            <Button variant={speech.listening ? 'dark' : 'primary'} size="sm" onClick={toggleListening} aria-pressed={speech.listening}>
              {speech.listening ? <CircleStop className="size-4" aria-hidden="true" /> : <Mic className="size-4" aria-hidden="true" />}
              {speech.listening ? 'Stop' : 'Speak'}
            </Button>
            <div role="radiogroup" aria-label="Language you will speak" className="inline-flex rounded-xl bg-white p-0.5 ring-1 ring-cream-300 ring-inset">
              {LANGUAGES.map((language) => (
                <button
                  key={language.code}
                  type="button"
                  role="radio"
                  aria-checked={lang === language.code}
                  aria-label={language.name}
                  lang={language.code}
                  disabled={speech.listening}
                  onClick={() => setLang(language.code)}
                  className={cn(
                    'h-8 rounded-[10px] px-3 text-sm font-medium transition disabled:opacity-60',
                    lang === language.code ? 'bg-charcoal-900 text-cream-50' : 'text-charcoal-700 hover:bg-cream-100',
                  )}
                >
                  {language.label}
                </button>
              ))}
            </div>
            {speech.listening && (
              <span className="inline-flex items-center gap-1.5 text-xs font-medium text-red-700" role="status">
                <span className="size-2 rounded-full bg-red-600 motion-safe:animate-pulse" aria-hidden="true" />
                Listening… speak now
              </span>
            )}
          </>
        ) : (
          <p className="text-xs text-charcoal-500">Voice input needs Chrome or Edge. You can type instead.</p>
        )}
      </div>

      <label htmlFor={`${id}-text`} className="sr-only">
        What do you need?
      </label>
      <textarea
        id={`${id}-text`}
        rows={3}
        maxLength={1000}
        value={text}
        onChange={(event) => {
          setText(event.target.value)
          setError('')
        }}
        placeholder="e.g. हमें 60 लोगों के लिए 40 कंबल चाहिए, तुरंत · shelter mein 35 bachche hain, 25 sweater chahiye"
        className="mt-3 w-full rounded-xl border border-cream-300 bg-white px-3.5 py-2.5 text-sm text-charcoal-900 transition placeholder:text-charcoal-400 focus:border-orange-600 focus:ring-4 focus:ring-orange-100 focus:outline-none"
      />

      <div className="mt-2 flex flex-wrap items-center gap-x-2 gap-y-1.5 text-xs text-charcoal-500">
        <span>Try an example:</span>
        {EXAMPLES.map((example) => (
          <button
            key={example.label}
            type="button"
            onClick={() => {
              setText(example.text)
              setError('')
            }}
            className="rounded-full bg-white px-2.5 py-1 font-medium text-charcoal-700 ring-1 ring-cream-300 ring-inset hover:bg-cream-100 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-orange-700"
          >
            {example.label}
          </button>
        ))}
      </div>

      {(error || speech.error) && (
        <Alert tone="error" className="mt-3">
          {error || speech.error}
        </Alert>
      )}

      <div className="mt-3 flex flex-wrap items-end justify-between gap-3">
        <p className="max-w-sm text-[11px] leading-relaxed text-charcoal-500">
          Speech is turned into text by your browser&rsquo;s speech service, which may send the audio to Google (Chrome) or
          Microsoft (Edge). WinterCare receives only the text.
        </p>
        <Button variant="secondary" size="sm" onClick={fill} disabled={parsing}>
          <Sparkles className="size-4 text-orange-700" aria-hidden="true" />
          {parsing ? 'Reading…' : 'Fill the form'}
        </Button>
      </div>

      {draft && <DraftReadout draft={draft} />}
    </section>
  )
}
