import { useState, useEffect, useCallback } from 'react'
import axios from 'axios'
import toast from 'react-hot-toast'
import { CheckCircle, Loader2, Film, RefreshCw } from 'lucide-react'
import SceneCard from './SceneCard'

const API = 'http://localhost:8000'
const POLL_INTERVAL = 3000

export default function Dashboard({ sessionId }) {
  const [session, setSession] = useState(null)
  const [rendering, setRendering] = useState(false)

  const fetchSession = useCallback(async () => {
    try {
      const res = await axios.get(API + '/session/' + sessionId)
      setSession(res.data)
    } catch (err) {
      toast.error('Failed to fetch session')
    }
  }, [sessionId])

  // Poll for progress while assets are generating
  useEffect(() => {
    fetchSession()
    const interval = setInterval(() => {
      if (session?.status === 'generating_assets') {
        fetchSession()
      }
    }, POLL_INTERVAL)
    return () => clearInterval(interval)
  }, [fetchSession, session?.status])

  const handleRender = async () => {
    setRendering(true)
    try {
      const res = await axios.post(API + '/render', {
        session_id: sessionId,
        burn_subtitles: true
      })
      toast.success('Video rendered successfully!')
      window.open(API + res.data.download_url, '_blank')
      fetchSession()
    } catch (err) {
      toast.error(err.response?.data?.detail || 'Render failed')
    } finally {
      setRendering(false)
    }
  }

  if (!session) {
    return (
      <div className="flex items-center justify-center h-64">
        <Loader2 className="w-8 h-8 animate-spin text-gold" />
      </div>
    )
  }

  const totalScenes = session.scenes?.length || 0
  const doneAudio = session.scenes?.filter(s => s.audio_status === 'done').length || 0
  const doneImages = session.scenes?.filter(s => s.image_status === 'done').length || 0
  const allReady = session.status === 'ready' || session.status === 'done'

  return (
    <div>
      {/* Session Header */}
      <div className="bg-charcoal gold-border rounded-xl p-6 mb-6">
        <div className="flex items-start justify-between">
          <div>
            <h2 className="font-cinzel text-xl text-gold font-semibold">
              {session.topic}
            </h2>
            <p className="text-gray-500 text-xs mt-1">
              Session: {sessionId.slice(0, 8)}... · {totalScenes} scenes
            </p>
          </div>

          {/* Status Badge */}
          <div className={`px-3 py-1.5 rounded-full text-xs font-medium border ${
            allReady
              ? 'bg-green-900/30 text-green-400 border-green-700/40'
              : session.status === 'done'
              ? 'bg-blue-900/30 text-blue-400 border-blue-700/40'
              : 'bg-yellow-900/30 text-yellow-400 border-yellow-700/40'
          }`}>
            {allReady ? '✅ Ready to Render' : session.status === 'done' ? '🎬 Rendered' : '⏳ Generating Assets...'}
          </div>
        </div>

        {/* Progress Bars */}
        {session.status === 'generating_assets' && (
          <div className="mt-4 space-y-2">
            <div>
              <div className="flex justify-between text-xs text-gray-500 mb-1">
                <span>🎙️ Voiceovers</span>
                <span>{doneAudio}/{totalScenes}</span>
              </div>
              <div className="h-1.5 bg-obsidian rounded-full overflow-hidden">
                <div
                  className="h-full bg-gold transition-all duration-500"
                  style={{ width: ((doneAudio / totalScenes) * 100) + '%' }}
                />
              </div>
            </div>
            <div>
              <div className="flex justify-between text-xs text-gray-500 mb-1">
                <span>🎨 Images</span>
                <span>{doneImages}/{totalScenes}</span>
              </div>
              <div className="h-1.5 bg-obsidian rounded-full overflow-hidden">
                <div
                  className="h-full bg-ember transition-all duration-500"
                  style={{ width: ((doneImages / totalScenes) * 100) + '%' }}
                />
              </div>
            </div>
          </div>
        )}

        {/* Render Button */}
        {allReady && session.status !== 'done' && (
          <button
            onClick={handleRender}
            disabled={rendering}
            className="mt-4 w-full bg-ember hover:bg-red-500 disabled:opacity-50 text-white font-bold py-3 rounded-lg transition-all flex items-center justify-center gap-2"
          >
            {rendering ? (
              <><Loader2 className="w-4 h-4 animate-spin" /> Rendering Video...</>
            ) : (
              <><Film className="w-4 h-4" /> Approve All & Render Video</>
            )}
          </button>
        )}

        {/* Download Link */}
        {session.render_output && (
          <a
            href={API + '/output/' + session.render_output}
            target="_blank"
            rel="noopener noreferrer"
            className="mt-4 w-full bg-green-800 hover:bg-green-700 text-white font-bold py-3 rounded-lg transition-all flex items-center justify-center gap-2"
          >
            <CheckCircle className="w-4 h-4" /> Download Rendered Video
          </a>
        )}
      </div>

      {/* Scene Cards */}
      <div className="space-y-4">
        {session.scenes?.map(scene => (
          <SceneCard
            key={scene.scene_number}
            scene={scene}
            sessionId={sessionId}
            onUpdated={fetchSession}
          />
        ))}
      </div>
    </div>
  )
}