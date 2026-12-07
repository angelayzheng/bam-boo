import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import './index.css'
import App from './app'

const rootElement = document.getElementById('root')

if (!rootElement) {
  throw new Error('Root element not found')
}

createRoot(rootElement).render(
  <StrictMode>
    <div className="flex min-h-dvh flex-col">
      <App />
      <footer className="px-5 py-5 text-center text-sm text-black/75">
        made with ♡ by <strong className="text-green-800">team kale</strong> |{' '}
        <a
          href="https://github.com/angelayzheng/bam-boo"
          target="_blank"
          className="text-orange-700 underline underline-offset-4 hover:decoration-2"
        >
          GitHub Repository
        </a>
      </footer>
    </div>
  </StrictMode>,
)
