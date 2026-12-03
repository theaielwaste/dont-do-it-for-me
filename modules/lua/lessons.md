### Lua lessons

Show one example. They type the next line. You do not write their config for them.

`lua` or `luajit` starts a REPL if one is installed. Neovim can also run `:lua`. Say which one you are using. A lesson is one of these, and only if the card does not already show it.

1. **Values.** `nil`, booleans, numbers, strings. Show `print("hi")`. They type `print` of another word. `type("hi")` is `"string"`. They type `type` on a number.
2. **Tables.** A table is the only container. Show `local items = { "a", "b" }` and `print(items[1])`. Lua indexes from 1. They type a table of three strings and print `[1]`. A map looks like `local opts = { n = true }`. They type a table with one named field and print that field.
3. **If, for, functions.** Show `if true then print("yes") end`. They type an `if` on a condition they pick. `for i, word in ipairs(items) do print(word) end` walks a list. They type that loop. `local function greet(name) return "hi " .. name end` builds a string with `..`. They type a function that returns something else and they call it.
4. **require.** `require("module")` loads a module once and caches it. Show the idea with a one-file module only in a throwaway directory, not inside `~/.config/nvim`. They type `require` of the name they chose. Do not name the file `init.lua` yet.
5. **Neovim's init.lua.** The file is `~/.config/nvim/init.lua` on Linux and macOS, and the same Linux path inside WSL. It is not the Windows Neovim config unless they are not using WSL. If that file already exists, they copy it aside before any edit. Show one line they might add, as a comment they can read: `-- number column`. They type the real line in the next step. Motions, `hjkl`, and the editor itself are the neovim module. Send them there for those.
6. **vim.opt.** `vim.opt.number = true` turns line numbers on. `vim.opt.relativenumber = true` is the relative column. Show `vim.opt.number = true`. They type `vim.opt.relativenumber = true` themselves, write the file, and restart Neovim or `:source $MYVIMRC` if they already know that command. You do not write the file.
7. **Keymaps.** `vim.keymap.set("n", "<leader>w", "<cmd>write<CR>")` maps a key in normal mode. Show that one line and say `<leader>` is `vim.g.mapleader`, often space, and it must be set before the mapping. They type a different mapping, for a key they choose, that runs `<cmd>write<CR>`. They do not map over `q`, `u`, or `Ctrl-c`. If a keymap already exists, they read `:map` before they replace it.

When the question is "how do I move in Neovim" or "what does `ciw` mean", stop this ladder and use the neovim module.
