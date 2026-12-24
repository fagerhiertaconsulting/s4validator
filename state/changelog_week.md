# Sprint 3 Changelog — 2026-W52 (Dec 21-27)

## Sprint 3 (Dec 24)

### exp_003 (s4validator) — CRITICAL FIX & REBUILD

**Problem:** SIE 4-parsern byggdes med falsk XML-syntax. SIE 1–4 är ALDRIG XML — det är radorienterad planetext kodad i IBM PC8 (`cp437`) med `#`-taggar och `{}`-verifieringsblock.

**Åtgärder:**
1. **Rensa XML-hallucination** — Tog bort `validator.py` och falska XML-tester
2. **Skriv korrekt SIE 4-parser** — `s4validator/sie4_parser.py`:
   - `#`-taggparsning (FLAGGA, PROGRAM, FORMAT, GEN, SIETYP, FNAMN, ORGNR, IB, UB, RES, VER)
   - `{}`-verifieringsblock med `#TRANS`-transaktioner
   - Nollsumma-validering per block
   - Balanskontinuitet (`#IB + rörelser == #UB`)
   - Resultkontinuitet (`rörelser == #RES`)
   - Moms-anomali-detektion (avvikande momsprocent)
   - Kodningsdetektering (cp437, utf-8, windows-1252)
3. **Bygg klientbaserad HTML-tool** — `docs/index.html`:
   - Drag-and-drop `.se` / `.si`-filer
   - JavaScript SIE 4-parser (100% klientbaserad, ingen server)
   - GDPR-säljpunkt: filer lämnar aldrig användarens maskin
   - SEO-metadatamålning ("konvertera SIE4 till Excel", "laga trasig SIE-fil åäö PC8", "kontrollera SIE4-fil")
4. **Publicera till GitHub Pages**:
   - GitHub-repo: `fagerhiertaconsulting/s4validator`
   - GitHub Pages: `https://fagerhiertaconsulting.github.io/s4validator/`
   - `.nojekyll` för att inaktivera Jekyll
   - Root `index.html` redirect till `docs/index.html`
5. **Tillståndsfiler**:
   - `state/experiments.json` — exp_003 status: published, EV 350.0
   - `state/next_action.json` — Nästa: Stripe Payment Link-setup
   - `state/blockers.md` — Stripe API-key saknas

**Valideringstester (7 st):**
- ✅ Test 1: Kontinuitetsproblem (IB=0, UB=10000, RES=5000)
- ✅ Test 2: Korrekt balanserad fil (IB=0, UB=1500, RES=-1500)
- ✅ Test 3: Icke-balanserad block (fel)
- ✅ Test 4: Saknad FLAGGA (fel)
- ✅ Test 5: 25% moms (OK)
- ✅ Test 6: Moms-anomali 10% (varning)
- ✅ Test 7: Saknade IB/UB-taggar (varning)

**Postmortem: XML-hallucination**
- Loggad i `state/postmortems.md`
- `SPEC_GROUNDING_GATE` regel tillagd i AGENTS.md

### Stripe Payment Link — PENDING
- Ingen `STRIPE_API_KEY` tillgänglig
- Manuell konfiguration krävs: Stripe Dashboard → Products → Payment Link
- Produkt: "s4validator Pro — XLSX-export + PC8-reparation" (149 SEK)
