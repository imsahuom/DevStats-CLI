#!/usr/bin/env python3
import sys
import os
import argparse
from datetime import datetime, timedelta
import db
import stats

# ANSI Colors for premium terminal output
COLOR_BOLD = "\033[1m"
COLOR_GREEN = "\033[32m"
COLOR_YELLOW = "\033[33m"
COLOR_RED = "\033[31m"
COLOR_BLUE = "\033[34m"
COLOR_CYAN = "\033[36m"
COLOR_RESET = "\033[0m"

def is_stale_commit(commit_str):
    if not commit_str:
        return True, "No commits yet"
    commit_str = commit_str.lower().strip()
    if "second" in commit_str or "minute" in commit_str or "hour" in commit_str:
        return False, commit_str
    if "day" in commit_str:
        try:
            parts = commit_str.split()
            days = int(parts[0])
            if days >= 3:
                return True, commit_str
            return False, commit_str
        except Exception:
            return False, commit_str
    if "week" in commit_str or "month" in commit_str or "year" in commit_str:
        return True, commit_str
    return False, commit_str

def format_path(path):
    home = os.path.expanduser("~")
    if path.startswith(home):
        return path.replace(home, "~", 1)
    return path

def cmd_setup():
    hook_path = os.path.abspath(os.path.join(os.path.dirname(__file__), 'hook.sh'))
    
    if not os.path.exists(hook_path):
        print(f"{COLOR_RED}❌ Error: hook.sh not found at {hook_path}{COLOR_RESET}")
        return
        
    try:
        os.chmod(hook_path, 0o755)
    except Exception:
        pass
        
    shell_integration = f"""
# DevStats Shell Hook Integration
if [ -f "{hook_path}" ]; then
    source "{hook_path}"
fi
"""
    
    rc_files = [
        os.path.expanduser('~/.bashrc'),
        os.path.expanduser('~/.zshrc')
    ]
    
    modified_any = False
    for rc in rc_files:
        if os.path.exists(rc):
            with open(rc, 'r') as f:
                content = f.read()
                
            if hook_path in content or "devstats_hook" in content:
                print(f"{COLOR_CYAN}ℹ️ DevStats hook already integrated in {rc}{COLOR_RESET}")
                continue
                
            with open(rc, 'a') as f:
                f.write(shell_integration)
            print(f"{COLOR_GREEN}✅ Integrated DevStats shell hook into {rc}{COLOR_RESET}")
            modified_any = True
            
    if modified_any:
        print(f"\n{COLOR_BOLD}{COLOR_GREEN}🎉 Setup complete!{COLOR_RESET}")
        print("To activate the tracker in this shell session, run:")
        for rc in rc_files:
            if os.path.exists(rc):
                print(f"   source {rc}")
    else:
        print(f"\n{COLOR_GREEN}DevStats setup is already up to date.{COLOR_RESET}")

def cmd_seed():
    db.init_db()
    conn = db.get_connection()
    
    now = datetime.now()
    
    # Mock projects
    projects = [
        ('/home/om/Desktop/nasiko-agent', True, '2 hours ago'),
        ('/home/om/Desktop/vcs-simulator', True, '4 days ago'),
        ('/home/om/Desktop/graph-project', True, '3 weeks ago'),
        ('/home/om/Desktop/simple-scripts', False, None),
    ]
    
    mock_logs = []
    
    # Generate logs for the last 7 days (offsets 0 to 6)
    # Skip offset 4 (Wednesday/gap) to test streaks and breaks
    for day_offset in range(6, -1, -1):
        if day_offset == 4:
            continue
            
        day_date = now - timedelta(days=day_offset)
        
        # Work session 1: Morning (10:00 AM)
        start_time = day_date.replace(hour=10, minute=0, second=0, microsecond=0)
        p1, is_git1, age1 = projects[day_offset % len(projects)]
        p2, is_git2, age2 = projects[(day_offset + 1) % len(projects)]
        
        # Session 1 logs spaced by 15-20 mins
        s1_logs = [
            (start_time, p1, is_git1, age1),
            (start_time + timedelta(minutes=15), p1, is_git1, age1),
            (start_time + timedelta(minutes=35), p1, is_git1, age1),
            (start_time + timedelta(minutes=45), p2, is_git2, age2),
            (start_time + timedelta(minutes=58), p2, is_git2, age2)
        ]
        for t, proj, is_g, age in s1_logs:
            if t < now:
                mock_logs.append((proj, t.isoformat(), int(is_g), age))
        
        # Work session 2: Afternoon (3:00 PM)
        start_time_afternoon = day_date.replace(hour=15, minute=0, second=0, microsecond=0)
        p3, is_git3, age3 = projects[(day_offset + 2) % len(projects)]
        
        s2_logs = [
            (start_time_afternoon, p3, is_git3, age3),
            (start_time_afternoon + timedelta(minutes=20), p3, is_git3, age3),
            (start_time_afternoon + timedelta(minutes=45), p3, is_git3, age3)
        ]
        for t, proj, is_g, age in s2_logs:
            if t < now:
                mock_logs.append((proj, t.isoformat(), int(is_g), age))

    try:
        with conn:
            conn.execute("DELETE FROM logs")
            conn.executemany(
                "INSERT INTO logs (path, timestamp, is_git, last_commit) VALUES (?, ?, ?, ?)",
                mock_logs
            )
        print(f"{COLOR_GREEN}🌱 Successfully seeded DB with {len(mock_logs)} mock activity entries across the last 7 days!{COLOR_RESET}")
    except Exception as e:
        print(f"{COLOR_RED}❌ Failed to seed database: {e}{COLOR_RESET}")
    finally:
        conn.close()

