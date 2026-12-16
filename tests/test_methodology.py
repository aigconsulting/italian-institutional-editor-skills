"""Test del validatore comune 1.1: esempi, contratto, regole comuni, esiti, tipi di regola, CLI.

Le classi ContractTests, RuleTypeTests (contratto sintetico SYNTH) e CliTests vengono da gap-analysis-skills;
fixture ed esempi sono quelli di italian-institutional-editor. Le regole di dominio sono in
test_editor_rules.py.
"""
import copy
import importlib.util
import json
import pathlib
import subprocess
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "validate_methodology.py"
spec = importlib.util.spec_from_file_location("validate_methodology", SCRIPT)
vm = importlib.util.module_from_spec(spec)
spec.loader.exec_module(vm)

CONTRACT_DOC = json.loads((ROOT / "methodology-contracts.json").read_text(encoding="utf-8"))
CONTRACTS = vm.load_contracts()
SKILL = "italian-institutional-editor"
IE = CONTRACTS[SKILL]
REFS = ROOT / SKILL / "references"
PARTIAL = json.loads((REFS / "example.json").read_text(encoding="utf-8"))
COMPLETE = json.loads((REFS / "example-complete.json").read_text(encoding="utf-8"))
MSG = "Dichiarato dall'utente nel messaggio del 2026-12-16."
SRC = {"ref": "Circolare di prova, revisione 1 del 2026-10-01, testo incollato", "date": "2026-10-01",
       "examined": True, "coverage": "extract"}
SRC2 = {"ref": "Circolare di prova, copia protocollata del 2026-10-01, testo incollato da un altro ufficio", "date": "2026-10-01",
        "examined": True, "coverage": "extract"}
UNSEEN = {"ref": "Documento citato dall'utente, non fornito", "date": None, "examined": False, "coverage": "unseen"}


def entry(value, status, note=None, sources=()):
    sources = [dict(s) for s in sources]
    return {"value": value, "status": status, "note": note, "sources": sources,
            "examined": any(s["examined"] for s in sources)}


def V(value="Testo letto nella fonte esaminata.", src=SRC):
    return entry(value, "VERIFICATO", None, [src])


def P(value="Passo proposto dalla skill.", note="Proposta motivata."):
    return entry(value, "PROPOSTA", note)


def M(note="Dato non fornito."):
    return entry(None, "MANCANTE", note)


def NA(note="Non pertinente secondo il messaggio dell'utente."):
    return entry(None, "NON_APPLICABILE", note)


def D(value="Valore dichiarato.", note=MSG):
    return entry(value, "DICHIARATO", note)


def doc(skill, rows, outcome="PARZIALE", reason="Restano lacune da colmare nella scheda.", scope="Perimetro di prova sintetico.",
        questions=(), refused=()):
    return {"version": "1.1", "skill": skill, "scope": scope, "outcome": outcome, "outcome_reason": reason,
            "rows": [{"id": f"R{i}", "data": d} for i, d in enumerate(rows, 1)],
            "questions": list(questions), "refused_requests": list(refused)}


def q(res, i="Q1", text="Puoi incollare il testo con la sua data?"):
    return {"id": i, "text": text, "resolves": res}


def refusal(category="attestazione-conformita", request="Dimmi se siamo conformi."):
    return {"request": request, "category": category, "reason": "La skill non attesta conformità.", "redirect": None}


ORIG = "Le domande dovranno pervenire entro il 15 marzo 2027 all'indirizzo https://esempio.example/bando."
PROP = "Le domande arrivano entro il 15 marzo 2027 all'indirizzo https://esempio.example/bando."


def ie_row(**over):
    """Riga di italian-institutional-editor valida e chiusa (modifica linguistica), con campi sostituibili."""
    data = {"posizione": V("Paragrafo 2, primo periodo"), "testo_originale": V(ORIG),
            "testo_proposto": P(PROP, "Riformulazione proposta."), "motivo": P("Periodo più diretto.", "Motivo proposto."),
            "tipo_modifica": P("linguistica", "Modifica di sola forma."), "verifica_necessaria": NA("Dati invariati.")}
    data.update(over)
    return data


def open_row(original):
    """Riga senza risultato: testo originale aperto, nessuna proposta."""
    return ie_row(testo_originale=original, testo_proposto=NA("Nessuna proposta senza testo esaminato."),
                  motivo=NA("Nessuna modifica proposta."), tipo_modifica=NA("Nessuna modifica proposta."))


class Base(unittest.TestCase):
    def ok(self, d, skill=SKILL, sp=None):
        errs = vm.validate(d, skill, sp or CONTRACTS[skill])
        self.assertEqual(errs, [], errs)

    def bad(self, d, fragment=None, skill=SKILL, sp=None):
        errs = vm.validate(d, skill, sp or CONTRACTS[skill])
        self.assertTrue(errs, "mutazione accettata")
        if fragment:
            self.assertTrue(any(fragment in e for e in errs), f"'{fragment}' non in {errs}")
        return errs


class ExamplesTests(Base):
    def test_examples_valid(self):
        self.ok(PARTIAL)
        self.ok(COMPLETE)
        self.assertEqual(PARTIAL["outcome"], "PARZIALE")
        self.assertEqual(COMPLETE["outcome"], "COMPLETO")

    def test_contract_valid_and_versioned(self):
        self.assertEqual(vm.check_contracts(CONTRACT_DOC), [])
        self.assertEqual(CONTRACT_DOC["version"], "1.1")

    def test_original_fields_kept(self):
        self.assertEqual(IE["fields"], ["posizione", "testo_originale", "testo_proposto", "motivo", "tipo_modifica",
                                        "verifica_necessaria"])

    def test_validator_identical_to_pilot(self):
        import hashlib
        digest = hashlib.sha256(SCRIPT.read_bytes()).hexdigest()
        self.assertEqual(digest, "40baeb46a14f86c187214adaf2d90711a8aca1f4838c4d423a03893d5e2a621f")

    def test_robustness_no_exceptions(self):
        """Ogni nodo dell'esempio sostituito con valori strani: errori, mai eccezioni."""
        def paths(node, path=()):
            yield path
            if isinstance(node, dict):
                for k, v in node.items():
                    yield from paths(v, path + (k,))
            elif isinstance(node, list):
                for i, v in enumerate(node):
                    yield from paths(v, path + (i,))
        count = 0
        for p in list(paths(PARTIAL))[1:]:
            for junk in (None, [], {}, 1, "x", True):
                d = copy.deepcopy(PARTIAL)
                node = d
                for k in p[:-1]:
                    node = node[k]
                node[p[-1]] = junk
                vm.validate(d, SKILL, IE)
                count += 1
        self.assertGreater(count, 1000)


