### PowerShell

Do not overwrite `$PROFILE`. Print `$PROFILE` and `Test-Path $PROFILE` first. If the file exists, they copy it aside before any edit, and they type the edit.

Do not change execution policy as part of setup. They may read it with `Get-ExecutionPolicy -List`. Changing it is guarded.

Do not write the registry to "set up" PowerShell. Practice stays in a directory under `$env:TEMP`.

Windows PowerShell 5.1 (`powershell`) and PowerShell 7 (`pwsh`) both count. Say which one `Get-Host` reports. Do not install the other for them unless they asked, and then they run the installer they chose.
