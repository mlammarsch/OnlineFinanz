import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import '@fontsource-variable/inter'
import './styles/app.css'
import App from './App'

const container = document.getElementById('root')
if (container === null) {
  throw new Error('Wurzelelement #root fehlt in index.html')
}

createRoot(container).render(
  <StrictMode>
    <App />
  </StrictMode>,
)
