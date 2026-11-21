function brave-ru
    if test (uname) = Darwin
        open -na 'Brave Browser' --args --user-data-dir=/tmp/brave-ru --lang=ru --accept-lang=ru-RU,ru $argv
    else
        brave --user-data-dir=/tmp/brave-ru --lang=ru --accept-lang=ru-RU,ru $argv
    end
end
