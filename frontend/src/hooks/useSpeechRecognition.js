import { useCallback, useEffect, useRef, useState } from 'react'

const Recognition = typeof window === 'undefined' ? undefined : window.SpeechRecognition || window.webkitSpeechRecognition

const BLOCKED = 'Microphone access is blocked. Allow it in the browser’s site settings, or type instead.'
const ERRORS = {
  'not-allowed': BLOCKED,
  'service-not-allowed': BLOCKED,
  'audio-capture': 'No microphone was found. Type instead.',
  'no-speech': 'Nothing was heard. Try again a little closer to the microphone.',
  network: 'The browser’s speech service could not be reached. Check the connection, or type instead.',
  'language-not-supported': 'This browser cannot recognise that language. Try the other one, or type instead.',
}

/**
 * Speech to text with the browser's Web Speech API (no package, no key). While listening,
 * `onText(text)` receives `prefix` plus everything heard so far, interim words included, so a
 * text box can show the words as they are spoken.
 */
export function useSpeechRecognition({ lang, onText }) {
  const [listening, setListening] = useState(false)
  const [error, setError] = useState('')
  const recognitionRef = useRef(null)
  const onTextRef = useRef(onText)

  useEffect(() => {
    onTextRef.current = onText
  })

  // Stop listening when the form closes.
  useEffect(() => () => recognitionRef.current?.abort(), [])

  const start = useCallback(
    (prefix = '') => {
      if (!Recognition) return
      recognitionRef.current?.abort()
      const recognition = new Recognition()
      recognition.lang = lang
      recognition.continuous = true
      recognition.interimResults = true
      recognition.onresult = (event) => {
        const heard = Array.from(event.results, (result) => result[0].transcript).join(' ')
        onTextRef.current(`${prefix} ${heard}`.replace(/\s+/g, ' ').trim())
      }
      recognition.onerror = (event) => {
        if (event.error !== 'aborted') setError(ERRORS[event.error] ?? 'Listening stopped. Try again, or type instead.')
      }
      recognition.onend = () => {
        if (recognitionRef.current === recognition) recognitionRef.current = null
        setListening(false)
      }
      recognitionRef.current = recognition
      setError('')
      try {
        recognition.start()
        setListening(true)
      } catch {
        setError('Listening could not start. Try again, or type instead.')
      }
    },
    [lang],
  )

  const stop = useCallback(() => recognitionRef.current?.stop(), [])

  return { supported: Boolean(Recognition), listening, error, start, stop }
}
