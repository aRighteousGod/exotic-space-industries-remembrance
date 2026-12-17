# Advanced roboport acceptance

Run the native suite from the repository root.

```powershell
./scripts/invoke-esir-dev.ps1 -Task qc-quick -Suite advanced-roboport -PlanOnly
./scripts/invoke-esir-dev.ps1 -Task qc-quick -Suite advanced-roboport
./scripts/invoke-esir-dev.ps1 -Task qc-targeted -Suite advanced-roboport -Strict
```

The candidate places all seven prototypes, round-trips a blueprint book, checks the 49 settings-paste combinations and exercises native robot jobs on isolated networks. The player case dispatches GUI events against real elements. Reload reads the saved port identities and blueprint book.

For graphical and multiplayer coverage, run `python -B scripts/qc/advanced-roboport/review.py --peers 2`. The review creates a Freight-only seed, loads the current implementation on a private loopback server, opens one port for two players, and captures the gallery by day and night. It sends mouse and keyboard messages to an isolated client. Add `--desktop-input` to allow the client to briefly take focus if background input fails. That path checks the native hover target before clicking and restores the previous foreground window and pointer.

The GUI driver uses private settings, an F8 binding, and test usernames. Receipts are written only after observing the native paste event and resulting mode. Captures and host/peer receipts are in the managed run's evidence directory.
