import os
from collections import defaultdict
from datetime import datetime, timedelta
import db

# Cache resolved project roots to avoid repeated disk checks
_root_cache = {}

def get_project_root(path):
    if path in _root_cache:
        return _root_cache[path]
        
    curr = os.path.abspath(path)
    if not os.path.exists(curr):
        _root_cache[path] = path
        return path
        
    # Traverse up to find the git root folder
    original = curr
    while True:
        if os.path.exists(os.path.join(curr, '.git')):
            _root_cache[original] = curr
            return curr
        parent = os.path.dirname(curr)
        if parent == curr:
            break
        curr = parent
        
    _root_cache[original] = original
    return original

def get_summary():
    db.init_db()
    conn = db.get_connection()
    try:
        rows = conn.execute(
            "SELECT path, timestamp, is_git, last_commit FROM logs ORDER BY timestamp"
        ).fetchall()
    finally:
        conn.close()

    time_per_project = defaultdict(float)
    time_today = defaultdict(float)
    project_metadata = {} # root_path -> {is_git, last_commit, timestamp}
    
    today_str = datetime.now().date().isoformat()
    
    for i in range(len(rows) - 1):
        path = rows[i]['path']
        t1 = rows[i]['timestamp']
        is_git = rows[i]['is_git']
        last_commit = rows[i]['last_commit']
        
        next_path = rows[i+1]['path']
        t2 = rows[i+1]['timestamp']
        
        dt1 = datetime.fromisoformat(t1)
        dt2 = datetime.fromisoformat(t2)
        diff = (dt2 - dt1).total_seconds() / 60.0  # convert to minutes
        
        if diff < 60.0:  # Ignore gaps > 1 hour (assumed idle/away)
            proj_root = get_project_root(path)
            time_per_project[proj_root] += diff
            
            if dt1.date().isoformat() == today_str:
                time_today[proj_root] += diff
                
        # Store metadata for project root (using the latest log entry's value)
        proj_root = get_project_root(path)
        if proj_root not in project_metadata or dt1 > datetime.fromisoformat(project_metadata[proj_root]['timestamp']):
            project_metadata[proj_root] = {
                'is_git': is_git,
                'last_commit': last_commit,
                'timestamp': t1
            }
            
    # Include the last row in project metadata update and calculate real-time spent
    if rows:
        last_row = rows[-1]
        proj_root = get_project_root(last_row['path'])
        
        # Calculate time spent in current folder up to now
        dt1 = datetime.fromisoformat(last_row['timestamp'])
        dt_now = datetime.now()
        diff = (dt_now - dt1).total_seconds() / 60.0
        
        if diff < 60.0:  # Only count if the last log was less than 1 hour ago
            time_per_project[proj_root] += diff
            if dt1.date().isoformat() == today_str:
                time_today[proj_root] += diff
                
        if proj_root not in project_metadata or dt1 > datetime.fromisoformat(project_metadata[proj_root]['timestamp']):
            project_metadata[proj_root] = {
                'is_git': last_row['is_git'],
                'last_commit': last_row['last_commit'],
                'timestamp': last_row['timestamp']
            }
            
    return time_per_project, time_today, project_metadata

def get_git_streak():
    db.init_db()
    conn = db.get_connection()
    try:
        # Extract unique dates where user was active in a git repo
        rows = conn.execute(
            "SELECT DISTINCT substr(timestamp, 1, 10) as date FROM logs WHERE is_git = 1 ORDER BY date"
        ).fetchall()
    finally:
        conn.close()
        
    if not rows:
        return 0, 0
        
    # Convert dates to datetime.date objects
    dates = sorted(list(set(
        datetime.strptime(row['date'], "%Y-%m-%d").date() for row in rows
    )))
    
    if not dates:
        return 0, 0
        
    streaks = []
    temp_streak = 1
    
    for i in range(1, len(dates)):
        if dates[i] - dates[i-1] == timedelta(days=1):
            temp_streak += 1
        elif dates[i] - dates[i-1] > timedelta(days=1):
            streaks.append(temp_streak)
            temp_streak = 1
    streaks.append(temp_streak)
    
    max_streak = max(streaks) if streaks else 0
    
    # Calculate current streak: check if active today or yesterday
    today = datetime.now().date()
    last_active = dates[-1]
    if today - last_active <= timedelta(days=1):
        current_streak = temp_streak
    else:
        current_streak = 0
        
    return current_streak, max_streak

def get_daily_history(days=7):
    db.init_db()
    conn = db.get_connection()
    try:
        rows = conn.execute(
            "SELECT timestamp FROM logs ORDER BY timestamp"
        ).fetchall()
    finally:
        conn.close()
        
    daily_time = defaultdict(float)
    for i in range(len(rows) - 1):
        t1 = rows[i]['timestamp']
        t2 = rows[i+1]['timestamp']
        dt1 = datetime.fromisoformat(t1)
        dt2 = datetime.fromisoformat(t2)
        diff = (dt2 - dt1).total_seconds() / 60.0
        
        if diff < 60.0:
            date_str = dt1.date().isoformat()
            daily_time[date_str] += diff
            
    # Include time spent in the last logged folder up to now
    if rows:
        last_row = rows[-1]
        dt1 = datetime.fromisoformat(last_row['timestamp'])
        dt_now = datetime.now()
        diff = (dt_now - dt1).total_seconds() / 60.0
        if diff < 60.0:
            date_str = dt1.date().isoformat()
            daily_time[date_str] += diff
            
    # Generate list for the last `days` days
    today = datetime.now().date()
    history = []
    for d in range(days - 1, -1, -1):
        target_date = today - timedelta(days=d)
        date_str = target_date.isoformat()
        history.append((target_date, daily_time.get(date_str, 0.0)))
        
    return history
