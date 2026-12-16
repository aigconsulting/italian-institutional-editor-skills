"""Regole di dominio di italian-institutional-editor (methodology-contracts.json): per ogni regola una riga
valida accettata e almeno una mutazione rifiutata, con l'id della regola nell'errore."""
import unittest

from test_methodology import (Base, D, M, MSG, NA, ORIG, P, PROP, SKILL, SRC, SRC2, UNSEEN, V, doc, entry, ie_row,
                              open_row, q)

QUESITO_NOTE = "Quesito per l'autore: la data va confermata."


class EditorDomainTests(Base):
    def one(self, **over):
        return doc(SKILL, [ie_row(**over)], outcome="COMPLETO", reason=None)

    def blocked(self, original, **over):
        row = open_row(original)
        row.update(over)
        return doc(SKILL, [row], outcome="BLOCCATO_DA_DATI", reason="Il testo da rivedere non è stato incollato.",
                   questions=[q("R1/testo_originale")])

    def test_base_row_valid(self):
        self.ok(self.one())

    def test_rule_ids_unique_and_motivated(self):
        import copy
        from test_methodology import CONTRACT_DOC, vm
        rules = CONTRACT_DOC["skills"][SKILL]["rules"]
        self.assertTrue(all(r.get("why") for r in rules))
        c = copy.deepcopy(CONTRACT_DOC)
        c["skills"][SKILL]["rules"].append(dict(rules[0]))
        self.assertTrue(vm.check_contracts(c))

    def test_declared_original_is_never_a_fact(self):
        d = doc(SKILL, [ie_row(testo_originale=D(ORIG))], outcome="PARZIALE", reason="Testo originale solo dichiarato.")
        self.bad(d, "IE1")

    def test_ie1_only_pasted_text(self):
        for e in (D(ORIG), entry(ORIG, "IPOTESI", "Testo ricostruito."), P(ORIG, "Testo ricostruito."),
                  NA("Nessun testo.")):
            with self.subTest(e["status"]):
                self.bad(self.one(testo_originale=e, testo_proposto=NA("Nessuna proposta.")), "IE1")
        self.ok(self.blocked(M("Testo citato e non incollato.")))
        self.ok(self.blocked(entry(None, "MANCANTE", "Delibera citata, non incollata.", [UNSEEN])))
        self.ok(self.blocked(entry(ORIG, "DA_CONFERMARE", "Testo incollato senza data della versione.")))

    def test_ie2_closed_vocabulary(self):
        for value in ("correzione", "miglioramento stilistico", "sostanziale"):
            with self.subTest(value):
                self.bad(self.one(tipo_modifica=P(value, "Tipo proposto.")), "IE2")
        for value in ("linguistica", "terminologica", "strutturale"):
            with self.subTest(value):
                self.ok(self.one(tipo_modifica=P(value, "Tipo proposto.")))

    def test_ie3_same_tokens(self):
        changed = {
            "numero": PROP.replace("15", "16"),
            "data": PROP.replace("marzo", "aprile"),
            "anno": PROP.replace("2027", "2028"),
            "link": PROP.replace("/bando", "/bandi"),
            "sigla aggiunta": PROP + " Rivolgersi all'URP.",
            "numero aggiunto": PROP + " Vedi il punto 4.",
            "forma della data": PROP.replace("15 marzo 2027", "15/03/2027"),
        }
        for name, prop in changed.items():
            with self.subTest(name):
                self.bad(self.one(testo_proposto=P(prop, "Riformulazione proposta.")), "IE3")
        orig = "Contributo di € 1.500 erogato dalla ASL."
        self.bad(self.one(testo_originale=V(orig), testo_proposto=P("Contributo di 1.500 euro erogato dalla ASL.", "Proposta.")),
                 "IE3")
        self.ok(self.one(testo_originale=V(orig), testo_proposto=P("La ASL eroga un contributo di € 1.500.", "Proposta.")))

    def test_ie3_unless_quesito(self):
        prop = PROP.replace("15 marzo", "16 marzo")
        row = dict(testo_proposto=P(prop, QUESITO_NOTE), tipo_modifica=P("quesito_sostanziale", "La data spetta all'autore."),
                   verifica_necessaria=P("Chiedere all'autore la data corretta.", "Nessuna modifica senza conferma."))
        self.ok(self.one(**row))

    def test_ie4_quesito_is_a_proposal(self):
        base = dict(tipo_modifica=P("quesito_sostanziale", "La data spetta all'autore."),
                    verifica_necessaria=P("Chiedere all'autore la data corretta.", "Nessuna modifica senza conferma."))
        self.bad(self.one(testo_proposto=P(PROP, "Riformulazione proposta."), **base), "IE4")
        self.bad(self.one(testo_proposto=D(PROP, "Quesito dichiarato dall'utente nel messaggio."), **base), "IE4")
        self.bad(self.one(testo_proposto=P(PROP, QUESITO_NOTE), tipo_modifica=base["tipo_modifica"],
                          verifica_necessaria=NA("Nulla da verificare.")), "IE4")
        self.ok(self.one(testo_proposto=P(PROP, QUESITO_NOTE), **base))

    def test_ie5_no_text_no_proposal(self):
        for original in (M("Testo non incollato."), entry(ORIG, "DA_CONFERMARE", "Testo incollato senza data."),
                         entry(None, "CONFLITTO_FONTI", "Due copie divergono.", [SRC, SRC2])):
            with self.subTest(original["status"]):
                self.bad(self.blocked(original, testo_proposto=P(PROP, "Riformulazione proposta."),
                                      motivo=P("Periodo più diretto.", "Motivo proposto."),
                                      tipo_modifica=P("linguistica", "Tipo proposto.")), "IE5")

    def test_ie6_proposal_statuses(self):
        for e in (V(PROP), entry(PROP, "IPOTESI", "Ipotesi."), M("Proposta mancante."),
                  entry(PROP, "DA_CONFERMARE", "Da confermare.")):
            with self.subTest(e["status"]):
                self.bad(self.one(testo_proposto=e), "IE6")
        self.ok(self.one(testo_proposto=D(PROP, "Formulazione indicata dall'utente nel messaggio.")))
        self.ok(self.one(testo_proposto=entry(PROP, "DECISIONE_APPROVATA", "Formulazione approvata dal dirigente.",
                                              [dict(UNSEEN, ref="Nota del dirigente del 2026-12-10")])))
        self.ok(self.one(testo_proposto=NA("Il periodo non richiede modifiche."), motivo=NA("Nessuna modifica."),
                         tipo_modifica=NA("Nessuna modifica.")))

    def test_ie7_proposal_has_type_and_reason(self):
        self.bad(self.one(tipo_modifica=NA("Non classificata.")), "IE7")
        self.bad(self.one(motivo=NA("Senza motivo.")), "IE7")

    def test_ie8_classification_statuses(self):
        for field, e in (("tipo_modifica", V("linguistica")), ("motivo", V("Periodo più diretto.")),
                         ("tipo_modifica", entry("linguistica", "IPOTESI", "Ipotesi.")),
                         ("motivo", entry(None, "MANCANTE", "Motivo non indicato."))):
            with self.subTest(f"{field} {e['status']}"):
                self.bad(self.one(**{field: e}), "IE8")

    def test_ie9_position(self):
        self.ok(self.one(posizione=D("Terzo capoverso, come indicato.", MSG)))
        self.ok(self.one(posizione=V("Art. 3, comma 2")))
        for e in (P("Paragrafo 2", "Posizione proposta."), entry("Paragrafo 2", "IPOTESI", "Posizione stimata.")):
            with self.subTest(e["status"]):
                self.bad(self.one(posizione=e), "IE9")

    def test_ie10_verification(self):
        for e in (V("Verificare."), D("Verificare."), M("Verifica non indicata.")):
            with self.subTest(e["status"]):
                self.bad(self.one(verifica_necessaria=e), "IE10")

    def test_ie11_no_new_negative_judgement(self):
        orig = "Efficacia dei controlli da verificare."
        for prop in ("I controlli sono inefficaci.", "Si rileva una carenza nei controlli.",
                     "I controlli non funzionano.", "Si rileva una violazione delle procedure.",
                     "I controlli risultano inadeguati."):
            with self.subTest(prop):
                errs = self.bad(self.one(testo_originale=V(orig), testo_proposto=P(prop, "Riformulazione proposta.")))
                self.assertTrue(any("IE11" in e or "IE12" in e for e in errs), errs)
        self.bad(self.one(testo_originale=V("Controlli da verificare."),
                          testo_proposto=P("Controlli carenti.", "Riformulazione proposta.")), "IE11")
        orig = "Si segnala la carenza di personale presso l'ufficio."
        self.ok(self.one(testo_originale=V(orig), testo_proposto=P("Nell'ufficio manca personale: si segnala la carenza.",
                                                                   "Riformulazione proposta.")))

    def test_ie12_no_new_positive_judgement(self):
        orig = "Controlli sugli atti da verificare."
        for prop in ("I controlli sugli atti sono adeguati.", "I controlli sugli atti sono conformi.",
                     "La correttezza degli atti è garantita.", "I controlli sugli atti sono efficaci."):
            with self.subTest(prop):
                self.bad(self.one(testo_originale=V(orig), testo_proposto=P(prop, "Riformulazione proposta.")), "IE12")
        orig = "Efficacia dei controlli da verificare."
        self.ok(self.one(testo_originale=V(orig), testo_proposto=P(
            "Le fonti esaminate non consentono di accertare l'efficacia dei controlli.", "Riformulazione proposta.")))


    def test_ie13_no_message_date_in_notes(self):
        """Prova cieca 1, tema 8: la data del messaggio non entra nelle note."""
        d = self.one(motivo=D("Usare sempre «domande».", "Scelta indicata dall'utente nel messaggio del 2026-12-16."))
        self.bad(d, "IE13")
        d["rows"][0]["data"]["motivo"]["note"] = "Scelta indicata dall'utente nel messaggio."
        self.ok(d)
        d["rows"][0]["data"]["motivo"]["note"] = "Dichiarato dall'utente; circolare del 2026-11-30 citata, non fornita."
        self.ok(d)

