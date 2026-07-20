#!/usr/bin/env python3
"""
🔮 CUNT - Custom Universal Nexus Tracker (Version Control System)
A minimalistic file versioning system with hash-based change detection
"""

import os
import sys
import json
import hashlib
import shutil
import time
from datetime import datetime
from pathlib import Path
from typing import Dict, Optional
import argparse

# Color codes for terminal styling
class Colors:
    HEADER = '\033[95m'
    BLUE = '\033[94m'
    CYAN = '\033[96m'
    GREEN = '\033[92m'
    YELLOW = '\033[93m'
    RED = '\033[91m'
    BOLD = '\033[1m'
    UNDERLINE = '\033[4m'
    END = '\033[0m'
    DIM = '\033[2m'
    PURPLE = '\033[35m'

class CUNT:
    """Core Version Control System - Custom Universal Nexus Tracker"""
    
    def __init__(self, repo_path: str = ".cunt"):
        self.repo_path = Path(repo_path)
        self.index_file = self.repo_path / "index.json"
        self.objects_path = self.repo_path / "objects"
        self.current_path = Path.cwd()
        
        # Initialize repo if it doesn't exist
        if not self.repo_path.exists():
            self._init_repo()
    
    def _init_repo(self):
        """Initialize a new repository"""
        self.repo_path.mkdir(exist_ok=True)
        self.objects_path.mkdir(exist_ok=True)
        self._save_index({})
        print(f"{Colors.GREEN}✨ CUNT repository initialized in {self.repo_path}{Colors.END}")
    
    def _get_file_hash(self, file_path: Path) -> str:
        """Calculate SHA-256 hash of a file"""
        sha256_hash = hashlib.sha256()
        try:
            with open(file_path, "rb") as f:
                for byte_block in iter(lambda: f.read(4096), b""):
                    sha256_hash.update(byte_block)
            return sha256_hash.hexdigest()
        except (IOError, OSError):
            return ""
    
    def _save_index(self, index_data: Dict):
        """Save the index state"""
        with open(self.index_file, 'w') as f:
            json.dump(index_data, f, indent=2)
    
    def _load_index(self) -> Dict:
        """Load the index state"""
        if self.index_file.exists():
            try:
                with open(self.index_file, 'r') as f:
                    return json.load(f)
            except json.JSONDecodeError:
                return {}
        return {}
    
    def _store_object(self, file_path: Path, hash_value: str):
        """Store file as object in repository"""
        dest_path = self.objects_path / hash_value
        if not dest_path.exists():
            shutil.copy2(file_path, dest_path)
            return True
        return False
    
    def _format_size(self, size: int) -> str:
        """Format file size for display"""
        for unit in ['B', 'KB', 'MB', 'GB']:
            if size < 1024.0:
                return f"{size:.1f} {unit}"
            size /= 1024.0
        return f"{size:.1f} TB"
    
    def add(self, file_pattern: str = "."):
        """Add files to version control"""
        index = self._load_index()
        files_added = 0
        files_skipped = 0
        
        # Determine which files to process
        if file_pattern == ".":
            files = [f for f in self.current_path.iterdir() if f.is_file() and f.name != ".cunt"]
        else:
            file_path = self.current_path / file_pattern
            if file_path.is_file():
                files = [file_path]
            else:
                print(f"{Colors.RED}❌ File not found: {file_pattern}{Colors.END}")
                return
        
        print(f"\n{Colors.BOLD}{Colors.CYAN}📦 Adding files to version control...{Colors.END}\n")
        
        for file_path in files:
            if file_path.name == ".cunt":
                continue
                
            current_hash = self._get_file_hash(file_path)
            if not current_hash:
                print(f"{Colors.RED}⚠️  Could not hash: {file_path.name}{Colors.END}")
                continue
            
            # Check if file is already tracked and unchanged
            if file_path.name in index and index[file_path.name]["hash"] == current_hash:
                print(f"{Colors.DIM}⏭️  Skipped (unchanged): {file_path.name}{Colors.END}")
                files_skipped += 1
                continue
            
            # Store the file
            self._store_object(file_path, current_hash)
            
            # Update index
            stat = file_path.stat()
            index[file_path.name] = {
                "hash": current_hash,
                "size": stat.st_size,
                "modified": datetime.fromtimestamp(stat.st_mtime).isoformat(),
                "path": str(file_path.absolute())
            }
            
            print(f"{Colors.GREEN}✅ Added: {file_path.name} ({self._format_size(stat.st_size)}){Colors.END}")
            files_added += 1
        
        self._save_index(index)
        
        print(f"\n{Colors.BOLD}📊 Summary:{Colors.END}")
        print(f"  {Colors.GREEN}Added: {files_added}{Colors.END}")
        print(f"  {Colors.DIM}Skipped: {files_skipped}{Colors.END}")
    
    def status(self):
        """Show current status of tracked files"""
        index = self._load_index()
        
        if not index:
            print(f"{Colors.YELLOW}📭 No files are currently tracked.{Colors.END}")
            return
        
        print(f"\n{Colors.BOLD}{Colors.CYAN}📊 Repository Status{Colors.END}")
        print(f"{Colors.DIM}{'='*50}{Colors.END}\n")
        
        tracked = 0
        modified = 0
        total_size = 0
        
        for filename, data in index.items():
            tracked += 1
            total_size += data.get("size", 0)
            
            # Check if file still exists and if it's modified
            file_path = self.current_path / filename
            if file_path.exists():
                current_hash = self._get_file_hash(file_path)
                if current_hash != data["hash"]:
                    print(f"{Colors.RED}🔴 Modified: {filename}{Colors.END}")
                    modified += 1
                else:
                    print(f"{Colors.GREEN}🟢 Tracked: {filename}{Colors.END}")
            else:
                print(f"{Colors.YELLOW}🟡 Missing: {filename}{Colors.END}")
        
        print(f"\n{Colors.BOLD}📈 Statistics:{Colors.END}")
        print(f"  Tracked files: {tracked}")
        print(f"  Modified files: {modified}")
        print(f"  Total size: {self._format_size(total_size)}")
    
    def commit(self, message: str = "Update"):
        """Commit changes to repository"""
        index = self._load_index()
        
        if not index:
            print(f"{Colors.YELLOW}⚠️  Nothing to commit. Add files first using 'add'.{Colors.END}")
            return
        
        # Check for modified files
        modified_files = []
        for filename, data in index.items():
            file_path = self.current_path / filename
            if file_path.exists():
                current_hash = self._get_file_hash(file_path)
                if current_hash != data["hash"]:
                    modified_files.append(filename)
        
        if not modified_files:
            print(f"{Colors.GREEN}✅ Everything up to date! No changes to commit.{Colors.END}")
            return
        
        # Create commit snapshot
        commit_id = hashlib.sha256(str(time.time()).encode()).hexdigest()[:8]
        commit_path = self.objects_path / f"commit_{commit_id}"
        commit_data = {
            "id": commit_id,
            "timestamp": datetime.now().isoformat(),
            "message": message,
            "files": index.copy()
        }
        
        with open(commit_path, 'w') as f:
            json.dump(commit_data, f, indent=2)
        
        # Update index with new hashes
        for filename in modified_files:
            file_path = self.current_path / filename
            if file_path.exists():
                current_hash = self._get_file_hash(file_path)
                stat = file_path.stat()
                index[filename]["hash"] = current_hash
                index[filename]["modified"] = datetime.fromtimestamp(stat.st_mtime).isoformat()
        
        self._save_index(index)
        
        print(f"\n{Colors.GREEN}🎉 Commit successful!{Colors.END}")
        print(f"  {Colors.CYAN}Commit ID: {commit_id}{Colors.END}")
        print(f"  {Colors.CYAN}Message: {message}{Colors.END}")
        print(f"  {Colors.CYAN}Files changed: {len(modified_files)}{Colors.END}")
    
    def log(self):
        """Show commit history"""
        commit_files = sorted(self.objects_path.glob("commit_*"), reverse=True)
        
        if not commit_files:
            print(f"{Colors.YELLOW}📭 No commits found.{Colors.END}")
            return
        
        print(f"\n{Colors.BOLD}{Colors.CYAN}📜 Commit History{Colors.END}")
        print(f"{Colors.DIM}{'='*60}{Colors.END}\n")
        
        for commit_file in commit_files[:10]:  # Show last 10 commits
            try:
                with open(commit_file, 'r') as f:
                    commit_data = json.load(f)
                
                timestamp = datetime.fromisoformat(commit_data["timestamp"])
                print(f"{Colors.BOLD}🔸 Commit: {Colors.END}{Colors.GREEN}{commit_data['id']}{Colors.END}")
                print(f"  {Colors.DIM}📅 {timestamp.strftime('%Y-%m-%d %H:%M:%S')}{Colors.END}")
                print(f"  {Colors.BOLD}📝 {Colors.END}{commit_data['message']}")
                print(f"  {Colors.DIM}📄 {len(commit_data['files'])} files{Colors.END}")
                print()
            except (json.JSONDecodeError, KeyError):
                continue
    
    def diff(self, filename: str):
        """Show differences for a specific file"""
        index = self._load_index()
        
        if filename not in index:
            print(f"{Colors.RED}❌ File not tracked: {filename}{Colors.END}")
            return
        
        file_path = self.current_path / filename
        if not file_path.exists():
            print(f"{Colors.RED}❌ File not found: {filename}{Colors.END}")
            return
        
        current_hash = self._get_file_hash(file_path)
        stored_hash = index[filename]["hash"]
        
        if current_hash == stored_hash:
            print(f"{Colors.GREEN}✅ No changes in {filename}{Colors.END}")
            return
        
        print(f"\n{Colors.BOLD}{Colors.YELLOW}🔄 Changes detected in: {filename}{Colors.END}")
        print(f"{Colors.DIM}{'='*50}{Colors.END}")
        
        try:
            # Read current and stored content
            with open(file_path, 'r', encoding='utf-8') as f:
                current_content = f.readlines()
            
            stored_path = self.objects_path / stored_hash
            if stored_path.exists():
                with open(stored_path, 'r', encoding='utf-8') as f:
                    stored_content = f.readlines()
            else:
                stored_content = []
            
            # Simple diff
            max_lines = max(len(current_content), len(stored_content))
            changes = 0
            
            for i in range(max_lines):
                current_line = current_content[i] if i < len(current_content) else ""
                stored_line = stored_content[i] if i < len(stored_content) else ""
                
                if current_line != stored_line:
                    changes += 1
                    if current_line and not stored_line:
                        print(f"{Colors.GREEN}➕ + {current_line.strip()}{Colors.END}")
                    elif not current_line and stored_line:
                        print(f"{Colors.RED}➖ - {stored_line.strip()}{Colors.END}")
                    else:
                        print(f"{Colors.YELLOW}🔄 ~ {current_line.strip()}{Colors.END}")
            
            if changes == 0:
                print(f"{Colors.GREEN}✅ No significant changes detected{Colors.END}")
            else:
                print(f"\n{Colors.DIM}Total changes: {changes}{Colors.END}")
                
        except UnicodeDecodeError:
            print(f"{Colors.YELLOW}⚠️  Binary file - cannot display diff{Colors.END}")

