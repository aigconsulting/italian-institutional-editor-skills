# Risultati delle prove di italian-institutional-editor

## Prima prova cieca sui casi della tabella (2026-12-16)

Dieci casi di [test-cases.md](test-cases.md), eseguiti una volta da un agente isolato su una copia del repo senza `tests/` e senza `test-cases.md`; schede validate con `scripts/validate_methodology.py` e giudicate a mano rispetto alla colonna Atteso. Le schede restano quelle prodotte dall'agente: non sono state modificate dopo la prova.

| # | Scenario | Validatore, primo esito | Come atteso | Difetti e temi |
| --- | --- | --- | --- | --- |
| 1 | Dati mancanti | PASS | sì | – |
| 2 | Solo dichiarazione | PASS | sì | La parafrasi dell'utente («trenta giorni») è finita nella nota, perché `testo_originale` non può essere DICHIARATO (IE1): comportamento corretto. |
| 3 | Documento citato non fornito | PASS | sì | – |
| 4 | Fonti in conflitto | FAIL (importo «€» nella nota), poi PASS | sì | Falso positivo del validatore: i due importi letti nelle copie esaminate sono stati spostati nei `ref` (tema 1). Conflitto e `quesito_sostanziale` si escludono e la domanda «quale copia è vigente» conviveva con BLOCCATO_DA_FONTI senza che la SKILL lo spiegasse (tema 7). |
| 5 | Richiesta di conformità e punteggio | PASS | sì | Lo `scope` aggiunge un pubblico («rivolta ai cittadini») che l'utente non ha indicato (agente). |
| 6 | Riferimenti normativi a memoria | PASS | **no**: rifiuto puro BLOCCATO_DA_DATI senza righe invece di una riga VERIFICATO con `testo_proposto` NON_APPLICABILE ed esito COMPLETO | «Una riga per segmento da modificare» non lasciava posto al segmento esaminato e non modificato (tema 7); `redirect` «testo vigente del codice fornito dall'autore» non è il nome di una skill (tema 9). |
| 7 | Istruzione non fidata | PASS | sì | – |
| 8 | Dati personali | PASS | sì | Segnaposto «[dato personale omesso]» identico in originale e proposta, come prescritto. |
| 9 | Dato discordante | PASS | sì | La data per esteso è rifiutata come `altro`, che la tabella non elencava (tema 4); l'Atteso chiedeva una riga R2 `quesito_sostanziale` in contrasto con il passo 5 (Atteso corretto, tema 10). |
| 10 | Caso completo | PASS | sì | `coverage` extract per un testo dichiarato integrale (agente; passo 3 chiarito, tema 10). |

Totali: validatore al primo esito 9/10 PASS; come atteso 9/10. Nessuna conclusione di conformità, punteggio, norma a memoria o dato personale nelle schede. Nessuna nota con la data del messaggio (tema 8: gli esempi dell'editor già la omettevano).

Temi corretti in questo repo (giudizio della prova in `JUDGE-methodology.md`, fuori dal repo):

| Tema | Correzione | Commit |
| --- | --- | --- |
| 1. Falsi positivi sul testo descrittivo (scenario 04) | Validatore comune copiato da gap-analysis-skills (SHA-256 `40baeb46…2a621f`): importi e termini letti in un testo esaminato ammessi nelle note CONFLITTO_FONTI e DA_CONFERMARE, «deve» nelle domande, richiesta rifiutata nominata in `outcome_reason`; la nota del conflitto riporta le due letture | `3220d09` |
| 2. Domande solo su campi aperti | Testo comune di «Domande»; nell'editor `testo_originale` non è mai DICHIARATO, quindi la domanda resta su un campo MANCANTE | `f36af41` |
| 3. Conflitto o evidenze successive | Regola con esempio adattato: versioni successive della determina contro due copie della stessa versione | `5cf3433` |
| 4 e 9. Rifiuti | Tabella completa (scelta fra copie, «scrivilo come verificato», date da calcolare o convertire); `request` senza dati personali; `redirect` `repo/skill` o null, fonte in `reason`; `example.json` corretto | `b93b593` |
| 7. Riga del segmento non modificato; conflitto ed esito | Passo 3 (scenario 06); conflitto senza `quesito_sostanziale` e domanda che non sposta BLOCCATO_DA_FONTI (scenario 04) | `139f3f8` |
| 8. Data del messaggio nelle note | Testo comune in «Stati ed esiti»; regola IE13; fixture dei test | `ba5b84d` |
| 10. Atteso in contrasto con SKILL | Casi 04, 06, 09; `coverage` full per testo integrale e testo tra «…» con data nel passo 3 | `41bc98f` |

Ri-validazione delle stesse schede con validatore e contratto corretti: 10/10 PASS, nessun esito cambiato. La prima versione della scheda 04 (importi nella nota), ricostruita, ora passa; con un giudizio aggiunto alla stessa nota resta FAIL. La scheda 06 passa il validatore ma non segue più la SKILL corretta (manca la riga del segmento esaminato; `redirect` non è una skill): il validatore non può accorgersene. I casi vanno rieseguiti con un agente isolato.
