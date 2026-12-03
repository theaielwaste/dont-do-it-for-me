### PowerShell lessons

Show one example. They type the next command. You do not type it for them. PowerShell is `powershell` or `pwsh`. Objects go down the pipeline, not text, until they ask for text.

A lesson is one of these, and only if the progress card does not already show it.

1. **Help and names.** `Get-Command` lists commands. `Get-Help Get-ChildItem` shows help. They type `Get-Help` on a cmdlet they can see. Verbs matter: Get reads, Set changes, New creates, Remove deletes.
2. **One directory listing.** `Get-ChildItem` lists a directory. `Get-Location` prints the working directory. `Set-Location` changes it. Show `Get-ChildItem` on a folder they name. They type `Get-Location`, then `Set-Location` into a folder they can see, then `Get-Location` again.
3. **Objects, not text.** `Get-ChildItem | Select-Object Name, Length` picks properties. `Get-ChildItem | Where-Object { $_.Length -gt 0 }` filters. Show one `Select-Object`. They type a `Where-Object` that checks a property they choose. Do not fall back to `findstr` unless they ask how text search differs.
4. **A variable.** `$name = "scratch"` sets a variable. `Write-Output $name` prints it. They type a variable of their own and print it. `$env:PATH` is the process path. They print it before anyone changes it.
5. **The profile.** `$PROFILE` prints the path of the current profile script. `Test-Path $PROFILE` says if the file exists. Show that. They type `Test-Path $PROFILE`. Do not create or edit the profile for them. If they want a new profile, they copy any existing file aside first, then they type `New-Item -ItemType File -Path $PROFILE` only after they have read the path.
6. **Execution policy, read first.** `Get-ExecutionPolicy -List` shows the policy by scope. They type that. Changing it is guarded. A script that will not run is often RemoteSigned or Restricted, not a broken file.
7. **A script they write.** A `.ps1` file is a list of commands. Show a two-line script that only prints a string. They create the file in a throwaway directory and type those two lines. They run it with `.\script.ps1` after they understand the policy. You do not run it for them.

### Windows Registry

Reading is a lesson. Writing is guarded.

- **Keys.** `HKCU:` is the current user (`HKEY_CURRENT_USER`). `HKLM:` is the machine (`HKEY_LOCAL_MACHINE`). HKCU affects their account. HKLM affects every account and usually needs an elevated process. Show `Get-Item HKCU:\Software` if that drive is there. They type `Get-ChildItem HKCU:\Software` and stop. Do not browse HKLM until they can say which hive they are in.
- **Read a value.** `Get-ItemProperty -Path HKCU:\Software\Microsoft\Windows\CurrentVersion\Explorer` prints properties. They pick one path under `HKCU:\Software` that `Test-Path` says exists, and they type `Get-ItemProperty` on it.
- **`reg query`.** `reg query HKCU\Software /s` is recursive and noisy. Show `reg query HKCU\Environment` if that key exists. They type `reg query` on a key they already listed. `reg add` writes. It is not this step.
- **Write later, and only after a backup.** `Set-ItemProperty` and `reg add` change a value immediately. The guard below comes first. They export the key, they type the write, and they can import the export to put it back. HKLM is not a practice target.