def main():
    """Main CLI interface"""
    parser = argparse.ArgumentParser(
        description=f"{Colors.CYAN}🔮 CUNT - Custom Universal Nexus Tracker{Colors.END}",
        formatter_class=argparse.RawDescriptionHelpFormatter
    )
    
    subparsers = parser.add_subparsers(dest='command', help='Commands')
    
    # Add command
    add_parser = subparsers.add_parser('add', help='Add file(s) to version control')
    add_parser.add_argument('files', nargs='?', default='.', help='File or directory to add')
    
    # Status command
    status_parser = subparsers.add_parser('status', help='Show repository status')
    
    # Commit command
    commit_parser = subparsers.add_parser('commit', help='Commit changes')
    commit_parser.add_argument('-m', '--message', default='Update', help='Commit message')
    
    # Log command
    log_parser = subparsers.add_parser('log', help='Show commit history')
    
    # Diff command
    diff_parser = subparsers.add_parser('diff', help='Show file differences')
    diff_parser.add_argument('file', help='File to show differences for')
    
    # Interactive showcase
    demo_parser = subparsers.add_parser('demo', help='Run interactive demonstration')
    
    args = parser.parse_args()
    
    # Print header
    print(f"\n{Colors.PURPLE}{Colors.BOLD}🔮 CUNT - Custom Universal Nexus Tracker{Colors.END}")
    print(f"{Colors.DIM}⚡ Tracking changes, preserving history{Colors.END}\n")
    
    vcs = CUNT()
    
    if args.command == 'add':
        vcs.add(args.files)
    elif args.command == 'status':
        vcs.status()
    elif args.command == 'commit':
        vcs.commit(args.message)
    elif args.command == 'log':
        vcs.log()
    elif args.command == 'diff':
        vcs.diff(args.file)
    elif args.command == 'demo':
        run_demo()
    else:
        parser.print_help()

