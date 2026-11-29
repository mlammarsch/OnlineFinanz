import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
// Inter wird in src/styles/tokens.css als @font-face eingebunden (nur Latin und
// Latin-Extended, self-hosted, F-DES-01). Der frueher hier genutzte
// Gesamtimport '@fontsource-variable/inter' lud alle Schriftsaetze und wird
// deshalb nicht mehr verwendet.
import './styles/app.css'
import App from './app/App'

const container = document.getElementById('root')
if (container === null) {
  throw new Error('Wurzelelement #root fehlt in index.html')
}

createRoot(container).render(
  <StrictMode>
    <App />
  </StrictMode>,
)
