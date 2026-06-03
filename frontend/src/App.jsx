import { useState } from 'react'
import { Toaster } from 'react-hot-toast'
import GeneratePanel from './components/GeneratePanel'
import Dashboard from './components/Dashboard'

export default function App() {
  const [sessionId, setSessionId] = useState(null)

  return (
    <div className="min-h-screen bg-obsidian">
      <Toaster
        position="top-right"
        toastOptions={{
          style: {
            background: '#13131a',
            color: '#e8e8e8',
            border: '1px solid rgba(201,168,76,0.3)',
          },
        }}
      />

      {/* Header */}
      <header className="border-b border-gold/20 bg-charcoal/80 backdrop-blur px-6 py-4">
        <div className="max-w-7xl mx-auto flex items-center justify-between">
          <div>
            <h1 className="font-cinzel text-2xl font-bold text-gold tracking-wider">
              ⚔ AI CONTENT STUDIO
            </h1>
            <p className="text-xs text-gray-500 mt-0.5">
              Semi-Automated YouTube Production — 100% Free & Local
            </p>
          </div>
          {sessionId && (
            <button
              onClick={() => setSessionId(null)}
              className="text-xs text-gray-400 hover:text-gold transition-colors border border-gray-700 hover:border-gold/40 px-3 py-1.5 rounded"
            >
              ← New Video
            </button>
          )}
        </div>
      </header>

      {/* Main Content */}
      <main className="max-w-7xl mx-auto px-6 py-8">
        {!sessionId ? (
          <GeneratePanel onSessionCreated={setSessionId} />
        ) : (
          <Dashboard sessionId={sessionId} />
        )}
      </main>
    </div>
  )
}