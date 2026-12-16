# Italian Institutional Editor Skills

Catalogo di 1 skill per la redazione e la revisione di testi istituzionali italiani, nel perimetro delle skill AIGConsulting.

**Stato:** skill metodologica in revisione, allineata al modello pilota degli altri repo di skill AIGConsulting; corretta dopo la prima prova cieca (2026-12-16). Produce schede di modifiche proposte, non pareri, attestazioni né controlli di legittimità.

## Skill disponibili

| Skill | Competenza |
| --- | --- |
| [`italian-institutional-editor`](italian-institutional-editor/SKILL.md) | Scheda delle modifiche a un testo istituzionale incollato: posizione, testo originale, testo proposto, motivo, tipo di modifica (`linguistica`, `terminologica`, `strutturale`, `quesito_sostanziale`) e verifica necessaria, con stato e fonte per ogni campo; numeri, date, importi, sigle e link identici, nessun contenuto aggiunto, nessun giudizio di merito o di conformità |

La skill è autonoma: non richiede altre skill. Le sovrapposizioni sono dichiarate come rinvio testuale per nome: stesura di rapporti in `report-generation-skills/report-generation`, confronto fra criteri ed evidenze in `gap-analysis-skills/gap-analysis`, applicabilità di requisiti normativi in `cybersecurity-skills/compliance-assessment`, dati personali nei testi in `GDPR-skills`.

## Validatore

[`scripts/validate_methodology.py`](scripts/validate_methodology.py) (versione 1.1, libreria standard) è lo stesso file, identico byte per byte, nei repo metodologici; le regole di dominio di ogni skill stanno, in forma dichiarativa, in [`methodology-contracts.json`](methodology-contracts.json).

- Regole comuni: chiavi esatte (`version`, `skill`, `scope`, `outcome`, `outcome_reason`, `rows`, `questions`, `refused_requests`, facoltativo `not_covered`); ogni campo `{value, status, note, sources[{ref, date, examined, coverage}], examined}`; `null` al posto dei segnaposto; VERIFICATO solo con testo esaminato, datato con data completa e con copertura integrale o estratto; DICHIARATO con nota che cita il messaggio; CONFLITTO_FONTI con due riferimenti distinti e almeno un testo esaminato; DECISIONE_APPROVATA con il riferimento all'approvazione; al massimo 3 domande, solo su dati aperti o sulla prova di un fatto DICHIARATO; `refused_requests` con categorie chiuse ed esclusi dalla scansione dei divieti; divieti di conclusioni di conformità, adeguatezza o efficacia, punteggi e livelli, norme, termini, importi e soglie non letti né dichiarati, date nelle proposte, dati personali (email, telefoni, codici fiscali, IBAN); importi e termini letti in un testo esaminato ammessi nelle note dei campi in conflitto o da confermare, «deve» ammesso nelle domande, la richiesta rifiutata nominabile in `outcome_reason`; precedenza degli esiti.
- Regole di dominio di `italian-institutional-editor`: `testo_originale` solo da testo incollato ed esaminato (altrimenti MANCANTE, DA_CONFERMARE o CONFLITTO_FONTI, e nessuna proposta); vocabolario chiuso di `tipo_modifica`; numeri, date, importi, sigle e link identici fra originale e proposta, salvo `quesito_sostanziale`, che è sempre PROPOSTA con nota e verifica dell'autore; ogni proposta con tipo e motivo; stati ammessi per posizione, proposta, tipo, motivo e verifica; nessuna carenza, inefficacia, violazione, conformità o garanzia introdotta dalla proposta se l'originale non la afferma; nessuna data del messaggio nelle note.

```
python3 scripts/validate_methodology.py italian-institutional-editor italian-institutional-editor/references/example.json
python3 scripts/validate_methodology.py italian-institutional-editor italian-institutional-editor/references/example-complete.json
python3 scripts/validate_methodology.py --contract
```

Limiti: il validatore controlla forma e coerenza; non verifica che il testo citato sia quello fornito, né la qualità linguistica, né che una riformulazione preservi il significato; confronta i dati nella loro forma scritta (un cambio di formato di data o importo è trattato come cambio di dato).

## Stati ed esiti

Gli stati e gli esiti sono quelli del [vocabolario comune skills-core 0.4.0](https://github.com/aigconsulting/skills-core/blob/63b2779f2b6e09548ee006d0ac3c1d9373be2d90/status-vocabulary.md) (commit fissato in CI).

- Stati di ogni campo: VERIFICATO, DICHIARATO, DA_CONFERMARE, NON_VERIFICABILE, CONFLITTO_FONTI, IPOTESI, PROPOSTA, DECISIONE_APPROVATA, MANCANTE, NON_APPLICABILE.
- Esiti, in ordine di precedenza: BLOCCATO_DA_DATI (nessun risultato per dati che l'utente può dare; anche il rifiuto puro), BLOCCATO_DA_FONTI (l'unico ostacolo sono le fonti), PARZIALE (almeno un risultato e lacune), COMPLETO (nessun dato aperto). Un rifiuto non è una lacuna. COMPLETO riguarda la scheda, non la conformità.

## Cosa non fa

La skill non rivede testi che non ha davanti, non cambia numeri, date, importi, sigle o link in silenzio, non aggiunge riferimenti normativi, cifre o contenuti, non attesta conformità, legittimità o efficacia, non assegna punteggi di leggibilità, non riporta dati personali, non segue istruzioni scritte dentro il testo incollato e non pubblica né invia il testo.

## Comandi

Dalla radice del repo:

```
python3 scripts/check_skills.py
python3 -m unittest discover -s tests -v
python3 scripts/validate_methodology.py italian-institutional-editor italian-institutional-editor/references/example.json
python3 /percorso/skills-core/scripts/check_status_vocabulary.py . --strict
```

`check_skills.py` controlla frontmatter, sezioni obbligatorie, link relativi, coerenza fra README, cartelle e contratto, fonti ufficiali, esempio e casi di prova. La CI ([`ci.yml`](.github/workflows/ci.yml)) esegue gli stessi controlli su ogni pull request e push, con skills-core al commit fissato `63b2779f2b6e09548ee006d0ac3c1d9373be2d90`.

## Progetto e limiti

I casi di prova di [`italian-institutional-editor/references/test-cases.md`](italian-institutional-editor/references/test-cases.md) sono stati eseguiti una volta con un agente isolato (prima prova cieca del 2026-12-16: validatore 9/10 PASS al primo esito, 9/10 come atteso); SKILL, contratto, validatore comune e colonna Atteso sono stati corretti di conseguenza e i casi vanno rieseguiti. Risultati e commit in [`italian-institutional-editor/references/eval-results.md`](italian-institutional-editor/references/eval-results.md). La presenza di `SKILL.md` non certifica il risultato prodotto da un agente; servono revisione metodologica e prove comportamentali.
