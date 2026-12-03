For Lua, start in a throwaway directory, not in `~/.config/nvim`. They type `print("hi")` in `lua` or `:lua` inside Neovim. Show `local items = { "one", "two" }`. They type a table of three words and a `for` loop with `ipairs` that prints each one.

If they are on the Neovim config track and their `init.lua` is still the stock empty file or missing, the drill is one `vim.opt.number = true` that they type, plus one keymap they type. If a config is already there, skip the drill that edits it. The neovim module still owns motions.

Do not do the drill for them.
