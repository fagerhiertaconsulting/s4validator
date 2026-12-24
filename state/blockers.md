# Blockers

## Pending
1. **Stripe Payment Link** — Manuell konfiguration krävs.
   - Ingen `STRIPE_API_KEY` tillgänglig i miljön.
   - Steg: Stripe Dashboard → Products → Create product (149 SEK) → Payment Link → Uppdatera `docs/index.html`.
   - Produkt: "s4validator Pro — XLSX-export + PC8-reparation"
   - Pris: 149 SEK engångsbelopp

## Resolved
- ✅ `GITHUB_TOKEN` — GitHub CLI autentiserad som `fagerhiertaconsulting`
- ✅ GitHub-repo skapat och pushat
- ✅ GitHub Pages aktiverad på `master`-branchen
- ✅ `.nojekyll` tillagd för att inaktivera Jekyll
- ✅ Root `index.html` redirect till `docs/index.html`
- ✅ SIE 4-planetextparser (cp437) med korrekt VER-detektion
- ✅ 100% klientbaserad HTML/JS-validering (ingen server)
- ✅ SEO-metadatamålning ("konvertera SIE4 till Excel", "laga trasig SIE-fil åäö PC8", "kontrollera SIE4-fil")
