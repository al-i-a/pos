# POS v2 — New Foundation (Migration Phase 3)

This is the new PySide6 + SQLite architecture described in the migration
spec. **This is a foundation, not a feature-complete replacement yet** —
per the spec's own instructions ("do NOT rewrite everything at once"),
this phase proves the architecture works end-to-end before porting every
screen from the working Tkinter version.

## What's built and tested in this phase

- **Project structure** — `app/ui`, `app/services`, `app/repositories`,
  `app/models`, `app/database`, `app/utilities`, matching the spec's
  layout.
- **Config layer** (`app/utilities/config.py`) — resolves a writable
  data directory (`%APPDATA%\MyCompany\POS` on Windows) separately from
  the install directory, so it works even when installed under
  `C:\Program Files\`. Also correctly detects a PyInstaller-frozen exe
  vs. running as a script.
- **Logging** (`app/utilities/logging_setup.py`) — rotating log file in
  the user data dir, plus a global exception hook so nothing shows a
  raw Python traceback to the end user (`app/utilities/errors.py`
  renders a friendly dialog instead).
- **Database layer** (`app/database/`) — connection management with a
  `transaction()` context manager for atomic commit/rollback, and a
  versioned migration runner that **backs up the database before every
  migration** and tracks schema version in a `schema_version` table.
- **Full schema (v1 + v2)** — products, categories, suppliers,
  customers, **stock_batches** (FIFO inventory), purchases, sales,
  sale_items, **sale_item_batches** (FIFO audit trail — records exactly
  which batches a sale drew from), payments, **expenses** (with
  title/payment method/notes added in migration 2), users, settings.

### The FIFO sales engine (feature-upgrade spec), fully tested

- **`InventoryRepository.consume_fifo`** — consumes oldest batch first;
  a new purchase always creates a **new** batch and never touches an
  older batch's cost or sale price.
- **`SalesService.complete_sale`** — the core checkout transaction:
  validates stock across the *whole* cart before consuming anything (so
  a shortfall on line 3 can't leave lines 1–2 half-consumed), consumes
  FIFO per line, and computes revenue two ways depending on whether the
  shopkeeper overrode the price:
  - **No override**: revenue follows each *consumed batch's own*
    default sale price (so an 8-unit sale spanning two batches can
    correctly total Rs.128, not one flat price × 8).
  - **Cart override**: one flat price applies to the whole line,
    regardless of which batches were drawn from — and it is **never**
    written back to the product or any batch, so remaining inventory
    keeps its original price.
  - The whole operation (stock consumption + sale + line items + batch
    audit trail + payment) is one atomic transaction.
- **`PurchaseService.receive_stock`** — records a new purchase as a new
  batch.
- **`ExpenseService` / `DashboardService`** — business expenses (rent,
  utilities, etc.) with validation, and a financial summary (revenue,
  cost of goods sold, gross profit, total expenses, net profit) by
  today/week/month/all-time.

**Verified against the feature spec's own worked examples and tests, exactly:**
- Test A (FIFO): sell 3 of 10 @ cost 10/sale 15, buy 10 more @ cost
  15/sale 23, sell 8 → consumes 7 from the old batch + 1 from the new
  one, **COGS = Rs.85, revenue = Rs.128, gross profit = Rs.43** — all
  match the spec's own numbers exactly.
- Test B (cart override): sell 3 @ overridden price 20 → revenue = 60;
  remaining 7 units' batch keeps sale price 23; the product's default
  price is untouched.
- Test G (expenses): a Rs.50,000 rent expense leaves gross profit
  unchanged and reduces net profit by exactly Rs.50,000.
- Oversell is blocked with a clear message, same as the working Tkinter
  version.

- **One UI vertical slice, fully wired**: `ProductsView` (UI) →
  `ProductService` (business rules/validation) → `ProductRepository`
  (SQL) → SQLite. This proves the layering pattern the rest of the app
  will follow.
- **Main window shell** — sidebar navigation (Dashboard / Sell /
  Products / Sales History) matching the original app's layout;
  Products is real, the other three are placeholders pending migration.

## Tested

- All files import and parse cleanly.
- Migrations run and create all 14 tables + schema_version.
- Service → Repository → DB chain verified: created a product, added
  two stock batches (20 units @ 5.00, 30 units @ 6.00), confirmed stock
  = 50 and weighted average cost = 5.60 — matching the FIFO batch math
  from the working Tkinter version.
- Validation errors correctly rejected at the service layer (e.g. empty
  product name).
- Qt window launches, all four sidebar pages switch correctly, Products
  page renders live data from the database.

## Feature-upgrade spec: all sections implemented and tested

- **Sell/checkout screen** (`app/ui/views/sell_view.py`) — barcode
  scan-to-add (Enter key), catalog search, cart with continuous +/-
  quantity, price override by editing the cart's Price cell, discount/tax
  hidden behind a checkbox by default (spec section 7), Complete Sale →
  receipt dialog.
- **Continuous quantity fix (section 8)** — verified: pressing + five
  times on a selected cart row takes qty 1→6 without needing to reselect
  the row (`self.selected_row` is tracked independently and restored
  after every table rebuild).
- **Receipt popup fix (section 17)** — `ReceiptDialog` is always shown
  with `.exec()` (modal), so a second one physically cannot open while
  one is up; Print & Close prints then closes immediately. Verified
  `isModal() == True`.
- **Barcode label generation** (`app/ui/views/barcode_view.py` +
  `app/services/barcode_service.py`) — pick a product, choose a copy
  count, generates a printable Code128 label sheet PDF (all copies share
  the same barcode, per spec section 10).
- **Dashboard** (`app/ui/views/dashboard_view.py`) — revenue, cost of
  goods sold, gross profit, total expenses, net profit, by
  today/week/month/all-time, wired to the tested `DashboardService`.
- **Sales History** (`app/ui/views/history_view.py`) — lists past sales,
  double-click reprints/exports the exact historical receipt (never
  recalculated from current prices - spec section 18).
- **Expenses** (`app/ui/views/expenses_view.py`) — category/title/
  amount/date/payment method/notes, feeds straight into the Dashboard's
  net profit.
- **Packaging** — `pos.spec` (PyInstaller, onedir), `build_exe.bat`,
  `pos_installer.iss` (Inno Setup) + `build_installer.bat` → a single
  `POS_Setup.exe` with Desktop/Start Menu shortcuts and an uninstaller.
  Business data lives in `%APPDATA%`, not the install folder, so
  install/uninstall/upgrade never touches it.

**Verified end-to-end through the actual UI (not just services):**
- Cart: add product, press + five times without reselecting → qty 6
  (Test C, exact).
- Cart: edit Price cell to override → charged price changes for this
  sale only; product/batch prices unchanged after checkout (Test B).
- Scan/add the same product twice → one cart line, qty increments, not
  a duplicate line (Test D pattern).
- Scan two different products → two independent cart lines (Test D).
- Complete Sale → `ReceiptDialog.exec()` fires, modal, cart clears,
  stock decrements correctly.
- Add a Rs.50,000 expense → Dashboard's total_expenses and net_profit
  update correctly, gross_profit unaffected (Test G).
- Barcode view generates a real, valid label-sheet PDF; rejects
  products with no barcode set.
- `pos.spec` builds successfully end-to-end (PyInstaller onedir); the
  frozen binary launches, initializes logging, runs migrations, and
  opens the database at the correct location with no import errors.

## What's still manual / not automated

- **Products screen** is still the simple read-only slice from Phase 3
  (search + table). Add/edit/delete/restock forms for Products weren't
  in this round's request - say the word and I'll build that CRUD UI
  next (mirroring the Tkinter version's Products tab).
- **Machine-lock licensing, SQLCipher password, configurable data
  drive** — discussed but explicitly deferred; not built yet.
- The Inno Setup step (`build_installer.bat`) needs Inno Setup
  installed on the Windows build machine (free download, one-time) —
  it isn't bundled since it's a build-time tool, not a runtime one.

## Running this during development

```
pip install -r requirements.txt
python main.py
```

Requires Python 3.10+ (uses `X | None` type hints in a couple of
places). Needs internet only for the one-time `pip install`.

## Data location while developing

- Windows: `%APPDATA%\MyCompany\POS\pos.db`
- macOS/Linux (dev only): `~/Library/Application Support/POS/` or
  `~/.local/share/POS/`

Logs and backups live alongside the database in `logs/` and `backups/`
subfolders of that same directory.
