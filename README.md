# GIX 3D Printer Status Dashboard

A live status board for the lab's 16 Bambu Lab printers (4 X1 Carbon, 12 P2S), viewable by anyone from any device.

**Dashboard:** https://joshtvill.github.io/gix-3d-printer-dashboard/

For each printer it shows the status, when the current or last print started, time left, estimated finish time, errors, and when the printer last reported. Printers are grouped by bay.

File names are deliberately not shown or stored. To find your print, look for the printer you used and the time you started it.

## How it works

```
Printers (lab network)
   │  MQTT over TLS, port 8883: read-only status
   ▼
collector.py  (one always-on computer in the lab)
   │  HTTPS, every 30 seconds
   ▼
Supabase database (printers table)
   │  HTTPS, read-only public key
   ▼
docs/index.html on GitHub Pages  →  anyone's browser, refreshes every 30 seconds
```

- Each printer publishes its status over MQTT on the local network. The collector subscribes to all of them.
- The collector uploads one summary row per printer to Supabase every 30 seconds.
- The web page reads those rows and redraws the table every 30 seconds.
- Nothing on the internet connects into the lab. The collector only makes outbound connections.

## Files

| File | Purpose |
|---|---|
| `collector.py` | The program that runs the dashboard: reads all printers and uploads to Supabase |
| `read_all.py` | Diagnostic tool: reads all printers and prints their status to the terminal; uploads nothing |
| `printer.py` | `Printer` class: remembers each printer's latest data and turns it into a dashboard summary |
| `bambu.py` | Secure MQTT connection: checks each printer's certificate against Bambu's CA and its serial number |
| `certs/bambu_ca.pem` | Bambu Lab's public CA certificates, used to check printer certificates |
| `docs/index.html` | The public dashboard page, published by GitHub Pages |
| `schema.sql` | Creates the Supabase table, permissions, and update trigger |
| `config.example.json` | Template for `config.json` (printer list) |
| `database.example.json` | Template for `database.json` (Supabase keys) |
| `requirements.txt` | Python packages to install |
| `upload_test.py` | Sends one fake row to Supabase, to test the database connection |
| `read_one.py` | First prototype. **Skips certificate checks. Do not reuse it.** |

## Setup

### Requirements

