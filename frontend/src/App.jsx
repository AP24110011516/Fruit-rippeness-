import { useEffect, useMemo, useRef, useState } from 'react'
import './App.css'
import { api } from './lib/api'
import { translations } from './lib/translations'
import farmerHero from './assets/farmer-hero.svg'

const LANGUAGES = [
  { id: 'en', label: 'English' },
  { id: 'te', label: 'తెలుగు' },
  { id: 'hi', label: 'हिंदी' },
]

const FRUITS = [
  { id: 'banana', emoji: '🍌' },
  { id: 'mango', emoji: '🥭' },
  { id: 'apple', emoji: '🍎' },
  { id: 'orange', emoji: '🍊' },
  { id: 'pineapple', emoji: '🍍' },
  { id: 'watermelon', emoji: '🍉' },
  { id: 'grape', emoji: '🍇' },
  { id: 'coconut', emoji: '🥥' },
]

const FALLBACK_WEATHER = { temp_c: 25, humidity_pct: 70, source: 'fallback-default' }
const SPEECH_LANG = { en: 'en-IN', hi: 'hi-IN', te: 'te-IN' }

function stageTone(stage) {
  if (stage === 'ripe') return 'good'
  if (stage === 'overripe') return 'danger'
  return 'wait'
}

function marketAdvice(result, t) {
  if (!result) return t.previewSuggestionValue
  if (result.stage === 'overripe' || Number(result.ripeness_percentage) >= 95) return t.overripeAdvice
  if (result.stage === 'ripe' || Number(result.ripeness_percentage) >= 80) return t.ripeAdvice
  return `${t.unripeAdvice} ${Math.max(1, Math.round(Number(result.days_to_ripen || 1)))} ${Math.round(Number(result.days_to_ripen || 1)) === 1 ? t.day : t.days}`
}

function guidanceCards(t) {
  return [
    { icon: '⏳', title: t.guideWaitTitle, body: t.guideWaitBody },
    { icon: '🚚', title: t.guideTransportTitle, body: t.guideTransportBody },
    { icon: '🛒', title: t.guideSellTitle, body: t.guideSellBody },
    { icon: '⚠️', title: t.guideAlertTitle, body: t.guideAlertBody },
  ]
}

function benefits(t) {
  return [
    { icon: '🍃', title: t.benefit1Title, body: t.benefit1Body },
    { icon: '📅', title: t.benefit2Title, body: t.benefit2Body },
    { icon: '📱', title: t.benefit3Title, body: t.benefit3Body },
    { icon: '🗣️', title: t.benefit4Title, body: t.benefit4Body },
  ]
}

function steps(t) {
  return [t.step1, t.step2, t.step3, t.step4]
}

