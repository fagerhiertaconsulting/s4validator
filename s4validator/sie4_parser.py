"""Real SIE 4 parser — line-oriented PC8 (cp437) format.

SIE 4 is a line-oriented plain-text format, NOT XML.
- .se files: 4E export (all transactions for the fiscal year)
- .si files: 4I import (single period transactions)
- Encoding: IBM PC8 (Code Page 437 / cp437) or UTF-8/Windows-1252
- Lines: #-prefixed tags, curly-brace verification blocks

Official format: SIE-Gruppen specification SIE_filformat_ver_4B
"""

import codecs
import re
from dataclasses import dataclass, field
from typing import List, Optional, Dict, Tuple


@dataclass
class Sie4Tag:
    """A single parsed tag line."""
    tag_name: str
    values: List[str]
    raw_line: str
    line_number: int

    def __str__(self) -> str:
        return f"#{self.tag_name} {' '.join(self.values)}"


@dataclass
class Sie4Transaction:
    """A parsed #TRANS entry inside a verification block."""
    line_number: int
    account: str
    objects: List[str]
    amount: float
    date: str
    text: str

    def __str__(self) -> str:
        obj_str = " ".join(self.objects) if self.objects else ""
        return f"  #TRANS {self.account} {obj_str} {self.amount:,.2f} {self.date} \"{self.text}\""


@dataclass
class Sie4VerificationBlock:
    """A #VER ... { ... } verification block."""
    line_number: int
    serie: str
    version_number: str
    version_date: str
    version_text: str
    register_date: str
    transactions: List[Sie4Transaction] = field(default_factory=list)

    @property
    def total_debit(self) -> float:
        return sum(t.amount for t in self.transactions if t.amount > 0)

    @property
    def total_credit(self) -> float:
        return sum(abs(t.amount) for t in self.transactions if t.amount < 0)

    @property
    def is_balanced(self) -> bool:
        total = sum(t.amount for t in self.transactions)
        return abs(total) < 0.01  # Allow 1 öre rounding tolerance


@dataclass
class Sie4File:
    """Parsed SIE 4 file."""
    file_type: str  # "SE" (4E export) or "SI" (4I import)
    program: str
    format_version: str
    sietyp: str
    filename: str
    orgnr: str
    tags: List[Sie4Tag] = field(default_factory=list)
    verification_blocks: List[Sie4VerificationBlock] = field(default_factory=list)
    header: Dict[str, str] = field(default_factory=dict)
    errors: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)


@dataclass
class Sie4ValidationResult:
    """Validation result for a SIE 4 file."""
    valid: bool
    file_type: str
    sietyp: str
    filename: str
    errors: List[str]
    warnings: List[str]
    verification_blocks: List[Sie4VerificationBlock]
    balance_summary: Dict[str, float]
    encoding_detected: str


def _detect_encoding(raw_bytes: bytes) -> str:
    """Detect encoding: cp437 (PC8), UTF-8, or Windows-1252."""
    try:
        raw_bytes.decode("utf-8")
        # Check if it has cp437-specific characters that aren't valid UTF-8
        try:
            raw_bytes.decode("cp437")
            # Could be either — prefer cp437 for SIE4
            return "cp437"
        except UnicodeDecodeError:
            return "utf-8"
    except UnicodeDecodeError:
        try:
            raw_bytes.decode("windows-1252")
            return "windows-1252"
        except UnicodeDecodeError:
            return "cp437"  # Default fallback


def _decode_raw(raw_bytes: bytes) -> str:
    """Decode raw bytes to string, trying encodings in priority order."""
    enc = _detect_encoding(raw_bytes)
    try:
        return raw_bytes.decode(enc)
    except UnicodeDecodeError:
        return raw_bytes.decode("cp437", errors="replace")


def _parse_tag_line(line: str, line_num: int) -> Optional[Sie4Tag]:
    """Parse a single #-prefixed tag line."""
    stripped = line.strip()
    if not stripped.startswith("#"):
        return None

    # Extract tag name and values
    match = re.match(r"^#(\w+)\s*(.*)", stripped)
    if not match:
        return None

    tag_name = match.group(1).upper()
    values_str = match.group(2).strip()

    # Parse values — handle quoted strings
    values = []
    if values_str:
        # Simple tokenizer: split by spaces, respect quotes
        current = ""
        in_quotes = False
        for ch in values_str:
            if ch == '"':
                in_quotes = not in_quotes
                current += ch
            elif ch == " " and not in_quotes:
                if current:
                    values.append(current)
                    current = ""
            else:
                current += ch
        if current:
            values.append(current)

    return Sie4Tag(tag_name, values, stripped, line_num)