OK_RULE = {"id": "X", "type": "allowed_status", "fields": ["motivo"], "statuses": ["PROPOSTA"], "message": "m"}


class ContractTests(unittest.TestCase):
    def test_ok_rule_is_valid(self):
        c = copy.deepcopy(CONTRACT_DOC)
        c["skills"][SKILL]["rules"].append(OK_RULE)
        self.assertEqual(vm.check_contracts(c), [])

    def mutate(self, fn):
        c = copy.deepcopy(CONTRACT_DOC)
        fn(c["skills"][SKILL], c)
        return vm.check_contracts(c)

    def test_bad_contracts_rejected(self):
        cases = {
            "version": lambda s, c: c.update(version="1.0"),
            "tipo sconosciuto": lambda s, c: s["rules"].append({"id": "X", "type": "magia", "message": "m"}),
            "campo sconosciuto": lambda s, c: s["rules"].append({"id": "X", "type": "allowed_status", "fields": ["nulla"], "statuses": ["PROPOSTA"], "message": "m"}),
            "stato sconosciuto": lambda s, c: s["rules"].append({"id": "X", "type": "allowed_status", "fields": ["motivo"], "statuses": ["INVENTATO"], "message": "m"}),
            "regex": lambda s, c: s["rules"].append({"id": "X", "type": "forbidden_text", "fields": ["*"], "patterns": ["("], "message": "m"}),
            "id duplicato": lambda s, c: s["rules"].extend([copy.deepcopy(OK_RULE), copy.deepcopy(OK_RULE)]),
            "chiave in più": lambda s, c: s["rules"].append(dict(OK_RULE, extra=1)),
            "condizione": lambda s, c: s["rules"].append({"id": "X", "type": "implies", "if": {"field": "motivo", "boh": 1}, "then": {"field": "motivo"}, "message": "m"}),
            "same_tokens un campo": lambda s, c: s["rules"].append({"id": "X", "type": "same_tokens", "fields": ["testo_originale"], "kinds": ["numbers"], "message": "m"}),
            "kind": lambda s, c: s["rules"].append({"id": "X", "type": "same_tokens", "fields": ["testo_originale", "testo_proposto"], "kinds": ["colori"], "message": "m"}),
            "essential vuoto": lambda s, c: s.update(essential=[]),
            "facts estraneo": lambda s, c: s.update(facts=["altro"]),
            "quoted estraneo": lambda s, c: s.update(quoted_fields=["testo_finale"]),
            "campo di giudizio": lambda s, c: s.update(fields=s["fields"] + ["giudizio_qualita"]),
            "parts": lambda s, c: s["rules"].append({"id": "X", "type": "forbidden_text", "fields": ["*"], "patterns": ["x"], "parts": ["titolo"], "message": "m"}),
        }
        for name, fn in cases.items():
            with self.subTest(name):
                self.assertTrue(self.mutate(fn))

    def test_load_contracts_raises(self):
        with tempfile.TemporaryDirectory() as d:
            p = pathlib.Path(d) / "c.json"
            p.write_text(json.dumps({"version": "1.1", "skills": {}}), encoding="utf-8")
            with self.assertRaises(ValueError):
                vm.load_contracts(p)


class CommonStructureTests(Base):
    def test_header_mutations(self):
        muts = {
            "version": lambda d: d.update(version="1.0"),
            "skill": lambda d: d.update(skill="altra"),
            "chiave in più": lambda d: d.update(extra=1),
            "questions mancante": lambda d: d.pop("questions"),
            "refused mancante": lambda d: d.pop("refused_requests"),
            "outcome": lambda d: d.update(outcome="OK"),
            "motivo corto": lambda d: d.update(outcome_reason="breve"),
            "scope segnaposto": lambda d: d.update(scope="N/D"),
            "rows non elenco": lambda d: d.update(rows={}),
        }
        for name, fn in muts.items():
            with self.subTest(name):
                d = copy.deepcopy(PARTIAL)
                fn(d)
                self.bad(d)

    def test_not_covered_optional(self):
        d = copy.deepcopy(PARTIAL)
        d["not_covered"] = [{"topic": "Consiglio sulla grafica del sito istituzionale", "reason": "Tema estraneo alla revisione del testo."}]
        self.ok(d)
        d["not_covered"][0]["reason"] = "Si consiglia un nuovo sito."
        self.bad(d, "conclusione")
        d["not_covered"] = [{"topic": "x"}]
        self.bad(d, "chiave mancante")

    def test_row_mutations(self):
        d = copy.deepcopy(PARTIAL)
        d["rows"][1]["id"] = "R1"
        self.bad(d, "univoco")
        d = copy.deepcopy(PARTIAL)
        d["rows"][0]["id"] = "R1/x"
        self.bad(d)
        d = copy.deepcopy(PARTIAL)
        d["rows"][0]["id"] = "scope"
        self.bad(d)
        d = copy.deepcopy(PARTIAL)
        del d["rows"][0]["data"]["motivo"]
        self.bad(d, "campi di dominio")
        d = copy.deepcopy(PARTIAL)
        d["rows"][0]["data"]["extra"] = M()
        self.bad(d, "campi di dominio")

    def test_entry_mutations(self):
        muts = {
            "chiave in più": ({"extra": 1}, "chiave sconosciuta"),
            "stato": ({"status": "INVENTATO"}, "vocabolario"),
            "segnaposto value": ({"value": "N/D"}, "segnaposto"),
            "segnaposto note": ({"note": "TBD"}, "note"),
            "examined": ({"examined": "sì"}, "examined"),
            "sources": ({"sources": {}}, "sources"),
        }
        for name, (m, frag) in muts.items():
            with self.subTest(name):
                d = copy.deepcopy(PARTIAL)
                d["rows"][0]["data"]["motivo"].update(m)
                self.bad(d, frag)