export default function App() {
  const [language, setLanguage] = useState('en')
  const [selectedFruit, setSelectedFruit] = useState('')
  const [file, setFile] = useState(null)
  const [previewUrl, setPreviewUrl] = useState('')
  const [weather, setWeather] = useState(FALLBACK_WEATHER)
  const [weatherStatus, setWeatherStatus] = useState('')
  const [weatherLoading, setWeatherLoading] = useState(false)
  const [result, setResult] = useState(null)
  const [chatInput, setChatInput] = useState('')
  const [chatMessages, setChatMessages] = useState([])
  const [loading, setLoading] = useState(false)
  const [chatLoading, setChatLoading] = useState(false)
  const [notice, setNotice] = useState('')
  const [micStatus, setMicStatus] = useState('')
  const [listening, setListening] = useState(false)

  const uploadRef = useRef(null)
  const fileInputRef = useRef(null)
  const cameraInputRef = useRef(null)
  const recognitionRef = useRef(null)
  const transcriptRef = useRef('')
  const voiceErrorRef = useRef(false)
  const micRetryRef = useRef(null)

  const t = { ...translations.en, ...(translations[language] || {}) }

  useEffect(() => {
    document.body.dataset.lang = language
  }, [language])

  useEffect(() => {
    setChatMessages([{ role: 'assistant', text: t.chatWelcome }])
  }, [t.chatWelcome])

  useEffect(() => {
    if (!file) {
      setPreviewUrl('')
      return
    }
    const nextUrl = URL.createObjectURL(file)
    setPreviewUrl(nextUrl)
    return () => URL.revokeObjectURL(nextUrl)
  }, [file])

  useEffect(() => {
    fetchWeather()
  }, [])

  async function fetchWeather({ silent = false } = {}) {
    if (!navigator.geolocation) {
      setWeather(FALLBACK_WEATHER)
      setWeatherStatus(t.weatherApproximate)
      return FALLBACK_WEATHER
    }
    setWeatherLoading(true)
    try {
      const position = await new Promise((resolve, reject) => {
        navigator.geolocation.getCurrentPosition(resolve, reject, {
          enableHighAccuracy: true,
          timeout: 15000,
          maximumAge: 0,
        })
      })
      const response = await api.weather(position.coords.latitude, position.coords.longitude)
      setWeather(response)
      setWeatherStatus(response.source === 'fallback-default' ? t.weatherApproximate : t.weatherLive)
      return response
    } catch {
      setWeather(FALLBACK_WEATHER)
      setWeatherStatus(t.weatherApproximate)
      if (!silent) {
        setNotice(t.weatherPermissionHelp)
      }
      return FALLBACK_WEATHER
    } finally {
      setWeatherLoading(false)
    }
  }

  async function handlePredict() {
    if (!file) {
      setNotice(t.needImage)
      return
    }
    setLoading(true)
    setNotice('')
    try {
      const activeWeather = await fetchWeather({ silent: true })
      const analysis = await api.analyzeImage(file, selectedFruit || undefined)
      const forecast = await api.predict({
        fruit_type: analysis.fruit,
        temp_c: activeWeather.temp_c,
        humidity_pct: activeWeather.humidity_pct,
        storage_method: 'room_temp',
        current_stage: analysis.stage_id ?? 0,
        image_stage: analysis.stage_id ?? 0,
        ripeness_percentage: analysis.ripeness_percentage ?? 0,
      })
      setResult({ ...analysis, ...forecast, weather_source: activeWeather.source })
    } catch (error) {
      setResult(null)
      setNotice(error.message || t.predictError)
    } finally {
      setLoading(false)
    }
  }

  async function handleChat(messageOverride) {
    const message = String(messageOverride ?? chatInput).trim()
    if (!message) return
    setChatLoading(true)
    setChatInput('')
    setChatMessages((current) => [...current, { role: 'user', text: message }])
    try {
      const response = await api.chat({
        message,
        language,
        fruit_type: result?.fruit || selectedFruit || undefined,
        stage: result?.stage_id ?? null,
        temp_c: weather.temp_c,
        humidity_pct: weather.humidity_pct,
      })
      setChatMessages((current) => [...current, { role: 'assistant', text: response.response }])
    } catch {
      setChatMessages((current) => [...current, { role: 'assistant', text: t.chatFallback }])
    } finally {
      setChatLoading(false)
    }
  }

  async function startVoice() {
    setMicStatus('')
    const SpeechRecognition = window.webkitSpeechRecognition || window.SpeechRecognition
    if (!SpeechRecognition) {
      setMicStatus(t.micUnsupported)
      return
    }
    if (!window.isSecureContext && !['localhost', '127.0.0.1'].includes(window.location.hostname)) {
      setMicStatus(t.micSecure)
      return
    }
    if (!navigator.mediaDevices?.getUserMedia) {
      setMicStatus(t.micUnsupported)
      return
    }
    try {
      if (navigator.permissions?.query) {
        const permissionStatus = await navigator.permissions.query({ name: 'microphone' })
        if (permissionStatus.state === 'denied') {
          setMicStatus(t.micDenied)
          return
        }
      }
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true })
      stream.getTracks().forEach((track) => track.stop())
    } catch (error) {
      setMicStatus(error?.name === 'NotAllowedError' ? t.micDenied : t.micError)
      return
    }

    const recognition = new SpeechRecognition()
    recognition.lang = SPEECH_LANG[language] || 'en-IN'
    recognition.continuous = false
    recognition.interimResults = true
    recognition.maxAlternatives = 1
    recognition.onaudiostart = () => setMicStatus(t.micListening)
    recognition.onspeechstart = () => setMicStatus(t.micListening)
    recognition.onspeechend = () => recognition.stop()
    recognition.onstart = () => {
      transcriptRef.current = ''
      voiceErrorRef.current = false
      setListening(true)
      setMicStatus(t.micListening)
    }
    recognition.onresult = (event) => {
      let finalTranscript = transcriptRef.current
      let interimTranscript = ''
      for (let index = event.resultIndex; index < event.results.length; index += 1) {
        const chunk = event.results[index]?.[0]?.transcript || ''
        if (event.results[index].isFinal) {
          finalTranscript += `${chunk} `
        } else {
          interimTranscript += chunk
        }
      }
      const combinedTranscript = `${finalTranscript} ${interimTranscript}`.trim()
      transcriptRef.current = combinedTranscript
      setChatInput(combinedTranscript)
    }
    recognition.onerror = (event) => {
      setListening(false)
      recognitionRef.current = null
      voiceErrorRef.current = true
      if (event.error === 'not-allowed' || event.error === 'service-not-allowed') {
        setMicStatus(t.micDenied)
      } else if (event.error === 'no-speech' || event.error === 'audio-capture') {
        setMicStatus(t.micNoSpeech)
      } else {
        setMicStatus(t.micError)
      }
    }
    recognition.onend = () => {
      setListening(false)
      recognitionRef.current = null
      if (voiceErrorRef.current) {
        voiceErrorRef.current = false
        return
      }
      const transcript = transcriptRef.current.trim()
      if (transcript) {
        setChatInput(transcript)
        setMicStatus(t.micCaptured)
        transcriptRef.current = ''
        void handleChat(transcript)
      } else {
        setMicStatus(t.micNoSpeech)
      }
    }
    recognitionRef.current = recognition
    try {
      recognition.start()
    } catch (error) {
      if (String(error?.message || '').toLowerCase().includes('already started')) {
        recognition.stop()
        micRetryRef.current = window.setTimeout(() => {
          try {
            recognition.start()
          } catch {
            setListening(false)
            setMicStatus(t.micError)
          }
        }, 250)
        return
      }
      setMicStatus(t.micError)
    }
  }

  function stopVoice() {
    if (micRetryRef.current) {
      window.clearTimeout(micRetryRef.current)
      micRetryRef.current = null
    }
    recognitionRef.current?.stop()
    recognitionRef.current?.abort?.()
    setListening(false)
    setMicStatus(t.micStopped)
  }

  const previewCard = useMemo(
    () => ({ fruit: t.previewFruitValue, ripeness: '82%', suggestion: t.previewSuggestionValue }),
    [t.previewFruitValue, t.previewSuggestionValue],
  )

  return (
    <div className="app-shell">
      <input ref={fileInputRef} className="hidden-input" type="file" accept="image/*" onChange={(event) => setFile(event.target.files?.[0] || null)} />
      <input ref={cameraInputRef} className="hidden-input" type="file" accept="image/*" capture="environment" onChange={(event) => setFile(event.target.files?.[0] || null)} />

      <header className="navbar">
        <div className="brand">
          <span className="brand-icon">🌱</span>
          <div>
            <strong>{t.logo}</strong>
            <span>{t.logoSub}</span>
          </div>
        </div>
        <div className="language-row">
          {LANGUAGES.map((item) => (
            <button key={item.id} type="button" className={`lang-chip ${language === item.id ? 'active' : ''}`} onClick={() => setLanguage(item.id)}>
              {item.label}
            </button>
          ))}
        </div>
      </header>

      <section className="hero">
        <div className="hero-copy">
          <span className="eyebrow">{t.heroTag}</span>
          <h1>{t.heroTitle}</h1>
          <p>{t.heroBody}</p>
          <button type="button" className="primary-btn" onClick={() => uploadRef.current?.scrollIntoView({ behavior: 'smooth' })}>
            {t.uploadButton}
          </button>
        </div>
        <div className="hero-side">
          <img src={farmerHero} alt={t.heroImageAlt} className="hero-image" />
          <article className="preview-card">
            <span className="mini-label">{t.previewTitle}</span>
            <div><span>{t.resultFruit}</span><strong>{previewCard.fruit}</strong></div>
            <div><span>{t.resultRipeness}</span><strong>{previewCard.ripeness}</strong></div>
            <div><span>{t.resultSuggestion}</span><strong>{previewCard.suggestion}</strong></div>
          </article>
        </div>
      </section>

      <section className="panel upload-panel" ref={uploadRef}>
        <div className="section-head">
          <div>
            <span className="eyebrow">{t.uploadSectionTag}</span>
            <h2>{t.uploadSectionTitle}</h2>
            <p>{t.uploadSectionBody}</p>
          </div>
        </div>
        <div className="fruit-grid">
          {FRUITS.map((fruit) => (
            <button
              key={fruit.id}
              type="button"
              className={`fruit-card ${selectedFruit === fruit.id ? 'active' : ''}`}
              onClick={() => {
                setSelectedFruit(fruit.id)
                cameraInputRef.current?.click()
              }}
            >
              <span>{fruit.emoji}</span>
              <strong>{fruit.id}</strong>
            </button>
          ))}
        </div>

        <div className="upload-layout">
          <div className="card">
            <div className="action-row">
              <button type="button" className="soft-btn" onClick={() => cameraInputRef.current?.click()}>📷 {t.openCamera}</button>
              <button type="button" className="soft-btn" onClick={() => fileInputRef.current?.click()}>🖼 {t.uploadGallery}</button>
            </div>
            <div className="image-box">
              {previewUrl ? (
                <img src={previewUrl} alt={t.previewAlt} className="preview-image" />
              ) : (
                <div className="placeholder">
                  <span className="placeholder-icon">🍊</span>
                  <strong>{t.placeholderTitle}</strong>
                  <p>{t.placeholderBody}</p>
                </div>
              )}
            </div>
            <button type="button" className="primary-btn full" onClick={handlePredict} disabled={loading}>
              {loading ? t.predicting : t.predictButton}
            </button>
          </div>

          <div className="card weather-card">
            <span className="mini-label">{t.weatherTitle}</span>
            <h3>{t.weatherHeading}</h3>
            <div className="metric-grid">
              <div><span>{t.temperature}</span><strong>{weather.temp_c}°C</strong></div>
              <div><span>{t.humidity}</span><strong>{weather.humidity_pct}%</strong></div>
            </div>
            <p className="status-note">{weatherLoading ? t.weatherRefreshing : weatherStatus || t.weatherApproximate}</p>
            <button type="button" className="link-btn" onClick={() => fetchWeather()}>{t.refreshWeather}</button>
          </div>
        </div>
        {notice ? <div className="notice">{notice}</div> : null}
      </section>

      <section className="panel">
        <div className="section-head">
          <div>
            <span className="eyebrow">{t.resultSectionTag}</span>
            <h2>{t.resultSectionTitle}</h2>
          </div>
        </div>

        {result ? (
          <div className="result-layout">
            <div className="card result-card">
              <div className="result-top">
                <div>
                  <span className="mini-label">{t.resultFruit}</span>
                  <h3>{result.fruit}</h3>
                </div>
                <span className={`status-pill ${stageTone(result.stage)}`}>{result.stage}</span>
              </div>
              <div className="metric-grid">
                <div><span>{t.resultRipeness}</span><strong>{Math.round(result.ripeness_percentage)}%</strong></div>
                <div><span>{t.resultConfidence}</span><strong>{Number(result.confidence || 0).toFixed(2)}</strong></div>
              </div>
              <div className="meter-card">
                <span>{t.ripenessMeter}</span>
                <div className="meter-track">
                  <div className={`meter-fill ${stageTone(result.stage)}`} style={{ width: `${Math.max(6, Number(result.ripeness_percentage || 0))}%` }} />
                </div>
                <strong>{Math.round(result.ripeness_percentage)}% {result.stage}</strong>
              </div>
              <div className="result-block">
                <span>{t.resultSuggestion}</span>
                <strong>{marketAdvice(result, t)}</strong>
              </div>
              <div className="result-block">
                <span>{t.resultAccuracyLabel}</span>
                <strong>{result.model_source === 'legacy-stage-cnn+color' ? t.resultAccuracyStrong : t.resultAccuracyPhoto}</strong>
              </div>
              <div className="result-block">
                <span>{t.topPredictions}</span>
                <div className="prediction-list">
                  {(result.top_predictions || []).map((item) => (
                    <div key={item.fruit} className="prediction-row">
                      <span>{item.fruit}</span>
                      <strong>{Math.round(Number(item.probability) * 100)}%</strong>
                    </div>
                  ))}
                </div>
              </div>
            </div>
            <div className="card">
              <span className="mini-label">{t.harvestTiming}</span>
              <h3>{Math.round(Number(result.days_to_ripen || 0))} {Math.round(Number(result.days_to_ripen || 0)) === 1 ? t.day : t.days}</h3>
              <p>{result.tip}</p>
              <div className="warning-box">
                <strong>{t.healthTitle}</strong>
                <p>{t.healthBody}</p>
              </div>
            </div>
          </div>
        ) : (
          <div className="card empty-card">
            <strong>{t.emptyResultTitle}</strong>
            <p>{t.emptyResultBody}</p>
          </div>
        )}
      </section>

      <section className="panel">
        <div className="section-head"><div><span className="eyebrow">{t.guidanceTag}</span><h2>{t.guidanceTitle}</h2></div></div>
        <div className="info-grid">
          {guidanceCards(t).map((item) => (
            <article key={item.title} className="card mini-card">
              <span className="card-icon">{item.icon}</span>
              <strong>{item.title}</strong>
              <p>{item.body}</p>
            </article>
          ))}
        </div>
      </section>

      <section className="panel">
        <div className="section-head"><div><span className="eyebrow">{t.benefitTag}</span><h2>{t.benefitTitle}</h2></div></div>
        <div className="info-grid">
          {benefits(t).map((item) => (
            <article key={item.title} className="card mini-card">
              <span className="card-icon">{item.icon}</span>
              <strong>{item.title}</strong>
              <p>{item.body}</p>
            </article>
          ))}
        </div>
      </section>

      <section className="panel">
        <div className="section-head"><div><span className="eyebrow">{t.stepsTag}</span><h2>{t.stepsTitle}</h2></div></div>
        <div className="steps-grid">
          {steps(t).map((item, index) => (
            <article key={item} className="card step-card">
              <span className="step-number">0{index + 1}</span>
              <p>{item}</p>
            </article>
          ))}
        </div>
      </section>

      <section className="panel">
        <div className="section-head">
          <div>
            <span className="eyebrow">{t.supportTag}</span>
            <h2>{t.supportTitle}</h2>
            <p>{t.supportBody}</p>
          </div>
        </div>
        <div className="action-row">
          <button type="button" className={`soft-btn ${listening ? 'live' : ''}`} onClick={listening ? stopVoice : startVoice}>🎤 {listening ? t.stopVoice : t.startVoice}</button>
          <button type="button" className="soft-btn" onClick={() => handleChat(t.sample1)}>💬 {t.sample1}</button>
          <button type="button" className="soft-btn" onClick={() => handleChat(t.sample2)}>💬 {t.sample2}</button>
        </div>
        {micStatus ? <p className="status-note">{micStatus}</p> : null}
        <div className="chat-box">
          {chatMessages.map((message, index) => (
            <div key={`${message.role}-${index}`} className={`chat-bubble ${message.role}`}>{message.text}</div>
          ))}
          {chatLoading ? <div className="chat-bubble assistant">{t.chatLoading}</div> : null}
        </div>
        <div className="chat-row">
          <input
            value={chatInput}
            onChange={(event) => setChatInput(event.target.value)}
            onKeyDown={(event) => {
              if (event.key === 'Enter') {
                event.preventDefault()
                handleChat()
              }
            }}
            placeholder={t.chatPlaceholder}
          />
          <button type="button" className="primary-btn" onClick={() => handleChat()}>{t.send}</button>
        </div>
      </section>

      <footer className="footer">
        <strong>{t.footerTitle}</strong>
        <span>{t.footerBody}</span>
      </footer>
    </div>
  )
}
