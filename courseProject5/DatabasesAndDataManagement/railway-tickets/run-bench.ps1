param([ValidateSet("suite", "1m")][string]$Mode = "suite")

# Запуск бенчмарка без IntelliJ: тот же класс, тот же classpath.
# В PowerShell 5.1 аргументы вида -Dstdout.encoding=... надо передавать в кавычках,
# иначе оболочка режет их по точке.
$env:JAVA_HOME = "C:\Program Files\Java\jdk-21.0.10"
$env:Path = "$env:JAVA_HOME\bin;" + $env:Path
Set-Location -LiteralPath $PSScriptRoot

$cp = "target\classes;" + ((Get-Content -LiteralPath "cp.txt" -Raw).Trim())
$java = Join-Path $env:JAVA_HOME "bin\java.exe"

if ($Mode -eq "1m") {
    $bench = @("--suite=true", "--repeats=1", "--scales=1000000", "--out=bench-1m.csv")
} else {
    $bench = @("--suite=true", "--repeats=3", "--scales=1000,10000,100000", "--out=bench-suite.csv")
}

& $java -Xmx2g "-Dstdout.encoding=UTF-8" "-Dstderr.encoding=UTF-8" -cp $cp `
    ru.pgups.railway.bench.BenchMain @bench
exit $LASTEXITCODE