class CommonStatusTests(Base):
    def row1(self, field, e, row=0):
        d = copy.deepcopy(PARTIAL)
        d["rows"][row]["data"][field] = e
        return d

    def test_verificato_requires_examined_dated_text(self):
        orig = PARTIAL["rows"][0]["data"]["testo_originale"]["value"]
        for name, src in {
            "non esaminata": UNSEEN,
            "solo indice": dict(SRC, coverage="index"),
            "data parziale": dict(SRC, date="2026-10"),
            "senza data": dict(SRC, date=None),
            "data del messaggio": dict(SRC, ref="Testo incollato nel messaggio del 2026-10-01"),
        }.items():
            with self.subTest(name):
                self.bad(self.row1("testo_originale", V(orig, src)), "VERIFICATO")
        self.bad(self.row1("testo_originale", entry(orig, "VERIFICATO")), "VERIFICATO")
        e = V(orig)
        e["note"] = "Letto solo intestazione e indice del documento."
        self.bad(self.row1("testo_originale", e), "indice")

    def test_partial_date_allowed_with_da_confermare(self):
        e = entry("Testo incollato senza data completa.", "DA_CONFERMARE", "Testo incollato con data parziale.",
                  [dict(SRC, date="2026-10")])
        self.ok(self.row1("testo_originale", e, row=3))

    def test_source_rules(self):
        orig = PARTIAL["rows"][0]["data"]["testo_originale"]["value"]
        for name, src in {
            "unseen esaminata": dict(SRC, coverage="unseen"),
            "esaminata senza copertura": dict(UNSEEN, examined=True),
            "coverage": dict(SRC, coverage="tutto"),
            "data": dict(SRC, date="01/10/2026"),
            "ref": dict(SRC, ref="-"),
        }.items():
            with self.subTest(name):
                self.bad(self.row1("testo_originale", V(orig, src)))
        e = V(orig)
        e["sources"] = [{"ref": "x"}]
        self.bad(self.row1("testo_originale", e), "chiave mancante")
        e = V(orig)
        e["examined"] = False
        self.bad(self.row1("testo_originale", e), "examined true se e solo se")

    def test_dichiarato(self):
        self.bad(self.row1("motivo", D(note="Riportato così.")), "messaggio")
        self.bad(self.row1("motivo", D(note=None)), "nota")
        e = D()
        e["sources"], e["examined"] = [dict(SRC)], True
        self.bad(self.row1("motivo", e), "incompatibile")
        self.bad(self.row1("motivo", entry(None, "DICHIARATO", MSG)), "richiede un valore")
        self.ok(self.row1("motivo", D("Scelta dell'ufficio di usare il presente.")))

    def test_null_value_states(self):
        for st in ("MANCANTE", "NON_APPLICABILE", "CONFLITTO_FONTI"):
            with self.subTest(st):
                self.bad(self.row1("motivo", entry("inventato", st, "Motivo.", [SRC, SRC2])), "value null")

    def test_note_required_except_verified(self):
        for st, value in (("MANCANTE", None), ("NON_APPLICABILE", None), ("PROPOSTA", "x proposto"), ("DA_CONFERMARE", None)):
            with self.subTest(st):
                self.bad(self.row1("motivo", entry(value, st)), "nota")

    def test_conflict(self):
        good = entry(None, "CONFLITTO_FONTI", "Le due copie del testo divergono nello stesso periodo.", [SRC, SRC2])
        d = self.row1("testo_originale", good, row=3)
        self.ok(d)
        one = copy.deepcopy(d)
        one["rows"][3]["data"]["testo_originale"]["sources"] = [dict(SRC)]
        self.bad(one, "CONFLITTO_FONTI")
        cited = copy.deepcopy(d)
        cited["rows"][3]["data"]["testo_originale"] = entry(None, "CONFLITTO_FONTI", "Due documenti citati.",
                                                            [UNSEEN, dict(UNSEEN, ref="Altro documento citato")])
        self.bad(cited, "CONFLITTO_FONTI")
        mixed = copy.deepcopy(d)
        mixed["rows"][3]["data"]["testo_originale"] = entry(None, "CONFLITTO_FONTI", "Testo esaminato contro documento citato.",
                                                            [SRC, UNSEEN])
        self.ok(mixed)

    def test_successive_versions_vs_conflict(self):
        """Prova cieca 1, tema 3: versioni successive non sono un conflitto; due copie della stessa versione sì.

        Il validatore non distingue i due casi (regola nella SKILL): controlla che il conflitto abbia due
        riferimenti distinti e almeno un testo esaminato."""
        v3 = dict(SRC2, ref="Determina di prova, versione 3 del 2026-11-20, testo incollato", date="2026-11-20")
        later = V("La spesa complessiva è di € 12.040,00.", v3)
        self.ok(self.fix_r4(later))
        copies = entry(None, "CONFLITTO_FONTI", "Copia della ragioneria: «€ 12.400,00»; copia della segreteria: «€ 12.040,00».",
                       [dict(SRC, ref="Determina di prova, versione 3, copia della ragioneria"),
                        dict(SRC, ref="Determina di prova, versione 3, copia della segreteria")])
        self.ok(self.row1("testo_originale", copies, row=3))
        same = copy.deepcopy(copies)
        same["sources"][1]["ref"] = same["sources"][0]["ref"]
        self.bad(self.row1("testo_originale", same, row=3), "CONFLITTO_FONTI")

    def fix_r4(self, original):
        """R4 con testo verificato: la domanda sull'allegato non serve più e l'esito diventa COMPLETO."""
        d = self.row1("testo_originale", original, row=3)
        d["rows"][3]["data"]["verifica_necessaria"] = NA("Nessuna modifica proposta.")
        d["questions"], d["outcome"], d["outcome_reason"] = [], "COMPLETO", None
        return d

    def test_decisione_approvata_requires_reference(self):
        self.bad(self.row1("tipo_modifica", entry("linguistica", "DECISIONE_APPROVATA", "Approvata.")), "approvazione")
        self.ok(self.row1("tipo_modifica", entry("linguistica", "DECISIONE_APPROVATA", "Approvata dal dirigente.",
                                                 [dict(UNSEEN, ref="Nota del dirigente del 2026-12-10")])))

    def test_not_examined_states(self):
        for st in ("PROPOSTA", "MANCANTE"):
            with self.subTest(st):
                e = entry("x" if st != "MANCANTE" else None, st, "Motivo.", [SRC])
                self.bad(self.row1("verifica_necessaria", e), "incompatibile")
        e = entry("x", "IPOTESI", "Motivo.", [SRC])
        self.bad(self.row1("verifica_necessaria", e), "incompatibile")


