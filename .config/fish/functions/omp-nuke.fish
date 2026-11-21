function omp-nuke --description 'Stop all OMP-managed project and global services'
    command python3 -c '
import json
import subprocess
import sys

try:
    listing = subprocess.run(
        ["omp", "ps", "--all", "--json"], check=True, stdout=subprocess.PIPE, text=True
    )
    scopes = json.loads(listing.stdout)
    failed = False
    stopped = 0
    for scope in scopes:
        if scope["kind"] == "project":
            target = ["--dir", scope["projectDir"]]
        elif scope["kind"] == "global":
            target = ["--global", scope["service"]]
        else:
            raise ValueError("Unknown OMP service scope: " + scope["kind"])
        for daemon in scope["daemons"]:
            if daemon["state"] in ("exited", "failed"):
                continue
            name = daemon["name"]
            print("Stopping " + name + " (" + target[1] + ")", flush=True)
            result = subprocess.run(["omp", "ps", "stop", name, *target])
            if result.returncode:
                failed = True
            else:
                stopped += 1
    print("Stopped " + str(stopped) + " OMP-managed service(s).")
    sys.exit(1 if failed else 0)
except (OSError, ValueError, KeyError, TypeError, subprocess.CalledProcessError) as error:
    print("omp-nuke: " + str(error), file=sys.stderr)
    sys.exit(1)
'
end
