# s4validator — SIE4 XML File Validator

CLI tool that validates SIE4 (Swedish accounting standard) XML files against the official schema. Reports errors with line/column numbers and detects SIE4 version automatically.

## Installation

```bash
pip install s4validator
```

Or install from source:

```bash
git clone https://github.com/<user>/s4validator
cd s4validator
pip install -e .
```

## Usage

### Validate a SIE4 file

```bash
s4validator path/to/file.sie4
```

Exit codes:
- `0` — File is valid SIE4
- `1` — File has validation errors
- `2` — Warnings only (with `--strict`)

### JSON output

```bash
s4validator file.sie4 --json
```

```json
{
  "valid": true,
  "file": "file.sie4",
  "sie4_version": "3.0",
  "message_type": "GeneralJournalEntry",
  "errors": [],
  "warnings": []
}
```

### Schema version

```bash
s4validator file.sie4 --schema sie4-3
```

## What is SIE4?

SIE4 (Swedish Accounting Standard 4) is the standard XML format for electronic exchange of accounting data in Sweden. It's used for:

- Electronic invoicing between businesses
- Data transfer between accounting software and auditors
- Compliance reporting to Skatteverket (Swedish Tax Agency)
- Integration with cloud accounting platforms (e.g., Fortnox, Visma)

## Validation Features

- **XML schema validation** — Checks against SIE4 DTD/XSD patterns
- **SIE4 version detection** — Auto-detects SIE4 2.x, 3.x from namespace
- **Message type detection** — Identifies GeneralJournalEntry, CashJournalEntry, AccountBalance, etc.
- **Structural checks** — Validates required elements (dates, accounts, amounts)
- **Line/column error reporting** — Precise error locations for debugging

## Pro Features (Stripe Payment Link)

The free version validates single files. Pro features include:

- **Batch validation** — Validate entire directories
- **PDF reports** — Generate formatted validation reports
- **Excel export** — Export validation results to CSV/XLSX
- **API access** — Programmatic validation via REST API

[**Upgrade to Pro**](https://buy.stripe.com/test-link-placeholder)

## Development

```bash
# Run tests
python -m pytest tests/ -v

# Lint
flake8 s4validator/

# Build
pip install build
python -m build
```

## License

MIT

## Contact

Questions or feature requests: open an issue on GitHub.