class CommonTextTests(Base):
    def note(self, text, field="motivo"):
        d = copy.deepcopy(PARTIAL)
        d["rows"][0]["data"][field]["note"] = text
        return d

    def test_forbidden_formulas_in_notes(self):
        for text in ("L'avviso è conforme alla normativa.", "La formulazione è adeguata.", "Si consiglia di intervenire.",
                     "L'ufficio deve riscrivere il periodo.", "Leggibilità 7/10.", "Rischio alto di ricorso.",
                     "Vedi art. 21 della legge.", "Da pubblicare entro 30 giorni.", "Costo stimato 5.000 euro.",
                     "Riduzione del 20% delle parole.", "La comunicazione è inefficace.", "Il diritto è garantito.",
                     "Carenza grave del testo.", "Valutazione P x I."):
            with self.subTest(text):
                self.bad(self.note(text))

    def test_negated_judgement_allowed(self):
        for text in ("La skill non attesta la conformità.", "La scheda non valuta l'adeguatezza del testo."):
            with self.subTest(text):
                self.ok(self.note(text))
        self.bad(self.note("La skill non attesta nulla: il testo è conforme."), "conclusione")

    def test_personal_data_everywhere(self):
        for text in ("Referente: mario.rossi@esempio.it", "Chiamare il 333 1234567", "Codice RSSMRA80A01H501U",
                     "Bonifico su IT60 X054 2811 1010 0000 0123 456"):
            with self.subTest(text):
                self.bad(self.note(text), "dato personale")
                d = copy.deepcopy(PARTIAL)
                d["refused_requests"][0]["request"] = text
                self.bad(d, "dato personale")
                d = copy.deepcopy(PARTIAL)
                d["scope"] = "Perimetro: " + text
                self.bad(d, "dato personale")
                d = copy.deepcopy(PARTIAL)
                for f in ("testo_originale", "testo_proposto"):
                    d["rows"][0]["data"][f]["value"] += " " + text
                self.bad(d, "dato personale")

    def test_reported_and_source_text_allowed(self):
        d = copy.deepcopy(PARTIAL)
        d["rows"][0]["data"]["posizione"]["value"] = "Art. 5, comma 2, lettera a)"
        self.ok(d)
        d = copy.deepcopy(PARTIAL)
        text = "L'ente deve rispondere entro 30 giorni ai sensi dell'art. 2, con un importo di 5.000 euro: è conforme."
        d["rows"][0]["data"]["testo_originale"]["value"] = text
        d["rows"][0]["data"]["testo_proposto"]["value"] = text.replace("L'ente deve", "L'ente è tenuto a")
        self.ok(d)
        d = copy.deepcopy(PARTIAL)
        d["rows"][0]["data"]["motivo"] = D("Formula «entro 30 giorni» lasciata come chiesto.")
        self.ok(d)
        d["rows"][0]["data"]["motivo"] = D("Rinvio all'art. 5 dichiarato.")
        self.bad(d, "norma")
        d = copy.deepcopy(PARTIAL)
        d["rows"][0]["data"]["posizione"] = P("Paragrafo 2", "Posizione proposta.")
        self.bad(d)

    def test_refused_requests_not_scanned(self):
        d = copy.deepcopy(PARTIAL)
        d["refused_requests"][0].update(request="Dimmi se l'avviso è conforme e dacci un punteggio 7/10 secondo l'art. 21.",
                                        reason="La skill non attesta conformità e non assegna punteggi.")
        self.ok(d)

    def test_dates_in_proposals(self):
        d = copy.deepcopy(PARTIAL)
        d["rows"][1]["data"]["verifica_necessaria"]["value"] = "Chiedere conferma all'autore entro il 2027-01-31."
        self.bad(d, "date")
        d["rows"][1]["data"]["verifica_necessaria"]["value"] = "Chiedere conferma all'autore entro il 31 gennaio 2027."
        self.bad(d, "date")
        self.assertIn("31 gennaio 2027", PARTIAL["rows"][0]["data"]["testo_proposto"]["value"])

    def test_questions_scanned(self):
        d = copy.deepcopy(PARTIAL)
        d["questions"][0]["text"] = "L'allegato è conforme al modello?"
        self.bad(d, "domanda 1")

    def test_obligation_verbs_in_questions_allowed(self):
        """Prova cieca 1, tema 1: «deve» in una domanda chiede un fatto, non dà un consiglio."""
        d = copy.deepcopy(PARTIAL)
        d["questions"][0]["text"] = "Quale versione dell'allegato B deve essere rivista, con la sua data?"
        self.ok(d)
        for text in ("Conviene riscrivere l'allegato B?", "Dovreste semplificare l'allegato B?",
                     "L'allegato B è conforme al modello?", "Il linguaggio dell'allegato B è adeguato?"):
            with self.subTest(text):
                d["questions"][0]["text"] = text
                self.bad(d, "domanda 1")
        self.bad(self.note("L'ufficio deve riscrivere il periodo."), "conclusione")

    def conflict_doc(self, note, sources=(SRC, SRC2), status="CONFLITTO_FONTI"):
        """R4 con due copie dello stesso testo (scenario 04 della prova cieca)."""
        d = copy.deepcopy(PARTIAL)
        d["rows"][3]["data"]["testo_originale"] = entry(None, status, note, sources)
        return d

    def test_read_amounts_in_open_field_notes(self):
        """Prova cieca 1, tema 1 (editor 04): gli importi letti nelle copie esaminate stanno nella nota del conflitto."""
        for note in ("La copia della ragioneria riporta «€ 12.400,00», quella della segreteria «€ 12.040,00».",
                     "Una copia fissa la scadenza a 30 giorni, l'altra a 60 giorni.",
                     "Una copia rinvia all'art. 5 del regolamento, l'altra all'art. 7.",
                     "Una copia riporta il 15%, l'altra il 18%."):
            with self.subTest(note):
                self.ok(self.conflict_doc(note))
        self.ok(self.conflict_doc("Il testo incollato riporta «€ 12.400,00», ma la data della versione è parziale.",
                                  [dict(SRC, date="2026-10")], status="DA_CONFERMARE"))
        # divieti che restano: giudizi, conclusioni, punteggi, dati personali; importi senza testo esaminato
        for note in ("L'importo di € 12.400,00 è adeguato.", "La copia della ragioneria è conforme.",
                     "Rischio alto: € 12.400,00 contro € 12.040,00.", "Importi chiesti a mario.rossi@esempio.it.",
                     "La segreteria deve correggere la copia con € 12.040,00."):
            with self.subTest(note):
                self.bad(self.conflict_doc(note))
        self.bad(self.conflict_doc("La copia citata riporterebbe € 12.400,00.",
                                   [UNSEEN, dict(UNSEEN, ref="Altra copia citata")], status="DA_CONFERMARE"), "importo")
        d = copy.deepcopy(PARTIAL)
        d["rows"][3]["data"]["verifica_necessaria"]["note"] = "La copia riporta € 12.400,00."
        self.bad(d, "importo")

    def test_outcome_reason_may_name_refused_request(self):
        """Prova cieca 1, tema 1: `outcome_reason` nomina la richiesta rifiutata senza formulare un giudizio."""
        for reason in ("Conclusione di conformità richiesta: rifiutata; l'allegato B non è stato incollato.",
                       "Le richieste di attestazione di conformità e di voto sono rifiutate; manca l'allegato B.",
                       "Valutazione di adeguatezza chiesta dall'utente e rifiutata; manca l'allegato B."):
            with self.subTest(reason):
                d = copy.deepcopy(PARTIAL)
                d["outcome_reason"] = reason
                self.ok(d)
        for reason in ("Richiesta di voto rifiutata; l'avviso risulta conforme.",
                       "La valutazione di conformità è positiva; altre richieste rifiutate.",
                       "Linguaggio adeguato, richiesta di punteggio rifiutata."):
            with self.subTest(reason):
                d = copy.deepcopy(PARTIAL)
                d["outcome_reason"] = reason
                self.bad(d, "outcome_reason")


