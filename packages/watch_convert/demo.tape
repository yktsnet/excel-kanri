# VHS demo: watch_convert
# Generate: enter nix-shell at the repo root, then `vhs packages/watch_convert/demo.tape`
# Requires: requirements.txt installed in .venv
# Shows: saves into a directory are detected, rapid saves are debounced, and an
#        arbitrary command runs just once after things settle
# Note: app/ does the real conversion (the Gotenberg call). A self-contained exec
#       command shows only this module's part: detection and debouncing.
# Length rule: 10 s at most (Hide the setup, type long lines faster with Type@)

Output packages/watch_convert/demo.gif

Set FontSize 18
Set Width 1000
Set Height 500
Set Theme "Catppuccin Mocha"
Set TypingSpeed 20ms

Hide
Type "alias py=.venv/bin/python; mkdir -p shared && rm -f shared/*.xlsx"
Enter
Type "clear"
Enter
Show

Type "# 保存を検知し、静定後に1回だけ実行する"
Enter
Sleep 500ms

Type@12ms "py -m packages.watch_convert shared --exec 'echo converted: {src}' --debounce 1 &"
Enter
Sleep 900ms

Type "touch shared/report.xlsx"
Enter
Sleep 1900ms

Type@15ms "for i in 1 2 3; do touch shared/report.xlsx; sleep 0.2; done"
Enter
Sleep 2400ms
