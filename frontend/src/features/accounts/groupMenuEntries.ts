import type { MenuEntry } from './accountsMenuEntries'

/**
 * Eintraege des Gruppenmenues "..." am Gruppenkopf (F-KTO-03, T-167).
 *
 * T-167 legt nur den Ausloeser an; die fachlichen Zeilen "Umbenennen"/"Loeschen"
 * folgen mit T-169. Solange die Liste leer ist, erscheint kein Ausloeser (keine
 * tote Schaltflaeche). `groupId` wird erst von den spaeteren Eintraegen
 * gebraucht.
 */
export function useGroupMenuEntries(groupId: number): MenuEntry[] {
  void groupId
  return []
}