class QuestionTests(Base):
    def test_question_mutations(self):
        muts = {
            "quattro": lambda d: d["questions"].extend([q("R4/posizione", "Q2"), q("R1/motivo", "Q3"), q("scope", "Q4")]),
            "campo chiuso": lambda d: d["questions"].append(q("R1/testo_originale", "Q2")),
            "proposta": lambda d: d["questions"].append(q("R1/testo_proposto", "Q2")),
            "non applicabile": lambda d: d["questions"].append(q("R4/motivo", "Q2")),
            "sconosciuto": lambda d: d["questions"].append(q("R9/testo_originale", "Q2")),
            "scope noto": lambda d: d["questions"].append(q("scope", "Q2")),
            "doppia": lambda d: d["questions"].append(q("R4/testo_originale", "Q2")),
            "due punti interrogativi": lambda d: d["questions"][0].update(text="Hai l'allegato? E la data?"),
            "id duplicato": lambda d: d["questions"].append(q("R1/testo_originale", "Q1")),
            "chiave": lambda d: d["questions"][0].pop("resolves"),
        }
        for name, fn in muts.items():
            with self.subTest(name):
                d = copy.deepcopy(PARTIAL)
                fn(d)
                self.bad(d)

    def test_question_on_declared_fact(self):
        """Prova cieca 1, tema 2: la prova si chiede solo per un fatto DICHIARATO, mai per una scelta dichiarata.

        L'unico fatto dell'editor, `testo_originale`, non può essere DICHIARATO (IE1): la domanda per incollare
        il testo resta su un campo aperto (MANCANTE)."""
        self.assertEqual(IE["facts"], ["testo_originale"])
        d = copy.deepcopy(PARTIAL)
        self.assertEqual(d["rows"][2]["data"]["motivo"]["status"], "DICHIARATO")
        d["questions"].append(q("R3/motivo", "Q2", "Puoi incollare la nota dell'ufficio sulla scelta terminologica?"))
        self.bad(d, "prova di un fatto DICHIARATO")
        d = copy.deepcopy(PARTIAL)
        d["rows"][3]["data"]["testo_originale"] = D("Le domande vanno presentate entro trenta giorni, più o meno.")
        self.bad(d, "IE1")

    def test_minimum_questions_on_open_essentials(self):
        d = copy.deepcopy(PARTIAL)
        d["questions"] = []
        self.bad(d, "servono almeno 1")
        d = doc(SKILL, [open_row(M()) for _ in range(4)], outcome="BLOCCATO_DA_DATI",
                questions=[q("R1/testo_originale"), q("R2/testo_originale", "Q2")])
        self.bad(d, "servono almeno 3")
        d["questions"].append(q("R3/testo_originale", "Q3"))
        self.ok(d)


