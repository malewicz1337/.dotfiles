function copy_commandline_to_clipboard
    commandline --current-buffer | fish_clipboard_copy
    commandline --function repaint
end
