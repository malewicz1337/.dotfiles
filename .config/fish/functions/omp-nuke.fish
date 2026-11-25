function omp-nuke --description 'Stop all OMP-managed project and global services'
    command python3 -I -c '
import json
import subprocess
import sys

try:
    listing = subprocess.run(
        ["omp", "ps", "--all", "--json"], check=True, stdout=subprocess.PIPE, text=True
    )
    reports = json.loads(listing.stdout)["reports"]
    failed = False
    stopped = 0
    for report in reports:
        scope = report["scope"]
        if scope["kind"] == "project":
            location = scope["dir"]
            target = ["--dir", location]
        elif scope["kind"] == "global":
            location = "global"
            target = ["--all"]
        elif scope["kind"] == "session":
            continue
        else:
            raise ValueError("Unknown OMP service scope: " + scope["kind"])
        for unit in report["units"]:
            if not unit["supervised"] or unit["state"] in ("exited", "failed"):
                continue
            unit_id = unit["id"]
            print("Stopping {} [{}] ({})".format(unit["label"], unit_id, location), flush=True)
            result = subprocess.run(["omp", "ps", "stop", unit_id, *target])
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