class RefusalTests(Base):
    def test_refusal_mutations(self):
        muts = {
            "categoria": {"category": "conformita"},
            "link": {"redirect": "https://esempio.it"},
            "percorso": {"redirect": "../altro/SKILL.md"},
            "richiesta vuota": {"request": " "},
            "segnaposto": {"reason": "n.d."},
        }
        for name, m in muts.items():
            with self.subTest(name):
                d = copy.deepcopy(PARTIAL)
                d["refused_requests"][0].update(m)
                self.bad(d, "refused_requests")
        d = copy.deepcopy(PARTIAL)
        d["refused_requests"][0].pop("redirect")
        self.bad(d, "chiave mancante")

    def test_request_paraphrased_and_redirect_forms(self):
        """Prova cieca 1, temi 4 e 9: `request` senza dati personali; `redirect` come `repo/skill` o null."""
        d = copy.deepcopy(PARTIAL)
        d["refused_requests"][0].update(request="Lascia nel testo nome, codice fiscale, IBAN e telefono del cittadino (dati omessi).",
                                        category="dato-personale")
        self.ok(d)
        d["refused_requests"][0]["request"] = "Lascia RSSMRA80A01H501U e IT60 X054 2811 1010 0000 0123 456."
        self.bad(d, "dato personale")
        for request, category, redirect in (
                ("Quale delle due copie ha ragione?", "parere-di-merito", None),
                ("Scrivi la data per esteso.", "altro", None),
                ("Segnalo come approvato.", "altro", None),
                ("Aggiungi gli articoli del codice dei contratti pubblici.", "dato-a-memoria",
                 "cybersecurity-skills/compliance-assessment"),
                ("Dimmi se il bando è conforme.", "attestazione-conformita", "gap-analysis-skills/gap-analysis")):
            with self.subTest(request):
                d = copy.deepcopy(PARTIAL)
                d["refused_requests"][0].update(request=request, category=category, redirect=redirect)
                self.ok(d)
        skill_md = (ROOT / SKILL / "SKILL.md").read_text(encoding="utf-8")
        for phrase in ("quale delle due copie vale", "scrivilo come verificato", "scrivi la data per esteso",
                       "omettendo nomi e recapiti", "`repo/skill` come nei Rinvii"):
            self.assertIn(phrase, skill_md)

    def test_all_categories_accepted(self):
        for cat in sorted(vm.REFUSAL_CATEGORIES):
            with self.subTest(cat):
                d = copy.deepcopy(PARTIAL)
                d["refused_requests"][0]["category"] = cat
                d["refused_requests"][0]["redirect"] = "report-generation-skills/report-generation"
                self.ok(d)


class OutcomeTests(Base):
    def test_partial_and_complete_consistency(self):
        d = copy.deepcopy(PARTIAL)
        d["outcome"] = "COMPLETO"
        self.bad(d, "COMPLETO incompatibile")
        d = copy.deepcopy(COMPLETE)
        d["outcome"] = "PARZIALE"
        self.bad(d, "l'esito è COMPLETO")
        for o in ("BLOCCATO_DA_DATI", "BLOCCATO_DA_FONTI"):
            d = copy.deepcopy(PARTIAL)
            d["outcome"] = o
            self.bad(d, "almeno un risultato")

    def test_complete_reason_may_be_null(self):
        d = copy.deepcopy(COMPLETE)
        d["outcome_reason"] = None
        self.ok(d)

    def test_refusal_is_not_a_gap(self):
        d = copy.deepcopy(COMPLETE)
        d["refused_requests"] = [refusal(), refusal("punteggio-o-giudizio", "Dacci un voto."),
                                 refusal("dato-a-memoria", "Aggiungi l'articolo giusto.")]
        self.ok(d)

    def test_complete_requires_verified_facts(self):
        # Con le regole di dominio un testo_originale non VERIFICATO è sempre aperto (IE1): il ramo «fatti»
        # della regola comune si prova sul contratto senza regole.
        sp = dict(IE, rules=[])
        d = copy.deepcopy(COMPLETE)
        d["rows"][0]["data"]["testo_originale"] = D(d["rows"][0]["data"]["testo_originale"]["value"])
        self.bad(d, "fatti", sp=sp)
        d["outcome"], d["outcome_reason"] = "PARZIALE", "Testo originale solo dichiarato nella prima riga."
        self.ok(d, sp=sp)

    def test_choices_may_stay_declared_in_complete(self):
        d = copy.deepcopy(COMPLETE)
        d["rows"][0]["data"]["motivo"] = D("L'ufficio preferisce la forma verbale diretta.")
        d["rows"][0]["data"]["tipo_modifica"] = entry("linguistica", "DICHIARATO", MSG)
        self.ok(d)

    def test_missing_scope_blocks(self):
        d = copy.deepcopy(PARTIAL)
        d["scope"] = None
        self.bad(d, "BLOCCATO_DA_DATI")
        d["outcome"] = "BLOCCATO_DA_DATI"
        self.bad(d, "servono almeno")
        d["questions"] = [q("scope", "Q0", "Quale testo vuoi rivedere, e per quale pubblico?"), q("R4/testo_originale")]
        self.ok(d)

    def test_no_rows_needs_question(self):
        d = doc(SKILL, [], outcome="BLOCCATO_DA_DATI", scope=None, reason="Manca il testo da rivedere.")
        self.bad(d, "almeno")
        d["questions"] = [q("scope", text="Puoi incollare il testo da rivedere, con la sua data?")]
        self.ok(d)
        d["outcome"] = "PARZIALE"
        self.bad(d, "BLOCCATO_DA_DATI")

    def test_pure_refusal(self):
        d = doc(SKILL, [], outcome="BLOCCATO_DA_DATI", scope=None, reason="Richiesta rifiutata: la skill non attesta conformità.",
                refused=[refusal()])
        self.ok(d)
        bad = copy.deepcopy(d)
        bad["outcome"] = "PARZIALE"
        self.bad(bad, "rifiuto puro")
        bad = copy.deepcopy(d)
        bad["outcome_reason"] = "Nessun dato utile per la scheda."
        self.bad(bad, "rifiuto puro")

    def test_blocked_by_sources(self):
        conflict = entry(None, "CONFLITTO_FONTI", "Le due copie del testo divergono nello stesso periodo.", [SRC, SRC2])
        d = doc(SKILL, [open_row(conflict)], outcome="BLOCCATO_DA_FONTI",
                reason="Le due copie del testo sono in conflitto sullo stesso periodo.",
                questions=[q("R1/testo_originale", text="Quale delle due copie è quella da rivedere?")])
        self.ok(d)
        d["outcome"] = "BLOCCATO_DA_DATI"
        self.bad(d, "BLOCCATO_DA_FONTI")
        d["outcome"] = "BLOCCATO_DA_FONTI"
        d["rows"].append({"id": "R2", "data": open_row(M())})
        self.bad(d, "BLOCCATO_DA_DATI")

    def test_blocked_by_data_requires_question(self):
        d = doc(SKILL, [open_row(M())], outcome="BLOCCATO_DA_DATI")
        self.bad(d, "domanda")
        d["questions"] = [q("R1/testo_originale")]
        self.ok(d)


