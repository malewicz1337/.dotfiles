function pwr --description 'Show or switch the Linux platform power profile'
    set -l profile /sys/firmware/acpi/platform_profile
    if not test -r $profile
        echo 'pwr: platform profiles are unavailable on this system' >&2
        return 1
    end
    if not set -q argv[1]
        command cat $profile
        return
    end

    read -l -a choices < "$profile"_choices
    if set -q argv[2]; or not contains -- $argv[1] $choices
        printf 'Usage: pwr [%s]\n' (string join '|' $choices) >&2
        return 2
    end
    printf '%s\n' $argv[1] | sudo tee $profile
end
