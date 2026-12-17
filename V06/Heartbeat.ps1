#requires -Version 5.1
# R-02 | Windows PowerShell | .\Heartbeat.ps1 -Rounds 30
# Sabit hedef. Sadece 6 adet HTTP GET adresi. Hareket izni vermez.
param([ValidateRange(1,300)][int]$Rounds = 30)
$ErrorActionPreference = 'Stop'
$curlPath = (Get-Command curl.exe -CommandType Application | Select-Object -First 1).Source
function Read-Heartbeat([ValidateRange(1,6)][int]$Axis) {
    $url = "http://192.168.1.9/cgi-bin/readVal.exe?HEARTBEAT_$Axis"
    $result = & $curlPath -q --noproxy '*' --silent --connect-timeout 1 --max-time 2 --max-filesize 128 --header 'Cache-Control: no-cache' --write-out '|%{http_code}' $url
    if ($LASTEXITCODE -ne 0) { return "CURL_$LASTEXITCODE" }
    $body = $result -join [Environment]::NewLine
    if ($body -match '\A\s*([01])\s*\|200\z') { return $Matches[1] }
    if ($body -match '\|([0-9]{3})\z' -and $Matches[1] -ne '200') { return "HTTP_$($Matches[1])" }
    return 'INVALID'
}
$dir = Join-Path $PSScriptRoot 'kayitlar'
[void][IO.Directory]::CreateDirectory($dir)
$path = Join-Path $dir ('R02_HB_' + (Get-Date -Format 'yyyyMMdd_HHmmss_fff') + '.csv')
$writer = [IO.StreamWriter]::new($path, $false, [Text.Encoding]::UTF8)
$writer.AutoFlush = $true
$counts = @{ '0'=0; '1'=0; '?'=0 }
$changes = 0
$previous = '?'
try {
    $writer.WriteLine('Tur;Zaman;Eksen;Heartbeat;Sonuc')
    Write-Host "R-02  |  V06  |  192.168.1.9  |  Salt okunur"
    Write-Host "1 = var   0 = yok   ? = okunamadi   - = sorgulanmadi"
    Write-Host "Her satir sirali bir turdur. Hareket izni vermez. Ctrl+C durdurur."
    Write-Host "CSV: $path"
    for ($round=1; $round -le $Rounds; $round++) {
        $row = @('-', '-', '-', '-', '-', '-')
        $failed = $false
        Write-Host ("{0,3}  {1}  " -f $round,(Get-Date -Format 'HH:mm:ss')) -NoNewline
        foreach ($axis in 1..6) {
            $result = Read-Heartbeat $axis
            $stamp = [DateTimeOffset]::Now.ToString('o')
            if ($result -in @('0','1')) {
                $value = $result
                $status = 'OK'
            } else {
                $value = '?'
                $status = $result
                $failed = $true
            }
            $writer.WriteLine("$round;$stamp;$axis;$value;$status")
            $row[$axis-1] = $value
            if ($axis -eq 1) {
                $counts[$value]++
                if ($previous -ne '?' -and $value -ne '?' -and $value -ne $previous) { $changes++ }
                $previous = $value
            }
            if ($failed) { break }
            if ($axis -lt 6) { Start-Sleep -Milliseconds 100 }
        }
        foreach ($i in 1..6) {
            $v = $row[$i-1]
            $color = if ($v -eq '1') {'Green'} elseif ($v -eq '0') {'Red'} else {'Yellow'}
            Write-Host "E$i=$v  " -ForegroundColor $color -NoNewline
        }
        Write-Host ''
        if ($failed) { Write-Host "Okuma durdu: $status" -ForegroundColor Yellow; break }
        if ($round -lt $Rounds) { Start-Sleep -Milliseconds 1500 }
    }
} finally {
    $writer.Dispose()
    Write-Host ("E1 | Var: {0}  Yok: {1}  Bilinmiyor: {2}  Degisim: {3}" -f $counts['1'],$counts['0'],$counts['?'],$changes)
}
