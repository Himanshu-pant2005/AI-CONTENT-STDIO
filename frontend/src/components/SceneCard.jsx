import { useState } from 'react'
import axios from 'axios'
import toast from 'react-hot-toast'
import { RefreshCw, Loader2, Volume2, Image } from 'lucide-react'

const API = 'http://localhost:8000'

export default function SceneCard({ scene, sessionId, onUpdated }) {
  const [narration, setNarration] = useState(scene.narration_text)
  const [regenLoading, setRegenLoading] = useState({ audio: false, image: false })

  const handleRegenerate = async (type) => {
    setRegenLoading(prev => ({ ...prev, [type]: true }))
    try {
      await axios.post(API + '/regenerate/scene', {
        session_id: sessionId,
        scene_number: scene.scene_number,
        regenerate_audio: type === 'audio',
        regenerate_image: type === 'image',
        updated_narration: type === 'audio' ? narration : undefined
      })
      toast.success('Scene ' + scene.scene_number + ' ' + type + ' regenerated!')
      onUpdated()
    } catch (err) {
      toast.error('Regeneration failed: ' + (err.response?.data?.detail || err.message))
    } finally {
      setRegenLoading(prev => ({ ...prev, [type]: false }))
    }
  }

  const statusColor = (status) => {
    if (status === 'done') return 'text-green-400'
    if (status === 'error') return 'text-red-400'
    if (status === 'generating') return 'text-yellow-400'
    return 'text-gray-500'
  }

  const statusIcon = (status) => {
    if (status === 'done') return '✅'
    if (status === 'error') return '❌'
    if (status === 'generating') return '⏳'
    return '⏸️'
  }

  return (
    <div className={`bg-charcoal gold-border rounded-xl overflow-hidden scene-card-hover ${
      scene.is_hook ? 'border-gold/50' : ''
    }`}>
      {/* Card Header */}
      <div className="flex items-center justify-between px-5 py-3 border-b border-gray-800">
        <div className="flex items-center gap-3">
          <span className="font-cinzel text-gold font-bold text-sm">
            Scene {scene.scene_number}
          </span>
          {scene.is_hook && (
            <span className="text-xs bg-gold/10 text-gold border border-gold/20 px-2 py-0.5 rounded-full">
              🪝 HOOK
            </span>
          )}
          <span className={`text-xs capitalize px-2 py-0.5 rounded-full border ${
            scene.scene_type === 'cta'
              ? 'bg-ember/10 text-ember border-ember/20'
              : 'bg-gray-800 text-gray-400 border-gray-700'
          }`}>
            {scene.scene_type}
          </span>
        </div>
        <div className="flex items-center gap-3 text-xs">
          <span className={statusColor(scene.audio_status)}>
            {statusIcon(scene.audio_status)} Audio
          </span>
          <span className={statusColor(scene.image_status)}>
            {statusIcon(scene.image_status)} Image
          </span>
          {scene.audio_duration && (
            <span className="text-gray-600">{scene.audio_duration.toFixed(1)}s</span>
          )}
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-0">
        {/* Left: Narration + Audio */}
        <div className="p-5 border-r border-gray-800">
          <div className="flex items-center justify-between mb-2">
            <label className="text-xs font-medium text-gray-400">Narration Text</label>
            <button
              onClick={() => handleRegenerate('audio')}
              disabled={regenLoading.audio}
              className="flex items-center gap-1 text-xs text-gray-500 hover:text-gold transition-colors disabled:opacity-50"
            >
              {regenLoading.audio
                ? <Loader2 className="w-3 h-3 animate-spin" />
                : <Volume2 className="w-3 h-3" />
              }
              Regenerate Audio
            </button>
          </div>

          <textarea
            value={narration}
            onChange={e => setNarration(e.target.value)}
            rows={4}
            className="w-full bg-obsidian border border-gray-700 focus:border-gold/40 rounded-lg px-3 py-2 text-sm text-gray-300 outline-none resize-none transition-colors"
          />

          {/* Audio Player */}
          {scene.audio_status === 'done' && scene.audio_file && (
            <div className="mt-3">
              <audio
                controls
                className="w-full h-8"
                src={API + '/sessions/' + sessionId + '/' + scene.audio_file}
              />
            </div>
          )}

          {scene.audio_status === 'pending' && (
            <p className="text-xs text-gray-600 mt-2">⏸️ Waiting for generation...</p>
          )}
          {scene.audio_status === 'generating' && (
            <p className="text-xs text-yellow-500 mt-2 flex items-center gap-1">
              <Loader2 className="w-3 h-3 animate-spin" /> Generating voiceover...
            </p>
          )}
          {scene.audio_status === 'error' && (
            <p className="text-xs text-red-400 mt-2">❌ Audio generation failed</p>
          )}
        </div>

        {/* Right: Image */}
        <div className="p-5">
          <div className="flex items-center justify-between mb-2">
            <label className="text-xs font-medium text-gray-400">Visual</label>
            <button
              onClick={() => handleRegenerate('image')}
              disabled={regenLoading.image}
              className="flex items-center gap-1 text-xs text-gray-500 hover:text-gold transition-colors disabled:opacity-50"
            >
              {regenLoading.image
                ? <Loader2 className="w-3 h-3 animate-spin" />
                : <Image className="w-3 h-3" />
              }
              Regenerate Image
            </button>
          </div>

          {scene.image_status === 'done' && scene.image_file ? (
            <img
              src={API + '/sessions/' + sessionId + '/' + scene.image_file}
              alt={'Scene ' + scene.scene_number}
              className="w-full rounded-lg object-cover aspect-video"
            />
          ) : scene.image_status === 'generating' ? (
            <div className="w-full aspect-video bg-obsidian rounded-lg flex items-center justify-center">
              <div className="text-center">
                <Loader2 className="w-6 h-6 animate-spin text-gold mx-auto mb-2" />
                <p className="text-xs text-gray-500">Generating image...</p>
              </div>
            </div>
          ) : scene.image_status === 'error' ? (
            <div className="w-full aspect-video bg-obsidian rounded-lg flex items-center justify-center">
              <p className="text-xs text-red-400">❌ Image generation failed</p>
            </div>
          ) : (
            <div className="w-full aspect-video bg-obsidian rounded-lg flex items-center justify-center">
              <p className="text-xs text-gray-600">⏸️ Pending...</p>
            </div>
          )}

          {/* Visual Prompt Preview */}
          <p className="text-xs text-gray-600 mt-2 line-clamp-2">
            {scene.visual_generation_prompt}
          </p>
        </div>
      </div>
    </div>
  )
}