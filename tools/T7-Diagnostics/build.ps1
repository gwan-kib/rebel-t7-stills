$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
$compiler = "$env:windir\Microsoft.NET\Framework64\v4.0.30319\csc.exe"
function Invoke-T7Compiler {
    & $compiler /nologo /platform:x64 /optimize+ @args
    if ($LASTEXITCODE) { throw 'Compilation failed' }
}
New-Item -ItemType Directory -Force bin | Out-Null
Push-Location bin
try {
    Invoke-T7Compiler ..\src\Generate.cs
    .\Generate.exe | Out-Null
    if ($LASTEXITCODE) { throw 'Windows Portable Device type libraries missing' }
} finally { Pop-Location }
Invoke-T7Compiler /out:bin\Reader.exe /r:bin\Types.dll /r:bin\Devices.dll /r:System.Web.Extensions.dll src\Reader.cs
Invoke-T7Compiler /out:bin\Wia.exe /r:System.Web.Extensions.dll /r:Microsoft.CSharp.dll src\Wia.cs
Invoke-T7Compiler /target:winexe /out:T7-Diagnostics.exe /r:System.Windows.Forms.dll src\Launcher.cs
if (!(Test-Path runtime\pythonw.exe)) {
    & ..\rebel-t7-stills\.venv\Scripts\python.exe runtime.py
    if ($LASTEXITCODE) { throw 'See README for Python setup' }
}
