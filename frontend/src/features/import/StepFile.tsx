import type { ChangeEvent } from 'react'
import { Upload } from 'lucide-react'
import { Button } from '../../components/ui/Button'
import { focusRing } from '../../components/ui/focusRing'
export interface StepFileProps { fileName: string | null; fileSizeBytes: number | null; busy: boolean; error: string | null; expired: boolean; onChoose: (file: File) => void; onRestart: () => void }
function formatFileSize(bytes: number): string { if (bytes < 1024) return `${bytes} Bytes`; const kib = bytes / 1024; return kib < 1024 ? `${kib.toFixed(1)} KiB` : `${(kib / 1024).toFixed(1)} MiB` }
export function StepFile({ fileName, fileSizeBytes, busy, error, expired, onChoose, onRestart }: StepFileProps) {
  const handleChange = (event: ChangeEvent<HTMLInputElement>): void => { const file = event.target.files?.[0]; if (file !== undefined) onChoose(file); event.target.value = '' }
  return <div className="flex flex-col gap-4">
    <p className="text-body text-text-secondary">Waehlen Sie eine CSV- oder JSON-Datei. Das Format wird erkannt und die erkannten Werte lassen sich vor dem Import korrigieren.</p>
    <label className="flex flex-col gap-1 text-small text-text-secondary">Datei<input type="file" data-testid="import-file-input" accept=".csv,.json,text/csv,application/json" disabled={busy} onChange={handleChange} className={`rounded-control border border-line bg-surface-2 px-3 py-2 text-input text-text-primary file:mr-3 file:rounded-control file:border-0 file:bg-surface-3 file:px-3 file:py-2 file:text-text-primary ${focusRing} touch:min-h-12`} /></label>
    <p className="text-small text-text-secondary">Die maximal erlaubte Groesse gibt der Server vor; beim Ueberschreiten nennt die Meldung den genauen Wert.</p>
    {fileName !== null ? <p data-testid="import-file-selected" className="flex items-center gap-2 text-small text-text-primary"><Upload aria-hidden="true" className="size-4 text-text-secondary" />Gewaehlt: <span className="font-semibold">{fileName}</span>{fileSizeBytes !== null ? <span className="text-text-secondary">({formatFileSize(fileSizeBytes)})</span> : null}</p> : null}
    {busy ? <p className="text-small text-text-secondary">Die Datei wird erkannt ...</p> : null}
    {expired ? <div className="flex flex-col gap-2"><p role="alert" data-testid="import-expired" className="text-body text-error">{error ?? 'Der Upload ist abgelaufen oder unbekannt.'}</p><Button variant="secondary" data-testid="import-restart" onClick={onRestart} className="touch:w-full">Neue Datei waehlen</Button></div> : error !== null && !busy ? <p role="alert" data-testid="import-error" className="text-body text-error">{error}</p> : null}
  </div>
}
export default StepFile