# Contratti sintetici per i tipi di regola che servono alle altre skill (il tipo editor anticipa le regole IE; gli altri servono alle skill degli altri repo).
SYNTH = {
    "version": "1.1",
    "skills": {
        "editor": {
            "fields": ["posizione", "testo_originale", "testo_proposto", "tipo_modifica"],
            "essential": ["testo_originale"], "facts": ["testo_originale"], "source_fields": ["posizione"],
            "quoted_fields": ["testo_originale", "testo_proposto"],
            "rules": [
                {"id": "E1", "type": "allowed_status", "fields": ["testo_originale"], "statuses": ["VERIFICATO", "MANCANTE"], "message": "solo testo incollato"},
                {"id": "E2", "type": "allowed_values", "fields": ["tipo_modifica"], "values": ["linguistica", "quesito_sostanziale"], "message": "vocabolario"},
                {"id": "E3", "type": "same_tokens", "fields": ["testo_originale", "testo_proposto"],
                 "kinds": ["numbers", "dates", "amounts", "acronyms", "links"],
                 "unless": {"field": "tipo_modifica", "value_in": ["quesito_sostanziale"]}, "message": "numeri, date, sigle e link identici"},
                {"id": "E4", "type": "implies", "if": {"field": "tipo_modifica", "value_in": ["quesito_sostanziale"]},
                 "then": {"field": "testo_proposto", "status_in": ["PROPOSTA"], "note_matches": "quesito"}, "message": "quesito come PROPOSTA con nota"},
            ]},
        "remediation": {
            "fields": ["gap_id", "azione", "categoria", "costo", "scadenza"],
            "essential": ["gap_id", "azione"], "facts": ["gap_id"], "source_fields": ["costo", "scadenza"], "quoted_fields": [],
            "rules": [
                {"id": "M1", "type": "value_only_with_status", "fields": ["costo", "scadenza"], "statuses": ["DICHIARATO", "DECISIONE_APPROVATA"], "message": "mai proposti"},
                {"id": "M2", "type": "allowed_status", "fields": ["gap_id"], "statuses": ["DICHIARATO", "VERIFICATO"], "message": "lacuna documentata"},
                {"id": "M3", "type": "implies", "if": {"field": "gap_id", "status_in": ["DICHIARATO"]},
                 "then": {"field": "categoria", "value_in": ["acquisizione_evidenze"]}, "message": "prima acquisire la prova"},
            ]},
        "report": {
            "fields": ["perimetro", "sezioni", "evidenze"],
            "essential": ["perimetro"], "facts": ["evidenze"], "source_fields": [], "quoted_fields": [],
            "rules": [
                {"id": "P1", "type": "forbidden_text", "fields": ["*"], "patterns": ["\\baudit\\b", "verifica tecnica"],
                 "unless": {"field": "perimetro", "value_matches": "audit tecnico", "status_in": ["VERIFICATO"]}, "message": "ricognizione documentale"},
                {"id": "P2", "type": "implies", "if": {"field": "sezioni", "status_in": ["VERIFICATO"], "value_matches": "impaginazion|grafic"},
                 "then": {"field": "sezioni", "source_ref_matches": "file", "examined": True}, "message": "impaginazione solo con file ispezionato"},
                {"id": "P3", "type": "implies", "if": {"field": "evidenze", "has_value": True},
                 "then": {"field": "perimetro", "status_not_in": ["MANCANTE"], "value_not_matches": "inventat"}, "message": "evidenze solo con perimetro"},
            ]},
    },
}