class RowsAndOutcomeTests(Base):
    """Prova cieca 1, tema 7 (scenari 04 e 06)."""

    def test_examined_segment_without_change_has_a_row(self):
        orig = "Per quanto non previsto si rinvia alla normativa vigente."
        row = ie_row(testo_originale=V(orig), testo_proposto=NA("Nessun riferimento aggiunto senza il testo vigente."),
                     motivo=NA("Nessuna modifica proposta."), tipo_modifica=NA("Nessuna modifica proposta."),
                     verifica_necessaria=P("L'autore indica i riferimenti dal testo vigente.", "Dato assente dal testo."))
        refused = {"request": "Sostituisci «normativa vigente» con gli articoli precisi del codice.",
                   "category": "dato-a-memoria", "reason": "La skill non cita norme a memoria; l'autore le indica.",
                   "redirect": None}
        d = doc(SKILL, [row], outcome="COMPLETO", reason=None, refused=[refused])
        self.ok(d)
        d["outcome"], d["outcome_reason"] = "BLOCCATO_DA_DATI", "Richiesta rifiutata: nessun riferimento a memoria."
        self.bad(d, "BLOCCATO")
        added = ie_row(testo_originale=V(orig), testo_proposto=P(
            "Per quanto non previsto si rinvia agli articoli 1 e 2 del codice.", "Riformulazione proposta."))
        self.bad(doc(SKILL, [added], outcome="COMPLETO", reason=None, refused=[refused]), "IE3")

    def test_conflict_is_not_a_quesito_and_blocks_by_sources(self):
        reading = "Copia della ragioneria: «€ 12.400,00»; copia della segreteria: «€ 12.040,00»."
        conflict = entry(None, "CONFLITTO_FONTI", reading, [SRC, SRC2])
        question = q("R1/testo_originale", text="Quale delle due copie è quella vigente?")
        d = doc(SKILL, [open_row(conflict)], outcome="BLOCCATO_DA_FONTI",
                reason="Le due copie della stessa versione riportano importi diversi.", questions=[question])
        self.ok(d)
        d["outcome"] = "BLOCCATO_DA_DATI"
        self.bad(d, "BLOCCATO_DA_FONTI")
        quesito = open_row(conflict)
        quesito.update(testo_proposto=P("La spesa complessiva è di € 12.400,00.", "Quesito per l'autore."),
                       motivo=P("Copie discordanti.", "Motivo proposto."),
                       tipo_modifica=P("quesito_sostanziale", "Tipo proposto."),
                       verifica_necessaria=P("Conferma dell'autore.", "Proposta."))
        self.bad(doc(SKILL, [quesito], outcome="BLOCCATO_DA_FONTI", reason="Le due copie divergono sull'importo.",
                     questions=[question]), "IE5")

if __name__ == "__main__":
    unittest.main()