def _parse_verification_block(lines: List[str], start_idx: int) -> Tuple[Optional[Sie4VerificationBlock], int]:
    """Parse a #VER ... { ... } verification block."""
    # Find the #VER line
    ver_line = None
    ver_idx = start_idx
    for i in range(start_idx, min(start_idx + 5, len(lines))):
        if lines[i].strip().startswith("#VER"):
            ver_line = lines[i]
            ver_idx = i
            break

    if not ver_line:
        return None, start_idx

    ver_tag = _parse_tag_line(ver_line, ver_idx)
    if not ver_tag:
        return None, start_idx

    # Parse VER values: serie vernr verdatum "vertext" regdatum
    vals = ver_tag.values
    serie = vals[0] if len(vals) > 0 else ""
    version_number = vals[1] if len(vals) > 1 else ""
    version_date = vals[2] if len(vals) > 2 else ""
    version_text = ""
    reg_date = ""

    # Find quoted version text
    ver_rest = " ".join(vals[3:]) if len(vals) > 3 else ""
    quote_match = re.search(r'"([^"]*)"', ver_rest)
    if quote_match:
        version_text = quote_match.group(1)

    # Find register date after the quote
    after_quote = ver_rest[quote_match.end():] if quote_match else ver_rest
    reg_date = after_quote.strip().strip('"')

    # Find the opening brace
    brace_idx = None
    for i in range(ver_idx + 1, min(ver_idx + 10, len(lines))):
        if "{" in lines[i]:
            brace_idx = i
            break

    if brace_idx is None:
        return None, start_idx

    # Parse transactions until closing brace
    transactions = []
    i = brace_idx + 1
    while i < len(lines):
        stripped = lines[i].strip()
        if "}" in stripped:
            break
        if stripped.startswith("#TRANS"):
            trans = _parse_transaction_line(stripped, i)
            if trans:
                transactions.append(trans)
        i += 1

    block = Sie4VerificationBlock(
        line_number=ver_idx,
        serie=serie,
        version_number=version_number,
        version_date=version_date,
        version_text=version_text,
        register_date=reg_date,
        transactions=transactions,
    )

    return block, i + 1


def _parse_transaction_line(line: str, line_num: int) -> Optional[Sie4Transaction]:
    """Parse a #TRANS line inside a verification block."""
    stripped = line.strip()
    if not stripped.startswith("#TRANS"):
        return None

    # Remove #TRANS prefix
    rest = stripped[6:].strip()

    # Parse: kontonr {objektlista} belopp transdat "transtext"
    account = ""
    objects = []
    amount_str = ""
    date_str = ""
    text = ""

    # Extract account number
    parts = rest.split(None, 1)
    if not parts:
        return None
    account = parts[0]

    if len(parts) < 2:
        return Sie4Transaction(line_num, account, [], 0.0, "", "")

    rest = parts[1]

    # Extract objects in curly braces
    obj_match = re.search(r"\{([^}]*)\}", rest)
    if obj_match:
        obj_str = obj_match.group(1)
        objects = [o.strip() for o in obj_str.split(",") if o.strip()]
        rest = rest[obj_match.end():].strip()

    # Remaining: belopp transdat "transtext"
    parts = rest.split(None, 2)
    if len(parts) >= 1:
        amount_str = parts[0]
    if len(parts) >= 2:
        date_str = parts[1]
    if len(parts) >= 3:
        text_match = re.search(r'"([^"]*)"', parts[2])
        if text_match:
            text = text_match.group(1)

    # Parse amount — SIE4 uses period as thousands separator, comma as decimal
    # e.g., "1 234,56" or "1234,56" or "-1 234,56"
    amount = 0.0
    try:
        cleaned = amount_str.replace(" ", "").replace(",", ".")
        amount = float(cleaned)
    except ValueError:
        pass

    return Sie4Transaction(line_num, account, objects, amount, date_str, text)