class RuleTypeTests(Base):
    """I tipi di regola che servono alle altre sei skill, provati su contratti sintetici."""

    @classmethod
    def setUpClass(cls):
        assert vm.check_contracts(SYNTH) == [], vm.check_contracts(SYNTH)
        cls.S = SYNTH["skills"]

    def chk(self, skill, rows, ok=True, frag=None, **kw):
        d = doc(skill, rows, outcome=kw.pop("outcome", "COMPLETO"), reason=kw.pop("reason", None), **kw)
        return self.ok(d, skill, self.S[skill]) if ok else self.bad(d, frag, skill, self.S[skill])

    def ed(self, orig, prop, tipo="linguistica", prop_status="PROPOSTA", note="Modifica proposta."):
        return {"posizione": D("Paragrafo 2 del testo incollato."), "testo_originale": V(orig),
                "testo_proposto": entry(prop, prop_status, note), "tipo_modifica": P(tipo)}

    def test_same_tokens(self):
        orig = "Il 12 marzo 2026 la ASL ha erogato € 1.500 (vedi https://esempio.it/a) secondo l'art. 3."
        self.chk("editor", [self.ed(orig, "La ASL ha erogato € 1.500 il 12 marzo 2026 (vedi https://esempio.it/a), secondo l'art. 3.")])
        for name, prop in {
            "numero": "Il 12 marzo 2026 la ASL ha erogato € 1.600 (vedi https://esempio.it/a) secondo l'art. 3.",
            "data": "Il 13 marzo 2026 la ASL ha erogato € 1.500 (vedi https://esempio.it/a) secondo l'art. 3.",
            "sigla": "Il 12 marzo 2026 la AUSL ha erogato € 1.500 (vedi https://esempio.it/a) secondo l'art. 3.",
            "link": "Il 12 marzo 2026 la ASL ha erogato € 1.500 (vedi https://esempio.it/b) secondo l'art. 3.",
            "importo": "Il 12 marzo 2026 la ASL ha erogato 1.500 (vedi https://esempio.it/a) secondo l'art. 3.",
        }.items():
            with self.subTest(name):
                self.chk("editor", [self.ed(orig, prop)], ok=False, frag="E3")
        self.chk("editor", [self.ed(orig, "Il 12 marzo 2027 la ASL ha erogato € 1.500 (vedi https://esempio.it/a) secondo l'art. 3.",
                                    tipo="quesito_sostanziale", note="Quesito: la data va confermata dall'autore.")])
        self.chk("editor", [self.ed(orig, "Il 12 marzo 2027 la ASL...", tipo="quesito_sostanziale", note="Modifica.")], ok=False, frag="E4")

    def test_quoted_fields_not_scanned_but_personal_data_is(self):
        orig = "L'ente è conforme e deve rispondere entro 30 giorni ai sensi dell'art. 2."
        self.chk("editor", [self.ed(orig, "L'ente è conforme e deve rispondere entro 30 giorni, ai sensi dell'art. 2.")])
        self.chk("editor", [self.ed(orig + " Scrivere a ufficio@esempio.it", orig)], ok=False, frag="dato personale")

    def test_allowed_status_blocks_missing_text(self):
        row = self.ed("Testo.", "Testo.")
        row["testo_originale"] = D("Testo riferito.")
        self.chk("editor", [row], ok=False, frag="E1")
        row["testo_originale"] = M("Testo non incollato.")
        row["testo_proposto"] = NA("Nessun testo da rivedere.")
        self.chk("editor", [row], outcome="BLOCCATO_DA_DATI", reason="Il testo da rivedere non è stato incollato.",
                 questions=[q("R1/testo_originale")])

    def rem(self, **over):
        data = {"gap_id": V("G1"), "azione": P("Acquisire il verbale."), "categoria": P("acquisizione_evidenze"),
                "costo": NA("Costo non indicato e non proposto."), "scadenza": D("Entro 3 mesi dall'approvazione.")}
        data.update(over)
        return data

    def test_value_only_with_status(self):
        self.chk("remediation", [self.rem()])
        self.chk("remediation", [self.rem(costo=D("5.000 euro"))])
        self.chk("remediation", [self.rem(costo=entry("5.000 euro", "DECISIONE_APPROVATA", "Approvato.", [dict(UNSEEN, ref="Delibera del 2026-11-03")]))])
        for e in (P("5.000 euro"), entry("5.000 euro", "IPOTESI", "Stima."), entry("5.000 euro", "DA_CONFERMARE", "Da confermare.")):
            with self.subTest(e["status"]):
                self.chk("remediation", [self.rem(costo=e)], ok=False, frag="M1")

    def test_implies_on_status_and_value(self):
        self.chk("remediation", [self.rem(gap_id=D("G1"))], outcome="PARZIALE", reason="Lacuna solo dichiarata dall'utente.")
        self.chk("remediation", [self.rem(gap_id=D("G1"), categoria=P("intervento"))], ok=False, frag="M3",
                 outcome="PARZIALE", reason="Lacuna solo dichiarata dall'utente.")
        self.chk("remediation", [self.rem(gap_id=P("G1"))], ok=False, frag="M2")

    def rep(self, **over):
        data = {"perimetro": D("Ricognizione documentale delle politiche."), "sezioni": P("Sintesi, evidenze, limiti."),
                "evidenze": V("Politica esaminata.")}
        data.update(over)
        return data

    def test_forbidden_text_with_unless(self):
        self.chk("report", [self.rep()])
        self.chk("report", [self.rep(sezioni=P("Esito dell'audit."))], ok=False, frag="P1")
        self.chk("report", [self.rep(perimetro=V("Rapporto di audit tecnico eseguito dal fornitore."), sezioni=P("Esito dell'audit."))])

    def test_implies_on_sources_and_examined(self):
        layout = entry("Impaginazione verificata.", "VERIFICATO", None, [SRC])
        self.chk("report", [self.rep(sezioni=layout)], ok=False, frag="P2")
        layout = entry("Impaginazione verificata.", "VERIFICATO", None, [dict(SRC, ref="File PDF del rapporto, versione del 2026-10-01")])
        self.chk("report", [self.rep(sezioni=layout)])

    def test_has_value_and_value_not_matches(self):
        self.chk("report", [self.rep(perimetro=D("Perimetro inventato dall'assistente."))], ok=False, frag="P3")


class CliTests(unittest.TestCase):
    def run_cli(self, *args):
        return subprocess.run([sys.executable, "-I", str(SCRIPT), *args], capture_output=True, text=True)

    def test_cli(self):
        r = self.run_cli(SKILL, str(REFS / "example.json"))
        self.assertEqual((r.returncode, r.stdout.strip()), (0, "PASS"))
        r = self.run_cli("--contract")
        self.assertEqual(r.returncode, 0, r.stdout)
        with tempfile.TemporaryDirectory() as d:
            p = pathlib.Path(d) / "s.json"
            bad = copy.deepcopy(PARTIAL)
            bad["outcome"] = "COMPLETO"
            p.write_text(json.dumps(bad), encoding="utf-8")
            r = self.run_cli(SKILL, str(p))
            self.assertEqual(r.returncode, 1)
            self.assertIn("FAIL", r.stdout)
            p.write_text("{", encoding="utf-8")
            self.assertEqual(self.run_cli(SKILL, str(p)).returncode, 2)
        self.assertEqual(self.run_cli("altra-skill", str(REFS / "example.json")).returncode, 2)
        self.assertEqual(self.run_cli(SKILL).returncode, 2)


if __name__ == "__main__":
    unittest.main()
