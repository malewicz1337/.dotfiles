function tmp-nuke --description 'Delete your /tmp contents after confirmation; may disrupt running apps'
    set -l owner_uid (command id -u)
    or return

    echo 'This deletes all your user-owned /tmp contents, including active files.'
    echo 'Close applications first. Running OMP sessions may break.'
    read -l -P 'Type DELETE to continue: ' confirmation
    or return 1
    if test "$confirmation" != DELETE
        echo 'Cancelled.'
        return 1
    end

    command find -P /tmp -xdev -depth -mindepth 1 -user "$owner_uid" -delete
end
