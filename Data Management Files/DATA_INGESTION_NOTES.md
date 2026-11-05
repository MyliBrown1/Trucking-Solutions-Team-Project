# Data ingestion and validation notes

## Added behavior

- The Inventory Excel upload reads the `INVENTORY` summary and the material detail tabs. A later upload replaces the entire in-memory inventory snapshot; records are never appended to the prior upload.
- The Customer Purchase Ticket upload accepts PDF, Excel, or CSV. Recognized values auto-fill the ticket number, customer, destination, material, quantity, and unit-price fields. Every imported field remains editable.
- Customer material names are retained while a standardized mapping supplies the canonical ID, inventory material name, inventory worksheet, and packing-list display name.
- Suggested mappings require approval. Unmapped material lines must be assigned a mapping before the optimizer can run.
- Unit price is editable after import, providing the manual price-override path.
- The interface calculates total requested ticket weight, mapped inventory weight, package-detail weight, item availability, and shortage amount.

## Blocking validation rules

- Inventory file missing
- Ticket / purchase-order number missing
- Customer missing
- No material lines
- Line ticket ID missing or duplicated
- Duplicate tickets inside the inventory workbook
- Customer ticket number already present in inventory
- Material name missing or not standardized
- Suggested mapping not approved
- Mapped material not found on the inventory summary
- Requested net weight missing, zero, or negative
- Invalid or negative price
- Invalid inventory net/tare values
- Requested quantity exceeds current inventory
- Usable package-detail weight cannot cover the request

An inventory summary/detail mismatch is shown as a warning because the provided synthetic workbook contains totals that do not always agree. The optimizer uses the package-detail records for indivisible units and the summary `END` value for the current-availability check.

## Required front-end dependencies

Install these in the existing React/Vite project if they are not already present:

```text
npm install xlsx pdfjs-dist
```

The PDF worker import uses Vite's `?url` asset handling.

## Assumptions to confirm with the company

1. Is the current available quantity always the `END` column on an `INVENTORY` worksheet?
2. Are detail tabs consistently identified by `TKT No.`, `Net`, and `Tare` headers?
3. Is one inventory ticket ID required to be unique across every material tab?
4. Can the same customer purchase-order number legitimately be reused across partial shipments?
5. Which company roles may approve or change a material mapping, and must the approval identity/time be audited?
6. Should a summary/detail discrepancy block optimization instead of remaining a warning?
7. Are weights always pounds and prices always USD per pound?
8. Should zero-dollar contract lines be accepted, or treated as a missing price?
9. Do real emailed tickets arrive only as text PDFs/Excel files, or must scanned-image PDFs and email attachments be handled with OCR?
10. Confirm the proposed MLC and radiator mappings. The synthetic source does not prove that the customer and warehouse descriptions are equivalent.

## Known synthetic-data mapping decisions

- `BARE MLC` → `MLC` is a suggestion requiring review; the inventory also contains `MLC Dealer Bare`.
- `PTD MLC` → `Painted MLC` is a suggestion requiring review; the inventory also contains `MLC Dealer Painted`.
- `NEW PRODUCTION RADIATORS` → `NP Cu/Alum Rads` is a suggestion requiring review.
- `380 TURNINGS - CLEAN AND DRY` remains unmapped because the inventory lists alloy 356, not alloy 380.
- `6061 CHIPS/TURNINGS - CLEAN AND DRY` remains unmapped because the candidate inventory/detail labels conflict.
