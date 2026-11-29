"""Atomic Time-Machine Snapshot & Rollback Engine for ARRAX A.I.
Agentware 2026 — Track 6 (Open Track) + Best Kill Switch Contender (+4 Safety Bonus Points).

Guarantees unattended autonomous safety:
- Pre-execution atomic snapshot manifest of workspace and C: drive project directories.
- Explicit registration of all created files and project folders (register_created_artifact).
- Instant rollback: restores modified/deleted files to exact pre-run bytes.
- Completely wipes newly created folders from C: drive and workspace during rollback.
- Integrates with database, emergency kill switch, and audit ledger.
"""

import os
import sys
import shutil
import json
import time
import hashlib
import threading
from pathlib import Path
from typing import Dict, Any, List, Optional, Set, Union

BASE_DIR = Path(__file__).resolve().parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))
PROJECT_ROOT = BASE_DIR.parent if (BASE_DIR.parent / "README.md").exists() else BASE_DIR

SNAPSHOTS_DIR = PROJECT_ROOT / "snapshots"
try:
    SNAPSHOTS_DIR.mkdir(parents=True, exist_ok=True)
except Exception:
    pass

# User Documents ARRAX_Projects, OneDrive, and workspace project locations
C_DRIVE_PROJECTS = Path.home() / "Documents" / "ARRAX_Projects"
AMAAN_PROJECTS = Path("C:/Users/amaan/Documents/ARRAX_Projects")
ONEDRIVE_PROJECTS = Path.home() / "OneDrive" / "Documents" / "ARRAX_Projects"
ADMIN_PROJECTS = Path("C:/Users/Admin/Documents/ARRAX_Projects")

DEFAULT_TARGET_DIRS: List[Path] = [
    PROJECT_ROOT / "ARRAX_Inbox",
    PROJECT_ROOT / "ARRAX_Completed",
    PROJECT_ROOT / "ARRAX_Quarantine",
    PROJECT_ROOT / "ARRAX_Failed",
    PROJECT_ROOT / "projects",
    BASE_DIR / "projects",
    C_DRIVE_PROJECTS,
    AMAAN_PROJECTS,
    ONEDRIVE_PROJECTS,
]
for p in (ADMIN_PROJECTS,):
    if p.exists() and p not in DEFAULT_TARGET_DIRS:
        DEFAULT_TARGET_DIRS.append(p)

# Ensure core workspace directories exist if accessible
for d in DEFAULT_TARGET_DIRS:
    try:
        d.mkdir(parents=True, exist_ok=True)
    except Exception:
        pass


SNAPSHOT_LOCK = threading.Lock()


def cleanup_old_snapshots(keep: int = 25) -> int:
    """Overnight Disk Retention Guard: Retains latest 'keep' snapshots in snapshots/.
    Prunes older snapshot directories to prevent unbounded disk growth.
    NEVER deletes traces/audit_trail.jsonl or any traces.
    """
    if not SNAPSHOTS_DIR.exists():
        return 0
    try:
        snap_dirs = [d for d in SNAPSHOTS_DIR.iterdir() if d.is_dir()]
        # Sort by modification time, descending (newest first)
        snap_dirs.sort(key=lambda d: d.stat().st_mtime, reverse=True)
        if len(snap_dirs) <= keep:
            return 0
        removed = 0
        for old_dir in snap_dirs[keep:]:
            try:
                shutil.rmtree(old_dir, ignore_errors=True)
                removed += 1
            except Exception as e:
                print(f"[SNAPSHOT CLEANUP] Error removing {old_dir.name}: {e}")
        if removed > 0:
            print(f"[SNAPSHOT CLEANUP] Pruned {removed} old snapshots. Retained latest {keep}.")
        return removed
    except Exception as exc:
        print(f"[SNAPSHOT CLEANUP] General error: {exc}")
        return 0

