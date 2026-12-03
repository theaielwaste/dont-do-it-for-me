### Neovim lessons

A Neovim lesson is a motion or a config change they have not already practiced. You cannot see their Neovim. Do not pretend you checked the editor.

On a Neovim drill or a Neovim lesson, if the card does not show `hjkl`, `gg` and `G`, or yank, paste, and the clipboard, include those commands before a harder motion. `h` `j` `k` `l` move left, down, up, and right. `gg` goes to the first line, `G` to the last. Yank is `y` plus a motion (`yy` yanks a line). Paste is `p`. On WSL, copying text out of Neovim belongs in that clipboard step. `clip.exe` sends text to the Windows clipboard. `win32yank` can copy and paste. Do not write those lines into their config unless they asked.

When you show an example, `ciw` is change inner word (`c` + `iw`). A count is `[count]{motion}`, as in `2dw`. `.` repeats the last change.
