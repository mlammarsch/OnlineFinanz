import type { MenuEntry } from './accountsMenuEntries'

/**
 * Eintraege des Kontomenues "..." an der Kontokarte (F-KTO-04, T-167).
 *
 * T-167 legt nur den Ausloeser an; die fachlichen Zeilen folgen mit T-168
 * ("Konto bearbeiten"), T-171 ("Archivieren"/"Loeschen") und T-180
 * ("Verdachtsdubletten (n)"). Solange die Liste leer ist, erscheint kein
 * Ausloeser (keine tote Schaltflaeche). `accountId` wird erst von den spaeteren
 * Eintraegen gebraucht (Ziel `/konten/{id}/...`).
 */
export function useAccountMenuEntries(accountId: number): MenuEntry[] {
  void accountId
  return []
}
