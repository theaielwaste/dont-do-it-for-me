# README demo, about 20 seconds.
# Regenerate from the repo root. Needs vhs (https://github.com/charmbracelet/vhs),
# ffmpeg, Google Chrome, and JetBrains Mono:
#   vhs assets/demo/ddifm-demo.tape

Output assets/demo/ddifm-demo.gif

Require python3

Set Shell "bash"
Set FontFamily "JetBrains Mono"
Set FontSize 28
Set Width 1560
Set Height 620
Set Padding 40
Set LineHeight 1.35
Set Theme "Catppuccin Mocha"
Set Framerate 12
Set TypingSpeed 42ms
Set CursorBlink false

# Launch the scripted chat off-camera, after a clear, so the GIF starts at the prompt.
Hide
Type "clear && python3 assets/demo/chat_demo.py"
Enter
Sleep 500ms
Show

Sleep 1.2s
Type "how do I delete the word under my cursor in neovim? just tell me"
Sleep 450ms
Enter
Sleep 5.2s
Type "diw"
Sleep 350ms
Enter
Sleep 8s
