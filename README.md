# ⚡ DevStats — CLI Developer Productivity & Time Tracker

DevStats is a smart developer productivity tool that passively tracks how much time you spend working inside different project folders. It detects git repositories automatically, monitors your commit streaks, warns you if you haven't committed to a project recently, and displays daily activity stats via a gorgeous terminal bar chart.

## 🌟 Key Features
- **Passive Tracking**: A shell hook logs active directories in the background. No manual logging needed.
- **Git Integration**: Automatically identifies git repositories, gets the age of the last commit, and flags stale repositories.
- **Real-Time Accumulation**: Correctly accounts for time spent in your current directory in real-time.
- **Smart Grouping**: Automatically resolves and groups subdirectories under their parent git repository root.
- **Streak & Streak Preservation**: Tracks your consecutive days of coding activity.
- **Visual Sparkline Dashboard**: Beautiful ANSI-colored CLI terminal dashboard with a horizontal daily activity bar chart.

---

## 📂 Folder Structure

```text
DevtoolProductivity/
├── devstats.py        # Main CLI Entrypoint (summary, setup, seed)
├── hook.sh            # Portable shell hook (sourced in .bashrc/.zshrc)
├── db.py              # SQLite helper functions & schema definition
├── tracker.py         # Directory change logging logic
├── stats.py           # Core statistics & time calculations
└── data/
    └── devstats.db    # Auto-created SQLite database file
```

---

## 🚀 Getting Started

### 1. Setup & Installation
Run the automatic setup command to integrate the DevStats hook into your `.bashrc` or `.zshrc`:
```bash
python3 devstats.py setup
```

After running the setup, **reload your shell configuration** to activate the tracker:
```bash
source ~/.bashrc   # Or source ~/.zshrc if using Zsh
```

### 2. Seeding Test Data (Optional)
If you want to immediately see what the stats look like with activity, you can seed the database with mock data from the last 7 days:
```bash
python3 devstats.py seed
```

### 3. Viewing the Dashboard
Just run the CLI without arguments or with the `summary` command:
```bash
python3 devstats.py summary
```

---

## 🛠️ How it Works

1. **The Shell Hook**: When you change directories or open a terminal, `hook.sh` overrides the shell `cd` builtin and asynchronously calls `tracker.py` in the background (using `&`). This ensures zero latency or lag in your shell prompt navigation.
2. **Database Logging**: `tracker.py` connects to the local SQLite database (`data/devstats.db`), detects if the target directory is part of a Git repository, grabs the relative time of the last commit (using `git log`), and logs the event.
3. **Idle Time Filtering**: In `stats.py`, when calculating elapsed time between consecutive folder changes, gaps of more than **1 hour** are filtered out. This prevents overnight or idle time from inflating your active coding stats.
4. **Project Root Resolution**: All paths are resolved up to their git root directories. Subdirectories (e.g. `myproject/src` and `myproject/tests`) are grouped and credited to the overall project (`myproject`).

---

## 🧹 Uninstalling
If you ever want to remove the shell hook integration:
1. Open your `~/.bashrc` or `~/.zshrc` in a text editor.
2. Locate and delete the following lines:
   ```bash
   # DevStats Shell Hook Integration
   if [ -f "/home/om/Desktop/DevtoolProductivity/hook.sh" ]; then
       source "/home/om/Desktop/DevtoolProductivity/hook.sh"
   fi
   ```
3. Restart or reload your shell.