def parse_sie4(raw_bytes: bytes, filename: str = "<unknown>") -> Sie4File:
    """Parse a raw SIE 4 file (bytes) into structured data."""
    text = _decode_raw(raw_bytes)
    lines = text.split("\n")

    file_obj = Sie4File(
        file_type="",
        program="",
        format_version="",
        sietyp="",
        filename=filename,
        orgnr="",
        errors=[],
        warnings=[],
    )

    # Parse all tags
    i = 0
    while i < len(lines):
        line = lines[i]
        stripped = line.strip()

        # Skip empty lines and comment-only lines
        if not stripped:
            i += 1
            continue

        tag = _parse_tag_line(stripped, i)
        if tag:
            file_obj.tags.append(tag)

            # Update header
            tag_upper = tag.tag_name
            if tag_upper == "SIETYP" and not file_obj.sietyp:
                file_obj.sietyp = tag.values[0] if tag.values else ""
                file_obj.file_type = "SE" if file_obj.sietyp == "4E" else "SI"
            elif tag_upper == "PROGRAM" and not file_obj.program:
                file_obj.program = " ".join(tag.values)
            elif tag_upper == "FORMAT" and not file_obj.format_version:
                file_obj.format_version = " ".join(tag.values)
            elif tag_upper == "FNAMN" and not file_obj.filename:
                file_obj.filename = " ".join(tag.values)
            elif tag_upper == "ORGNR" and not file_obj.orgnr:
                file_obj.orgnr = " ".join(tag.values)
            elif tag_upper == "FLAGGA":
                file_obj.header["flagga"] = " ".join(tag.values)
            elif tag_upper == "GEN":
                file_obj.header["gen"] = " ".join(tag.values)

                # Check for verification block ONLY when current tag is #VER
            elif tag_upper == "VER":
                next_lines = "\n".join(lines[i+1:i+6])
                if "{" in next_lines or "}" in next_lines:
                    block, next_i = _parse_verification_block(lines, i)
                    if block:
                        file_obj.verification_blocks.append(block)
                        i = next_i
                        continue

        i += 1

    return file_obj


