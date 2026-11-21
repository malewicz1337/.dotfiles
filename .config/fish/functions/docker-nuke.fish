function docker-nuke
    set -l containers (docker ps -q)
    or return
    if set -q containers[1]
        docker stop $containers
        or return
    end

    docker system prune -a --volumes -f
    and docker builder prune -a -f
    and docker volume prune -a -f
end
