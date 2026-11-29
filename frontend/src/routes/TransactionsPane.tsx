/**
 * Buchungsbereich: loest den Routenparameter zu einem Bereich auf und zeigt die
 * Buchungsliste (F-BUC-01..05, F-UI-01).
 *
 * Ersetzt den Platzhalter aus T-124. Die Liste selbst liegt in
 * `features/transactions/` und nimmt einen Bereich `{kind, id}`; die
 * Gruppenansicht (F-BUC-05) nutzt dieselbe Liste mit Kontokennzeichnung je Zeile.
 */

import { useMemo } from 'react'
import { useParams } from 'react-router'

import { TransactionList } from '../features/transactions/TransactionList'
import { type TransactionScope } from '../features/transactions/useTransactionList'

export default function TransactionsPane() {
  const { accountId, groupId } = useParams()

  const scope = useMemo<TransactionScope | null>(() => {
    const rawId = accountId ?? groupId
    if (rawId === undefined) {
      return null
    }
    const id = Number(rawId)
    if (!Number.isInteger(id) || id < 1) {
      return null
    }
    return { kind: accountId !== undefined ? 'account' : 'group', id }
  }, [accountId, groupId])

  if (scope === null) {
    return null
  }

  return <TransactionList scope={scope} showAccountName={scope.kind === 'group'} />
}