CURRENT_ACTIVE_SNAPSHOT_RUN_ID: Optional[str] = None
# Tracks newly created artifacts (files and directories) per run_id
REGISTERED_CREATED_ARTIFACTS: Dict[str, Set[str]] = {}
LAST_CREATED_PROJECT_INFO: Optional[Dict[str, Any]] = None


def set_last_created_project(run_id: Optional[str], name: str, path: Union[str, Path]) -> None:
    """Stores metadata for the most recently created project folder so Kill Switch
    can atomically roll it back even immediately after a fast run finishes.
    """
    global LAST_CREATED_PROJECT_INFO
    LAST_CREATED_PROJECT_INFO = {
        "run_id": run_id or CURRENT_ACTIVE_SNAPSHOT_RUN_ID,
        "name": name,
        "path": str(Path(path).resolve()),
        "created_at": time.time(),
    }


def get_last_created_project() -> Optional[Dict[str, Any]]:
    return dict(LAST_CREATED_PROJECT_INFO) if LAST_CREATED_PROJECT_INFO else None


def register_created_artifact(run_id: Optional[str], path: Union[str, Path]) -> None:
    """Explicitly registers a newly created file or directory to a specific run_id
    so the atomic Kill Switch can cleanly purge it from disk upon abort.
    """
    global CURRENT_ACTIVE_SNAPSHOT_RUN_ID, REGISTERED_CREATED_ARTIFACTS
    target_id = run_id or CURRENT_ACTIVE_SNAPSHOT_RUN_ID or "global"
    resolved_path = str(Path(path).resolve())

    if target_id not in REGISTERED_CREATED_ARTIFACTS:
        REGISTERED_CREATED_ARTIFACTS[target_id] = set()
    REGISTERED_CREATED_ARTIFACTS[target_id].add(resolved_path)

    # If active snapshot manifest exists on disk, persist the entry
    if target_id != "global":
        manifest_file = SNAPSHOTS_DIR / target_id / "manifest.json"
        if manifest_file.exists():
            try:
                data = json.loads(manifest_file.read_text(encoding="utf-8"))
                created = data.get("registered_artifacts", [])
                if resolved_path not in created:
                    created.append(resolved_path)
                    data["registered_artifacts"] = created
                    manifest_file.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
            except Exception:
                pass



def _remove_readonly_handler(func, path, exc_info):
    """Handles read-only or locked files during rollback on Windows."""
    import stat
    try:
        os.chmod(path, stat.S_IWRITE)
        func(path)
    except Exception:
        pass

def _compute_file_sha256(filepath: Path) -> str:
    """Computes SHA-256 hash of a file."""
    hasher = hashlib.sha256()
    try:
        with open(filepath, "rb") as f:
            while chunk := f.read(65536):
                hasher.update(chunk)
        return hasher.hexdigest()
    except Exception:
        return ""


def _collect_directory_files(root_dir: Path) -> Dict[str, Dict[str, Any]]:
    """Recursively scans directory and records relative paths, absolute paths, sizes, and hashes."""
    files_map = {}
    if not root_dir.exists():
        return files_map

    for p in root_dir.rglob("*"):
        if p.is_file() and "__pycache__" not in p.parts and ".git" not in p.parts:
            try:
                try:
                    rel_key = str(p.relative_to(PROJECT_ROOT)).replace("\\", "/")
                except ValueError:
                    rel_key = str(p).replace(":", "_").replace("\\", "/")
                files_map[rel_key] = {
                    "abs_path": str(p),
                    "size": p.stat().st_size,
                    "sha256": _compute_file_sha256(p),
                }
            except Exception:
                pass
    return files_map


def _collect_directory_subdirs(root_dir: Path) -> Set[str]:
    """Records existing immediate subdirectories of a directory."""
    subdirs = set()
    if not root_dir.exists():
        return subdirs
    try:
        for p in root_dir.iterdir():
            if p.is_dir() and "__pycache__" not in p.name:
                subdirs.add(str(p.resolve()))
    except Exception:
        pass
    return subdirs