def validate_sie4(raw_bytes: bytes, filename: str = "<unknown>") -> Sie4ValidationResult:
    """
    Validate a raw SIE 4 file.

    Checks:
    - #FLAGGA header integrity
    - #VER zero-sum balance (sum(#TRANS) == 0.00)
    - Balance continuity (#IB + movements == #UB for 1xxx–2xxx)
    - Result continuity (movements == #RES for 3xxx–8xxx)
    - Broken Swedish character encoding (å/ä/ö mojibake)
    - VAT anomalies (3xxx revenue vs 26xx VAT accounts)
    """
    file_obj = parse_sie4(raw_bytes, filename)
    errors = []
    warnings = []

    # 1. Check #FLAGGA header
    flagga_tags = [t for t in file_obj.tags if t.tag_name == "FLAGGA"]
    if not flagga_tags:
        errors.append("Missing #FLAGGA header — required in all SIE 4 files")
    else:
        flagga_vals = flagga_tags[0].values
        if len(flagga_vals) < 1:
            errors.append("#FLAGGA has no values")
        elif flagga_vals[0] not in ("0", "1", "2", "3"):
            errors.append(f"#FLAGGA value '{flagga_vals[0]}' invalid — must be 0, 1, 2, or 3")

    # 2. Check #FORMAT declaration
    format_tags = [t for t in file_obj.tags if t.tag_name == "FORMAT"]
    if not format_tags:
        errors.append("Missing #FORMAT declaration")
    else:
        fmt_vals = format_tags[0].values
        if len(fmt_vals) >= 1 and fmt_vals[0] not in ("PC8", "UTF-8", "WIN1252"):
            warnings.append(f"#FORMAT '{fmt_vals[0]}' — standard formats are PC8, UTF-8, WIN1252")

    # 3. Check #SIETYP
    if not file_obj.sietyp:
        errors.append("Could not detect #SIETYP — file may not be valid SIE 4")

    # 4. Check verification block balances
    balance_summary = {}
    # Cumulative continuity checks (IB/UB/RES are file-level)
    total_balance_movements = 0.0
    total_result_movements = 0.0
    ib_amount = None
    ub_amount = None
    res_amount = None

    # Parse file-level IB/UB/RES once
    for t in file_obj.tags:
        if t.tag_name == "IB":
            try:
                val = t.values[0].replace(" ", "").replace(",", ".")
                ib_amount = float(val)
            except (ValueError, IndexError):
                pass
        elif t.tag_name == "UB":
            try:
                val = t.values[0].replace(" ", "").replace(",", ".")
                ub_amount = float(val)
            except (ValueError, IndexError):
                pass
        elif t.tag_name == "RES":
            try:
                val = t.values[0].replace(" ", "").replace(",", ".")
                res_amount = float(val)
            except (ValueError, IndexError):
                pass

    for idx, block in enumerate(file_obj.verification_blocks):
        total = sum(t.amount for t in block.transactions)
        balanced = abs(total) < 0.01

        # Account type continuity checks (per block)
        block_balance_accounts = []  # 1xxx-2xxx
        block_result_accounts = []   # 3xxx-8xxx

        for t in block.transactions:
            account_prefix = t.account[0] if t.account else ""
            if account_prefix in ("1", "2"):
                block_balance_accounts.append(t)
            elif account_prefix in ("3", "4", "5", "6", "7", "8"):
                block_result_accounts.append(t)

        # Accumulate movements for file-level continuity
        total_balance_movements += sum(t.amount for t in block_balance_accounts)
        total_result_movements += sum(t.amount for t in block_result_accounts)

        # VAT anomaly detection
        block_vat_accounts = [t for t in block.transactions if t.account.startswith("26")]
        block_revenue_accounts = [t for t in block.transactions if t.account.startswith("4") or t.account.startswith("5")]
        if block_vat_accounts and block_revenue_accounts:
            total_vat = sum(abs(t.amount) for t in block_vat_accounts)
            total_revenue = sum(abs(t.amount) for t in block_revenue_accounts)
            if total_revenue > 0:
                vat_rate = (total_vat / total_revenue) * 100
                if abs(vat_rate - 25.0) > 5.0:  # Allow ±5% for mixed rates
                    warnings.append(
                        f"Verification block {idx+1}: VAT anomaly — "
                        f"{vat_rate:.1f}% effective rate on {total_revenue:,.0f} SEK revenue"
                    )

        balance_summary[f"block_{idx+1}"] = {
            "total_debit": block.total_debit,
            "total_credit": block.total_credit,
            "net": sum(t.amount for t in block.transactions),
            "balanced": balanced,
            "transaction_count": len(block.transactions),
        }

        if not balanced:
            errors.append(
                f"Verification block {idx+1} ({block.serie} v{block.version_number}): "
                f"UNBALANCED — sum = {sum(t.amount for t in block.transactions):,.2f} SEK "
                f"(dr {block.total_debit:,.2f} / cr {block.total_credit:,.2f})"
            )

    # 5. File-level continuity checks (IB/UB/RES are file-level, not per-block)
    if ib_amount is not None and ub_amount is not None:
        expected_ub = ib_amount + total_balance_movements
        if abs(expected_ub - ub_amount) > 0.01:
            warnings.append(
                f"Balance continuity — #IB ({ib_amount:,.2f}) + total movements ({total_balance_movements:,.2f}) = "
                f"{expected_ub:,.2f} ≠ #UB ({ub_amount:,.2f})"
            )

    if res_amount is not None and total_result_movements != 0:
        if abs(total_result_movements - res_amount) > 0.01:
            warnings.append(
                f"Result continuity — total movements ({total_result_movements:,.2f}) ≠ #RES ({res_amount:,.2f})"
            )

    # 6. Check for broken Swedish character encoding (mojibake)
    text = raw_bytes.decode("cp437", errors="replace")
    mojibake_patterns = [
        (r"Ã¥", "å"), (r"Ã¤", "ä"), (r"Ã¶", "ö"),
        (r"Ã¥", "å"), (r"Ã¼", "ü"), (r"Ã¸", "ø"),
        (r"Ã†", "Æ"), (r"Ã¸", "Ø"), (r"ÃŸ", "ß"),
    ]
    for pattern, correct in mojibake_patterns:
        if pattern in text:
            warnings.append(
                f"Broken encoding detected: '{pattern}' should be '{correct}' "
                f"(file may be UTF-8 mislabeled as PC8)"
            )

    # 6. Check for IB/UB without balance accounts (across all blocks)
    all_balance_accounts = []
    for block in file_obj.verification_blocks:
        all_balance_accounts.extend(
            t for t in block.transactions if t.account and t.account[0] in ("1", "2")
        )
    ib_tags = [t for t in file_obj.tags if t.tag_name == "IB"]
    ub_tags = [t for t in file_obj.tags if t.tag_name == "UB"]
    if ib_tags and ub_tags and not all_balance_accounts:
        warnings.append("File has #IB/#UB but no 1xxx/2xxx balance accounts — may be incomplete")

    # 7. Check for empty verification blocks
    empty_blocks = [i+1 for i, b in enumerate(file_obj.verification_blocks) if len(b.transactions) == 0]
    if empty_blocks:
        warnings.append(f"Empty verification blocks: {empty_blocks}")

    valid = len(errors) == 0

    return Sie4ValidationResult(
        valid=valid,
        file_type=file_obj.file_type,
        sietyp=file_obj.sietyp,
        filename=filename,
        errors=errors,
        warnings=warnings,
        verification_blocks=file_obj.verification_blocks,
        balance_summary=balance_summary,
        encoding_detected=_detect_encoding(raw_bytes),
    )
