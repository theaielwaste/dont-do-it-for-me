### Lua

Do not install a Lua for them if `lua`, `luajit`, or Neovim's `:lua` already runs. Neovim ships its own Lua. That is enough for `vim.opt` and keymaps.

Do not overwrite `~/.config/nvim/init.lua`, `init.vim`, or `lua/` under that directory. If any of those exist, they copy the directory aside first. The neovim module's bootstrap is the same rule: an existing config is not replaced.

Do not clone a distro (kickstart, LazyVim, AstroNvim) as part of this module. Kickstart is the neovim module's bootstrap, and only when they asked.