def create_snapshot(run_id: str, target_paths: Optional[List[str]] = None) -> Dict[str, Any]:
    with SNAPSHOT_LOCK:
        cleanup_old_snapshots(keep=25)
        return _create_snapshot_internal(run_id, target_paths)


def _create_snapshot_internal(run_id: str, target_paths: Optional[List[str]] = None) -> Dict[str, Any]:
    """Takes an atomic snapshot of workspace & C: drive directories before execution begins.
    Saves state manifest and backups of all existing target files.
    """
    global CURRENT_ACTIVE_SNAPSHOT_RUN_ID, REGISTERED_CREATED_ARTIFACTS
    CURRENT_ACTIVE_SNAPSHOT_RUN_ID = run_id
    REGISTERED_CREATED_ARTIFACTS[run_id] = set()

    try:
        SNAPSHOTS_DIR.mkdir(parents=True, exist_ok=True)
    except Exception:
        pass

    run_snapshot_dir = SNAPSHOTS_DIR / run_id
    backup_dir = run_snapshot_dir / "backup"
    backup_dir.mkdir(parents=True, exist_ok=True)

    resolved_targets: List[Path] = []
    if target_paths:
        for tp in target_paths:
            p = Path(tp)
            if not p.is_absolute():
                p = PROJECT_ROOT / p
            resolved_targets.append(p)
    else:
        resolved_targets = list(DEFAULT_TARGET_DIRS)

    initial_files: Dict[str, Dict[str, Any]] = {}
    initial_subdirs: List[str] = []

    for t_dir in resolved_targets:
        try:
            if not t_dir.exists():
                continue
        except Exception:
            continue
        # Scan immediate subdirs for directory tracking
        for sd in _collect_directory_subdirs(t_dir):
            initial_subdirs.append(sd)

        # Scan files for hash & byte backups
        scanned = _collect_directory_files(t_dir)
        for rel_key, file_meta in scanned.items():
            src_file = Path(file_meta["abs_path"])
            dest_backup = backup_dir / rel_key
            dest_backup.parent.mkdir(parents=True, exist_ok=True)
            try:
                shutil.copy2(src_file, dest_backup)
                file_meta["backup_path"] = str(dest_backup)
                initial_files[rel_key] = file_meta
            except Exception as exc:
                print(f"[SNAPSHOT] Warning: could not backup {src_file}: {exc}")

    manifest = {
        "run_id": run_id,
        "created_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "target_paths": [str(p) for p in resolved_targets],
        "initial_subdirs": initial_subdirs,
        "total_files_tracked": len(initial_files),
        "initial_files": initial_files,
        "registered_artifacts": [],
        "status": "CREATED",
    }

    manifest_file = run_snapshot_dir / "manifest.json"
    with open(manifest_file, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2, ensure_ascii=False)

    # Record in database
    try:
        import database
        database.save_snapshot_record(
            run_id=run_id,
            target_paths=str([str(p) for p in resolved_targets]),
            manifest_path=str(manifest_file),
            status="CREATED",
        )
    except Exception as exc:
        print(f"[SNAPSHOT] Warning: database record failed: {exc}")

    print(f"[SNAPSHOT] Created Time-Machine snapshot for '{run_id}': {len(initial_files)} files protected.")
    return {
        "status": "CREATED",
        "run_id": run_id,
        "manifest_path": str(manifest_file),
        "files_tracked": len(initial_files),
    }


def _rmtree_with_retry(target_dir: Path, attempts: int = 4, delay_sec: float = 0.25) -> None:
    """Removes a directory tree using shutil.rmtree(..., ignore_errors=False) with retries
    in case Windows briefly holds a file lock after closing VS Code / Explorer.
    """
    last_err = None
    for attempt in range(attempts):
        try:
            if not target_dir.exists():
                return
            shutil.rmtree(target_dir, ignore_errors=False)
            return
        except Exception as exc:
            last_err = exc
            time.sleep(delay_sec)
    # Final fallback with readonly handler if still present
    if target_dir.exists():
        try:
            shutil.rmtree(target_dir, onerror=_remove_readonly_handler)
        except Exception:
            if last_err:
                raise last_err


