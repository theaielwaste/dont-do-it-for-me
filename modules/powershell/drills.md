For PowerShell, use a throwaway directory. They type `New-Item -ItemType Directory` on a path under `$env:TEMP`, then `Set-Location` there, then `Get-Location`. Never use their profile or the registry for the drill.

Show `Set-Content -Path note.txt -Value "one"`. They type `Set-Content` for a second file, then `Get-ChildItem | Select-Object Name`. Then they type `Get-Content` on the file they just wrote.

Do not do the drill for them. `Remove-Item -Recurse -Force`, any registry write, and `Set-ExecutionPolicy` still stop first.