def draw_bar_chart(history):
    print(f"\n{COLOR_BOLD}📅 Daily Activity (Last 7 Days){COLOR_RESET}")
    print("─" * 60)
    
    max_time = max([time for _, time in history] + [1.0])
    max_bar_width = 30
    
    for date, mins in history:
        day_name = date.strftime("%a")
        date_str = date.strftime("%m/%d")
        
        # Scale bar
        bar_len = int((mins / max_time) * max_bar_width)
        bar = "█" * bar_len
        
        # Format time display
        if mins >= 60:
            time_str = f"{mins/60.0:.1f}h"
        else:
            time_str = f"{mins:.1f}m"
            
        color = COLOR_CYAN if mins > 0 else COLOR_RESET
        print(f"{COLOR_BOLD}{day_name}{COLOR_RESET} ({date_str}) | {color}{time_str:<6}{COLOR_RESET} | {color}{bar}{COLOR_RESET}")

def cmd_summary():
    time_per_project, time_today, project_metadata = stats.get_summary()
    current_streak, max_streak = stats.get_git_streak()
    history = stats.get_daily_history(7)
    
    print(f"\n{COLOR_BOLD}{COLOR_BLUE}┌────────────────────────────────────────────────────────┐")
    print(f"│               ⚡ DEVSTATS PRODUCTIVITY ⚡               │")
    print(f"└────────────────────────────────────────────────────────┘{COLOR_RESET}")
    
    # 1. Streak Tracker
    streak_emoji = "🔥" if current_streak > 0 else "💤"
    print(f"\n{COLOR_BOLD}Streak Tracker:{COLOR_RESET}")
    print(f"  {streak_emoji}  Current Streak: {COLOR_GREEN}{current_streak} days{COLOR_RESET}  (Max Streak: {COLOR_CYAN}{max_streak} days{COLOR_RESET})")
    
    # 2. Project Statistics Table
    print(f"\n{COLOR_BOLD}📂 Project Summary:{COLOR_RESET}")
    
    headers = f"{'Project':<20} {'Time Today':<12} {'Total Time':<12} {'Last Commit Age':<18}"
    print("┌" + "─" * 66 + "┐")
    print(f"│ {COLOR_BOLD}{headers}{COLOR_RESET} │")
    print("├" + "─" * 66 + "┤")
    
    sorted_projects = sorted(time_per_project.items(), key=lambda x: -x[1])
    
    stale_projects = []
    
    if not sorted_projects:
        print(f"│ {'No project data logged yet. Start changing directories!':<66} │")
    else:
        for path, total_mins in sorted_projects:
            name = os.path.basename(path)
            if not name:
                name = path
                
            today_mins = time_today.get(path, 0.0)
            
            # Format times
            total_time_str = f"{total_mins/60:.1f}h" if total_mins >= 60 else f"{total_mins:.1f}m"
            today_time_str = f"{today_mins/60:.1f}h" if today_mins >= 60 else f"{today_mins:.1f}m"
            
            meta = project_metadata.get(path, {'is_git': 0, 'last_commit': None})
            
            # Commit Status
            last_commit = "-"
            if meta['is_git']:
                last_commit = meta['last_commit'] if meta['last_commit'] else "no commits"
                is_stale, status_msg = is_stale_commit(last_commit)
                if is_stale:
                    stale_projects.append((name, last_commit))
                    last_commit_colored = f"{COLOR_YELLOW}{last_commit}{COLOR_RESET}"
                else:
                    last_commit_colored = f"{COLOR_GREEN}{last_commit}{COLOR_RESET}"
            else:
                last_commit_colored = f"{COLOR_RESET}-"
                
            # Print row
            row_str = f"{name[:20]:<20} {today_time_str:<12} {total_time_str:<12} {last_commit_colored:<18}"
            
            # Clean ANSI color padding for column width alignment
            ansi_len_adjustment = 0
            if meta['is_git']:
                ansi_len_adjustment = len(COLOR_YELLOW) + len(COLOR_RESET) if is_stale else len(COLOR_GREEN) + len(COLOR_RESET)
            
            padded_row_str = f"{name[:20]:<20} {today_time_str:<12} {total_time_str:<12} {last_commit_colored:<{18 + ansi_len_adjustment}}"
            print(f"│ {padded_row_str} │")
            
    print("└" + "─" * 66 + "┘")
    
    # 3. Stale Commit Warnings
    if stale_projects:
        print(f"\n{COLOR_BOLD}{COLOR_YELLOW}⚠️  Stale Commit Warnings:{COLOR_RESET}")
        for name, age in stale_projects:
            print(f"  • Project '{COLOR_BOLD}{name}{COLOR_RESET}' has no recent commits ({COLOR_YELLOW}{age}{COLOR_RESET}). Time to git commit!")
            
    # 4. Daily Activity Chart
    draw_bar_chart(history)
    print()

def main():
    parser = argparse.ArgumentParser(
        prog='devstats',
        description='DevStats - passive developer productivity and time tracker'
    )
    sub = parser.add_subparsers(dest='command')
    
    sub.add_parser('summary', help='Show detailed stats, streaks, and warnings')
    sub.add_parser('setup', help='Install the shell hook into .bashrc/.zshrc')
    sub.add_parser('seed', help='Seed the database with sample development data for testing')
    
    # Default to summary if no command is given
    if len(sys.argv) == 1:
        cmd_summary()
        return
        
    args = parser.parse_args()
    
    if args.command == 'summary':
        cmd_summary()
    elif args.command == 'setup':
        cmd_setup()
    elif args.command == 'seed':
        cmd_seed()

if __name__ == '__main__':
    main()