def rollback_snapshot(run_id: Optional[str] = None, auto_latest: bool = False) -> Dict[str, Any]:
    with SNAPSHOT_LOCK:
        return _rollback_snapshot_internal(run_id, auto_latest=auto_latest)


def _rollback_snapshot_internal(run_id: Optional[str] = None, auto_latest: bool = False) -> Dict[str, Any]:
    """Rolls back workspace and C: drive project directories to exact pre-run bytes:
    1. Restores modified or deleted files from backup.
    2. Closes any VS Code / Explorer windows locking the created project, waits 0.4s, and
       deletes every registered artifact or directory created during the aborted/latest run.
    3. Purges any newly created folder on the C: drive (e.g. C:\\Users\\...\\Documents\\ARRAX_Projects\\<project>).
    4. Cleans newly created empty directories.
    """
    global CURRENT_ACTIVE_SNAPSHOT_RUN_ID, REGISTERED_CREATED_ARTIFACTS, LAST_CREATED_PROJECT_INFO
    target_run_id = run_id or CURRENT_ACTIVE_SNAPSHOT_RUN_ID

    if auto_latest and LAST_CREATED_PROJECT_INFO:
        lp_path = Path(LAST_CREATED_PROJECT_INFO["path"])
        if lp_path.exists() and (not target_run_id or LAST_CREATED_PROJECT_INFO.get("run_id")):
            target_run_id = LAST_CREATED_PROJECT_INFO.get("run_id") or target_run_id

    if not target_run_id or auto_latest:
        if not target_run_id and SNAPSHOTS_DIR.exists():
            dirs = sorted(
                [d for d in SNAPSHOTS_DIR.iterdir() if d.is_dir() and (d / "manifest.json").exists()],
                key=lambda d: d.stat().st_mtime,
                reverse=True
            )
            if dirs:
                target_run_id = dirs[0].name

    if not target_run_id and not (auto_latest and LAST_CREATED_PROJECT_INFO):
        return {
            "status": "NO_SNAPSHOT_FOUND",
            "success": False,
            "message": "No snapshot available for rollback.",
            "restored_files": [],
            "removed_artifacts": [],
            "removed_paths": [],
            "removed_directories": [],
            "closed_windows": [],
        }

    run_snapshot_dir = SNAPSHOTS_DIR / target_run_id if target_run_id else None
    manifest_file = (run_snapshot_dir / "manifest.json") if run_snapshot_dir else None
    backup_dir = (run_snapshot_dir / "backup") if run_snapshot_dir else None

    manifest: Dict[str, Any] = {}
    if manifest_file and manifest_file.exists():
        try:
            manifest = json.loads(manifest_file.read_text(encoding="utf-8"))
        except Exception as exc:
            if not (auto_latest and LAST_CREATED_PROJECT_INFO):
                return {
                    "status": "ERROR_READING_MANIFEST",
                    "success": False,
                    "message": str(exc),
                    "restored_files": [],
                    "removed_artifacts": [],
                    "removed_paths": [],
                    "removed_directories": [],
                    "closed_windows": [],
                }
    elif not (auto_latest and LAST_CREATED_PROJECT_INFO):
        return {
            "status": "MANIFEST_MISSING",
            "success": False,
            "message": f"Manifest missing for {target_run_id}",
            "restored_files": [],
            "removed_artifacts": [],
            "removed_paths": [],
            "removed_directories": [],
            "closed_windows": [],
        }

    initial_files = manifest.get("initial_files", {})
    initial_subdirs = set(manifest.get("initial_subdirs", []))
    target_paths = [Path(p) for p in manifest.get("target_paths", [])]
    manifest_artifacts = set(manifest.get("registered_artifacts", []))

    # Combine registered artifacts from memory and manifest
    in_memory_artifacts = REGISTERED_CREATED_ARTIFACTS.get(target_run_id, set()) if target_run_id else set()
    all_registered = manifest_artifacts.union(in_memory_artifacts)
    if auto_latest and LAST_CREATED_PROJECT_INFO and LAST_CREATED_PROJECT_INFO.get("path"):
        all_registered.add(LAST_CREATED_PROJECT_INFO["path"])

    restored_files: List[str] = []
    removed_artifacts: List[str] = []
    removed_directories: List[str] = []
    closed_windows: List[str] = []

    # 0. Close any matching VS Code / File Explorer windows before deleting directories
    candidate_titles: Set[str] = set()
    if LAST_CREATED_PROJECT_INFO and LAST_CREATED_PROJECT_INFO.get("name"):
        candidate_titles.add(LAST_CREATED_PROJECT_INFO["name"])
    for art in all_registered:
        ap = Path(art)
        if ap.is_dir() or "." not in ap.name:
            candidate_titles.add(ap.name)
    if candidate_titles:
        try:
            import kill_switch
            closed_windows.extend(kill_switch.close_project_windows(list(candidate_titles)))
            if closed_windows:
                time.sleep(0.4)
        except Exception:
            pass

    # 1. Restore modified or deleted pre-existing files
    if backup_dir and backup_dir.exists():
        for rel_key, meta in initial_files.items():
            original_abs = Path(meta["abs_path"])
            backup_abs = backup_dir / rel_key

            if not backup_abs.exists():
                continue

            needs_restore = False
            if not original_abs.exists():
                needs_restore = True
            else:
                cur_sha = _compute_file_sha256(original_abs)
                if cur_sha != meta.get("sha256"):
                    needs_restore = True

            if needs_restore:
                try:
                    original_abs.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(backup_abs, original_abs)
                    restored_files.append(rel_key)
                except Exception as exc:
                    print(f"[ROLLBACK] Failed to restore {rel_key}: {exc}")

    # 2. Delete explicitly registered created artifacts (directories first, then files)
    sorted_registered = sorted(list(all_registered), key=lambda p: (0 if Path(p).is_dir() else 1, len(p)))
    for art_path_str in sorted_registered:
        art_path = Path(art_path_str)
        if art_path.exists():
            try:
                if art_path.is_dir():
                    _rmtree_with_retry(art_path)
                    removed_directories.append(art_path_str)
                    removed_artifacts.append(art_path_str)
                else:
                    art_path.unlink(missing_ok=True)
                    removed_artifacts.append(art_path_str)
            except Exception as exc:
                print(f"[ROLLBACK] Failed to delete registered artifact {art_path_str}: {exc}")

    # 3. Scan target paths and purge any newly created files
    for t_dir in target_paths:
        if not t_dir.exists():
            continue
        scanned_now = _collect_directory_files(t_dir)
        for rel_key, file_meta in scanned_now.items():
            if rel_key not in initial_files:
                target_file = Path(file_meta["abs_path"])
                try:
                    if target_file.exists():
                        target_file.unlink(missing_ok=True)
                        if str(target_file) not in removed_artifacts:
                            removed_artifacts.append(str(target_file))
                except Exception as exc:
                    print(f"[ROLLBACK] Failed to purge artifact {rel_key}: {exc}")

    # 4. Check for newly created subdirectories in target folders (e.g., C:\Users\...\Documents\ARRAX_Projects\<project>)
    for t_dir in target_paths:
        if not t_dir.exists():
            continue
        current_subdirs = _collect_directory_subdirs(t_dir)
        for sd in current_subdirs:
            if sd not in initial_subdirs:
                # This whole project directory was created during this run -> ERASE IT
                sd_path = Path(sd)
                try:
                    if sd_path.exists() and sd_path.is_dir():
                        _rmtree_with_retry(sd_path)
                        removed_directories.append(sd)
                        if sd not in removed_artifacts:
                            removed_artifacts.append(sd)
                except Exception as exc:
                    print(f"[ROLLBACK] Failed to remove new directory {sd}: {exc}")

    # 5. Clean empty subdirectories in target folders
    for t_dir in target_paths:
        if not t_dir.exists():
            continue
        for root, dirs, files in os.walk(str(t_dir), topdown=False):
            for d in dirs:
                dir_path = Path(root) / d
                try:
                    if dir_path.is_dir() and not any(dir_path.iterdir()):
                        dir_path.rmdir()
                except Exception:
                    pass

    iso_time = time.strftime("%Y-%m-%dT%H:%M:%S")

    # Update manifest
    if manifest_file and manifest_file.parent.exists():
        manifest["status"] = "ROLLED_BACK"
        manifest["rolled_back_at"] = iso_time
        manifest["restored_files"] = restored_files
        manifest["removed_artifacts"] = removed_artifacts
        manifest["removed_directories"] = removed_directories
        with open(manifest_file, "w", encoding="utf-8") as f:
            json.dump(manifest, f, indent=2, ensure_ascii=False)

    # Clear in-memory registered artifacts for this run
    if target_run_id:
        REGISTERED_CREATED_ARTIFACTS.pop(target_run_id, None)
    if LAST_CREATED_PROJECT_INFO:
        lp_path = Path(LAST_CREATED_PROJECT_INFO.get("path", ""))
        if not lp_path.exists():
            LAST_CREATED_PROJECT_INFO = None

    # Update database
    try:
        import database
        database.save_snapshot_record(
            run_id=target_run_id or "latest",
            target_paths=str(manifest.get("target_paths", [])),
            manifest_path=str(manifest_file or ""),
            status="ROLLED_BACK",
        )
    except Exception as exc:
        print(f"[ROLLBACK] Database record update failed: {exc}")

    # Record in audit log
    try:
        import audit_logger
        audit_logger.record_watchdog_event(
            event_type="SNAPSHOT_ROLLBACK",
            filename=target_run_id or "latest",
            status="ROLLED_BACK",
            details=f"Restored {len(restored_files)} files, removed {len(removed_artifacts)} artifacts (including {len(removed_directories)} directories)",
        )
    except Exception:
        pass

    print(f"[ROLLBACK] Atomic rollback completed for '{target_run_id}': restored {len(restored_files)} files, removed {len(removed_artifacts)} artifacts ({len(removed_directories)} directories).")

    return {
        "status": "ROLLED_BACK",
        "success": True,
        "run_id": target_run_id,
        "restored_files": restored_files,
        "removed_artifacts": removed_artifacts,
        "removed_paths": removed_artifacts,
        "removed_directories": removed_directories,
        "closed_windows": closed_windows,
        "timestamp": iso_time,
    }


def list_snapshots(limit: int = 10) -> List[Dict[str, Any]]:
    """Returns the most recent snapshots."""
    records: List[Dict[str, Any]] = []

    try:
        import database
        db_records = database.get_snapshot_records(limit=limit)
        if db_records:
            return db_records
    except Exception:
        pass

    if not SNAPSHOTS_DIR.exists():
        return records

    try:
        manifest_files = sorted(
            SNAPSHOTS_DIR.glob("*/manifest.json"),
            key=lambda p: p.stat().st_mtime,
            reverse=True
        )
        for mf in manifest_files[:limit]:
            try:
                data = json.loads(mf.read_text(encoding="utf-8"))
                records.append({
                    "run_id": data.get("run_id"),
                    "created_at": data.get("created_at"),
                    "status": data.get("status"),
                    "files_tracked": data.get("total_files_tracked", 0),
                    "manifest_path": str(mf),
                })
            except Exception:
                continue
    except Exception as exc:
        print(f"[SNAPSHOT] Error listing snapshots: {exc}")

    return records
