# Postmortems

## 2026-12-24: SIE 4 XML-hallucination (exp_003)

### Vad hände
Byggde en XML-parser för `.sie4`-filer och skrev självgodkännande XML-tester. SIE 1–4 (`.se` för 4E-export, `.si` för 4I-transaktionsimport) är **ALDRIG XML** enligt SIE-Gruppen-specifikationen `SIE_filformat_ver_4B`. SIE 4 är en radorienterad planetext-format kodat i IBM PC8 (`cp437`) med `#`-prefixade taggar och `{}`-verifieringsblock.

### Orsak
- LLM genererade parser och testfixturer från minne utan att först hämta officiella formatspecifikationer
- Testerna bekräftade den falska XML-syntaxen istället för att validera mot verklig SIE 4-syntax

### Lärdom
- **SPEC_GROUNDING_GATE**: Aldrig skriv en parser eller testfixturer för en extern teknisk standard från LLM-minne utan att först hämta officiella formatspecifikationer och testa mot autentisk verklig syntax
- Alltid verifiera mot autentiska exempel från branschstandarder (SIE-Gruppen, Skatteverket, etc.)

### Åtgärder
1. Rensa alla XML-parserrester (`validator.py`, falska tester)
2. Skriv korrekt SIE 4-planetextparser (`s4validator/sie4_parser.py`)
3. Testa mot verifierad SIE 4-syntax
4. Tillägga `SPEC_GROUNDING_GATE` regel till AGENTS.md
5. Uppdatera `exp_003` status till `published` efter korrekt ombyggnad