def run_demo():
    """Run an interactive demonstration"""
    print(f"\n{Colors.BOLD}{Colors.CYAN}🎯 CUNT Interactive Demo{Colors.END}")
    print(f"{Colors.DIM}{'='*50}{Colors.END}\n")
    
    vcs = CUNT()
    
    # Step 1: Create demo files
    print(f"{Colors.BOLD}📝 Step 1: Creating demo files...{Colors.END}")
    demo_files = {
        "hello.txt": "Hello, World!\nThis is a demo file for CUNT.",
        "readme.md": "# CUNT Demo\n\nThis is a demonstration of the version control system.",
        "config.json": '{"version": "1.0", "name": "CUNT Demo"}'
    }
    
    for filename, content in demo_files.items():
        with open(filename, 'w') as f:
            f.write(content)
        print(f"  {Colors.GREEN}✓ Created: {filename}{Colors.END}")
    
    print(f"\n{Colors.BOLD}📦 Step 2: Adding files to version control...{Colors.END}")
    vcs.add(".")
    
    print(f"\n{Colors.BOLD}📊 Step 3: Checking status...{Colors.END}")
    vcs.status()
    
    print(f"\n{Colors.BOLD}💾 Step 4: Committing changes...{Colors.END}")
    vcs.commit("Initial commit - Added demo files")
    
    print(f"\n{Colors.BOLD}📝 Step 5: Modifying a file...{Colors.END}")
    with open("hello.txt", 'a') as f:
        f.write("\nThis line was added in the second version!")
    print(f"  {Colors.YELLOW}✏️  Modified: hello.txt{Colors.END}")
    
    print(f"\n{Colors.BOLD}📊 Step 6: Checking status again...{Colors.END}")
    vcs.status()
    
    print(f"\n{Colors.BOLD}🔍 Step 7: Showing differences...{Colors.END}")
    vcs.diff("hello.txt")
    
    print(f"\n{Colors.BOLD}💾 Step 8: Committing second version...{Colors.END}")
    vcs.commit("Added new line to hello.txt")
    
    print(f"\n{Colors.BOLD}📜 Step 9: Viewing commit history...{Colors.END}")
    vcs.log()
    
    print(f"\n{Colors.GREEN}{Colors.BOLD}✨ Demo complete! You've seen the basic features of CUNT.{Colors.END}")
    print(f"{Colors.DIM}Try these commands yourself:{Colors.END}")
    print(f"  {Colors.CYAN}python cunt.py status{Colors.END}")
    print(f"  {Colors.CYAN}python cunt.py add <file>{Colors.END}")
    print(f"  {Colors.CYAN}python cunt.py commit -m 'Your message'{Colors.END}")
    print(f"  {Colors.CYAN}python cunt.py log{Colors.END}")
    print(f"  {Colors.CYAN}python cunt.py diff <file>{Colors.END}\n")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print(f"\n\n{Colors.YELLOW}👋 Goodbye!{Colors.END}")
        sys.exit(0)
    except Exception as e:
        print(f"\n{Colors.RED}❌ Error: {e}{Colors.END}")
        sys.exit(1)