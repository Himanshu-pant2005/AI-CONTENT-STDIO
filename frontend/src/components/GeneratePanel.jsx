import { useState } from 'react'
import axios from 'axios'
import toast from 'react-hot-toast'
import { Sparkles, Clock, Loader2 } from 'lucide-react'

const API = 'http://localhost:8000'

export default function GeneratePanel({ onSessionCreated }) {
  const [topic, setTopic] = useState('')
  const [duration, setDuration] = useState(8)
  const [loading, setLoading] = useState(false)

  const handleGenerate = async () => {
    if (!topic.trim()) {
      toast.error('Please enter a video topic')
      return
    }

    setLoading(true)
    try {
      const res = await axios.post(`${API}/generate/script`, {
        topic: topic.trim(),
        duration_minutes: duration,
        niche: 'stoic philosophy',
        style: 'cinematic dark'
      })
      toast.success(`Script generated! ${res.data.scene_count} scenes created.`)
      onSessionCreated(res.data.session_id)
    } catch (err) {
      const msg = err.response?.data?.detail || 'Generation failed'
      toast.error(typeof msg === 'string' ? msg.slice(0, 100) : 'API Error')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="max-w-2xl mx-auto mt-16">
      {/* Hero */}
      <div className="text-center mb-12">
        <h2 className="font-cinzel text-4xl font-bold text-gold mb-3">
          Create Your Video
        </h2>
        <p className="text-gray-400 text-sm">
          Enter a topic. AI generates the script, voiceovers, and visuals automatically.
        </p>
      </div>

      {/* Form */}
      <div className="bg-charcoal gold-border rounded-xl p-8 space-y-6">
        {/* Topic Input */}
        <div>
          <label className="block text-sm font-medium text-gray-300 mb-2">
            Video Topic
          </label>
          <textarea
            value={topic}
            onChange={e => setTopic(e.target.value)}
            placeholder="e.g. Marcus Aurelius and the Stoic secret to handling failure"
            rows={3}
            className="w-full bg-obsidian border border-gray-700 focus:border-gold/60 rounded-lg px-4 py-3 text-sm text-gray-200 placeholder-gray-600 outline-none resize-none transition-colors"
          />
        </div>

        {/* Duration */}
        <div>
          <label className="block text-sm font-medium text-gray-300 mb-2">
            <Clock className="inline w-4 h-4 mr-1 mb-0.5" />
            Target Duration: <span className="text-gold font-bold">{duration} minutes</span>
          </label>
          <input
            type="range"
            min={3}
            max={15}
            value={duration}
            onChange={e => setDuration(Number(e.target.value))}
            className="w-full accent-yellow-500"
          />
          <div className="flex justify-between text-xs text-gray-600 mt-1">
            <span>3 min (Short)</span>
            <span>8 min (Optimal)</span>
            <span>15 min (Long)</span>
          </div>
        </div>

        {/* Niche Badge */}
        <div className="flex items-center gap-2">
          <span className="text-xs text-gray-500">Niche:</span>
          <span className="text-xs bg-gold/10 text-gold border border-gold/20 px-2 py-1 rounded-full">
            ⚡ Stoic Philosophy
          </span>
          <span className="text-xs bg-slate/50 text-gray-400 border border-gray-700 px-2 py-1 rounded-full">
            🎨 Cinematic Dark
          </span>
        </div>

        {/* Generate Button */}
        <button
          onClick={handleGenerate}
          disabled={loading || !topic.trim()}
          className="w-full bg-gold hover:bg-gold-light disabled:opacity-50 disabled:cursor-not-allowed text-obsidian font-bold py-3 rounded-lg transition-all flex items-center justify-center gap-2 text-sm"
        >
          {loading ? (
            <>
              <Loader2 className="w-4 h-4 animate-spin" />
              Generating Script...
            </>
          ) : (
            <>
              <Sparkles className="w-4 h-4" />
              Generate Video Script
            </>
          )}
        </button>
      </div>

      {/* Info Cards */}
      <div className="grid grid-cols-3 gap-4 mt-8">
        {[
          { icon: '🧠', label: 'Gemini AI', desc: 'Script & scenes' },
          { icon: '🎙️', label: 'Edge TTS', desc: 'Neural voiceover' },
          { icon: '🎨', label: 'Pollinations', desc: 'AI visuals' },
        ].map(item => (
          <div key={item.label} className="bg-charcoal/50 gold-border rounded-lg p-4 text-center">
            <div className="text-2xl mb-1">{item.icon}</div>
            <div className="text-xs font-medium text-gold">{item.label}</div>
            <div className="text-xs text-gray-500">{item.desc}</div>
          </div>
        ))}
      </div>
    </div>
  )
}