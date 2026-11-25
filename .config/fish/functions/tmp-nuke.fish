function tmp-nuke --description 'Preview and delete eligible user-owned /tmp entries'
    command python3 -I -c '
import os
import stat
import sys
from contextlib import contextmanager

TMP = os.path.realpath("/tmp")
DIRECTORY = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
UID = os.getuid()
RUNTIME = os.environ.get("XDG_RUNTIME_DIR")
if RUNTIME:
    RUNTIME = os.path.realpath(RUNTIME)
RUNTIME_NAMES = {".X11-unix", ".XIM-unix", ".ICE-unix", ".font-unix", ".Test-unix",
                 "omp-remote-edit"}
RUNTIME_PREFIXES = ("omp-python-runner-", "omp-shell-snapshots-", "org.chromium.Chromium.",
                    "com.apple.launchd.", "systemd-private-", "ssh-", "tmux-", "gpg-", "pulse-", "runtime-")

class Skipped(Exception):
    pass

@contextmanager
def opened(parent, name, flags):
    fd = os.open(name, flags, dir_fd=parent)
    try:
        yield fd
    finally:
        os.close(fd)

def mount_id(fd):
    if sys.platform != "linux":
        return os.fstat(fd).st_dev
    # Device numbers alone do not distinguish bind mounts.
    with open(f"/proc/self/fdinfo/{fd}", "rb") as info:
        for line in info:
            if line.startswith(b"mnt_id:"):
                return int(line.split()[1])
    raise OSError("mount ID unavailable")

def entry_info(parent, name, path, mount):
    if sys.platform == "linux":
        with opened(parent, name, os.O_PATH | os.O_NOFOLLOW) as fd:
            info = os.fstat(fd)
            entry_mount = mount_id(fd)
    else:
        info = os.stat(name, dir_fd=parent, follow_symlinks=False)
        entry_mount = info.st_dev
    if info.st_uid != UID:
        raise Skipped(f"foreign owner at {path!a}")
    if entry_mount != mount:
        raise Skipped(f"mount at {path!a}")
    if stat.S_ISSOCK(info.st_mode):
        raise Skipped(f"socket at {path!a}")
    if stat.S_ISDIR(info.st_mode) and (path == RUNTIME or name in RUNTIME_NAMES or name.startswith(RUNTIME_PREFIXES)):
        raise Skipped(f"runtime directory at {path!a}")
    return info

def stamp(info):
    stable = (info.st_ino, info.st_mode, info.st_uid, info.st_gid, info.st_size, info.st_mtime_ns)
    return (stable, info.st_nlink, info.st_ctime_ns)

def matches(original, current, unlinked):
    if original not in unlinked:
        return original == current
    # Unlinking an approved alias changes ctime and link count on the remaining aliases.
    before, old_links, _ = original
    after, new_links, _ = current
    return before == after and old_links - new_links == unlinked[original]

def walk(parent, name, path, mount, inventory, operation, unlinked):
    info = entry_info(parent, name, path, mount)
    current = stamp(info)
    if operation == "preview":
        inventory[path] = current
    elif not matches(inventory.get(path), current, unlinked):
        raise Skipped(f"entry changed since preview at {path!a}")

    if stat.S_ISDIR(info.st_mode):
        with opened(parent, name, DIRECTORY) as fd:
            if stamp(os.fstat(fd)) != current or mount_id(fd) != mount:
                raise Skipped(f"directory replaced at {path!a}")
            for child in os.listdir(fd):
                walk(fd, child, path + "/" + child, mount, inventory, operation, unlinked)
            if operation == "delete":
                # Removing children changes ctime. The open descriptor still pins this inode.
                if not os.path.samestat(info, entry_info(parent, name, path, mount)):
                    raise Skipped(f"directory replaced at {path!a}")
                os.rmdir(name, dir_fd=parent)
    elif operation == "delete":
        os.unlink(name, dir_fd=parent)
        if info.st_nlink > 1:
            original = inventory[path]
            unlinked[original] = unlinked.get(original, 0) + 1

def cleanup(root):
    mount = mount_id(root)
    candidates = {}
    unlinked = {}
    failed = False
    print("Eligible /tmp entries (including their contents):")
    for name in sorted(os.listdir(root)):
        path = os.path.join(TMP, name)
        try:
            inventory = {}
            walk(root, name, path, mount, inventory, "preview", unlinked)
            candidates[name] = inventory
            print(f"  {path!a}")
        except (Skipped, FileNotFoundError) as error:
            print(f"Skipped {path!a}: {error}", file=sys.stderr)
        except (OSError, RecursionError) as error:
            print(f"Error inspecting {path!a}: {error}", file=sys.stderr)
            failed = True
    if not candidates:
        print("Nothing eligible.")
        return int(failed)
    print("Close applications first; eligible files may still be in use.")
    try:
        confirmed = input("Type DELETE to continue: ") == "DELETE"
    except EOFError:
        confirmed = False
    if not confirmed:
        print("Cancelled.")
        return 1

    for name, inventory in candidates.items():
        path = os.path.join(TMP, name)
        try:
            walk(root, name, path, mount, inventory, "check", unlinked)
            walk(root, name, path, mount, inventory, "delete", unlinked)
        except (Skipped, FileNotFoundError) as error:
            print(f"Skipped {path!a}: {error}", file=sys.stderr)
        except (OSError, RecursionError) as error:
            print(f"Error deleting {path!a}: {error}", file=sys.stderr)
            failed = True
    return int(failed)

try:
    with opened(None, TMP, DIRECTORY) as root:
        sys.exit(cleanup(root))
except OSError as error:
    sys.exit("tmp-nuke: " + str(error))
'
end
