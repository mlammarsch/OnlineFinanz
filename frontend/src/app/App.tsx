import { BrowserRouter } from 'react-router'

import { Providers } from './providers'
import { AppRoutes } from './router'

/**
 * Wurzel der Finanzuebersicht (F-UI-01..04).
 *
 * Schichtet die Provider (Abfrage-Client, Theme, F-UI-02) um den Router (D6).
 * Die App-Shell selbst liegt in `router.tsx`.
 */
export default function App() {
  return (
    <Providers>
      <BrowserRouter>
        <AppRoutes />
      </BrowserRouter>
    </Providers>
  )
}
