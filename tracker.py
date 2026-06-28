import sys
import os
import datetime
import subprocess
import db

def is_git_repo(path):
    if not os.path.isdir(path):
        return False
    # Check if either the directory contains a .git folder or is inside a git work tree
    try:
        # Check if git is available and if this folder is in a git worktree
        result = subprocess.run(
            ['git', 'rev-parse', '--is-inside-work-tree'],
            cwd=path, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True
        )
        return result.returncode == 0 and result.stdout.strip() == 'true'
    except Exception:
        # Fallback to simple check
        return os.path.exists(os.path.join(path, '.git'))

def get_last_commit_age(path):
    if not is_git_repo(path):
        return None
    try:
        # Get relative time of the last commit (e.g. "2 hours ago")
        result = subprocess.run(
            ['git', 'log', '-1', '--format=%cr'],
            cwd=path, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, check=True
        )
        return result.stdout.strip()
    except Exception:
        return None

def log_entry(path):
    # Ensure database and table exist
    db.init_db()
    
    # Standardize path
    path = os.path.abspath(path)
    if not os.path.exists(path):
        return
        
    is_git = int(is_git_repo(path))
    last_commit = get_last_commit_age(path)
    timestamp = datetime.datetime.now().isoformat()
    
    conn = db.get_connection()
    try:
        with conn:
            conn.execute(
                "INSERT INTO logs (path, timestamp, is_git, last_commit) VALUES (?, ?, ?, ?)",
                (path, timestamp, is_git, last_commit)
            )
    finally:
        conn.close()

if __name__ == '__main__':
    # Usage: python3 tracker.py log <path>
    if len(sys.argv) >= 3 and sys.argv[1] == 'log':
        log_entry(sys.argv[2])