- Python 3 (tested with 3.14)
- A computer on the same network as the printers that can reach each one on TCP port 8883
- A free [Supabase](https://supabase.com) project
- A GitHub repository with Pages enabled

### 1. Install packages

```powershell
python -m pip install -r requirements.txt
```

`paho-mqtt` is pinned to 2.2.0 because `bambu.py` overrides one of its internal methods. Test before upgrading it.

### 2. List the printers

Copy the template, then fill in each printer:

```powershell
Copy-Item config.example.json config.json
```

| Key | Where to find it |
|---|---|
| `name` | Printer screen: Settings → Device and Serial Number. Must be unique: it is the database key |
| `bay`, `position` | Whole numbers; the dashboard sorts and groups by these |
| `ip` | Printer screen: Settings → LAN Only page. Do **not** turn LAN Only mode on |
| `serial` | Printer screen: Settings → Device and Serial Number |
| `access_code` | Printer screen: Settings → LAN Only page. Do **not** turn LAN Only mode on |

Check every printer connects before going further:

```powershell
python read_all.py
```

### 3. Set up Supabase

1. Create a project.
2. Open **SQL Editor**, paste all of `schema.sql`, and run it once.
3. Copy the template and add the project URL and **secret** key from Project Settings → API Keys:

```powershell
Copy-Item database.example.json database.json
```

4. Test it: `python upload_test.py` should print the row back. Delete the test row in Table Editor afterward.

### 4. Set up the page

1. In `docs/index.html`, set `SUPABASE_URL` and `SUPABASE_KEY`. Use the **publishable** key, never the secret key.
2. Push to GitHub.
3. In the repository, go to Settings → Pages, choose **Deploy from a branch**, then `main` and `/docs`.

## Running

From the project folder:

```powershell
python collector.py
```

It prints one line per upload, for example `14:05:30 uploaded 16 printers`. Stop it with Ctrl+C.

Run scripts from the project folder, because `bambu.py` finds the certificate file by relative path.

## Status meanings

| Status | Color | Meaning |
|---|---|---|
| printing | Blue | Printing, or preparing to print |
| open | Green | Idle |
| finished | Green | Last print completed. Stays until the next print starts, even after the part is removed |
| stopped | Green | Last print was cancelled or failed, and the message was cleared on the printer. Stays until the next print starts |
| paused | Orange | Paused; someone should check it |
| error | Red | Last print failed. The Error column shows the code |
| offline | Gray | No data from this printer for 2 minutes |

If the page shows **"Collector last updated … ago"**, the collector has stopped and the whole table may be out of date.

## Columns

| Column | Meaning |
|---|---|
| Started | When the current or last print began. Recorded by the collector when it sees a print start; the printers don't report it |
| Time left | Printer's estimate, shown only while printing or paused |
| Done at | Estimated finish time, shown only while printing |
| Error | Printer error code, shown only for real failures |
| Last seen | When the collector last heard from the printer |

Times are shown in the viewer's time zone. Times on a different day include the date, for example `Dec 21, 3:30 PM`.

On phones, Time left and Last seen are hidden to save space.

## Security

| Secret | Where it lives | Never in Git |
|---|---|---|
| Printer access codes and serials | `config.json` on the collector computer | ✅ ignored |
| Supabase secret key (can write) | `database.json` on the collector computer | ✅ ignored |
| Printer IP and MAC list | `printer_inventory.csv` or a private lab document | ✅ ignored |
| Supabase publishable key | `docs/index.html` | Public by design: it can only read |

- **The public page can't change anything.** The database only lets the publishable key read; writes are refused.
- **The collector can't print or control printers.** The only message it sends asks for a status report.
- **Printer connections are checked.** `bambu.py` only accepts a certificate signed by Bambu Lab and issued to that printer's serial number, so another device can't pretend to be a printer.
- **File names are never collected.** The collector doesn't send them, and the database has no column for them, so nothing a user names a file can appear publicly.
- **Keep Developer Mode off** on the printers.
- If an access code leaks, regenerate it on the printer and update `config.json`.

## Troubleshooting

| Problem | Likely cause |
|---|---|
| `timed out` when connecting | Wrong IP, printer off, or not on the lab network. Printer IPs are not reserved and can change |
| `Hostname mismatch` | The serial number in `config.json` is wrong, or a different printer now has that IP |
| `Not authorized` | Wrong access code, or it was regenerated |
| Connects but always `offline` | Serial number typo in `config.json` |
| `JSONDecodeError` | Missing comma, quote, or bracket in `config.json` |
| `permission denied for table printers` | The grants in `schema.sql` weren't run |
| Upload fails with a column error | A field sent by the collector has no column in Supabase. Add columns before deploying code that sends them |
| Page says "Failed to load printer data" | Wrong URL or key in `docs/index.html`, or no internet connection |
| Page changes don't appear | Changes not pushed, or GitHub Pages is still deploying (check the Actions tab) |

### When a printer's IP changes

The printer shows `offline`. Look up the new IP on the printer's screen, update `config.json`, and restart `collector.py`.

## Changing the database

1. Run the change in Supabase's SQL Editor first, for example `alter table printers add column ...`.
2. Update `schema.sql` to match.
3. Then deploy collector or page changes that use the new column.

## Known limits

- The collector must be started by hand. Running it automatically on an always-on lab computer needs IT approval.
- **Start times are only known if the collector was running when the print started.** After the collector starts or restarts, printers show a blank Started until their next print. Start times are kept in the collector's memory only.
- Printer IPs are not reserved, so an IP change needs a manual `config.json` update.
- HMS maintenance notices, like calibration reminders, are not shown on the dashboard yet.
- Removing a printer from `config.json` leaves its row in Supabase. Delete it in Table Editor.
- Printer data was worked out from community documentation ([OpenBambuAPI](https://github.com/Doridian/OpenBambuAPI)) and testing in the lab, not an official Bambu API.
