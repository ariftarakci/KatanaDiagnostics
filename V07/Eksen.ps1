#requires -Version 5.1
# R-02 V07 | Windows PowerShell | salt okunur, tek tur
$ErrorActionPreference = 'Stop'
$curlPath = (Get-Command curl.exe -CommandType Application | Select-Object -First 1).Source
$folder = Join-Path $HOME 'Katana'
[void][IO.Directory]::CreateDirectory($folder)
$file = Join-Path $folder ('R02_V07_' + (Get-Date -Format 'yyyyMMdd_HHmmss_fff') + '.txt')
function Read-Field([int]$axis, [string]$key) {
    $name = if ($key -eq 'DRIVE') { "DRIVE_${axis}_BOTH" } else { "${key}_$axis" }
    $url = "http://192.168.1.9/cgi-bin/readVal.exe?$name"
    $raw = & $curlPath -q --noproxy '*' --silent --connect-timeout 2 --max-time 3 --max-filesize 512 --header 'Cache-Control: no-cache' --write-out '|%{http_code}' $url
    if ($LASTEXITCODE -ne 0) { throw "$name curl=$LASTEXITCODE" }
    $text = ($raw -join ' ').Trim()
    if ($text -notmatch '^([^<>\x00-\x1F|]{1,256})\|200$') { throw "$name gecersiz HTTP yaniti" }
    $value = $Matches[1].Trim()
    if (!$value -or $value.StartsWith('!') -or ($key -eq 'HEARTBEAT' -and $value -notin @('0','1'))) {
        throw "$name gecersiz veri"
    }
    return $value
}
$keys = 'HEARTBEAT','AXIS_STATE','AXIS_ERROR','POSITION','VELOCITY','DRIVE','MOVEBUFFER_SIZE','MOVEBUFFER_MAXSIZE','MOVEBUFFER_ERROR'
$rows = @()
$writer = [IO.StreamWriter]::new($file, $false, [Text.Encoding]::UTF8)
$writer.AutoFlush = $true
try {
    Write-Host "R-02 V07 | Sirali okuma, hareket izni vermez. Rapor: $file"
    $writer.WriteLine('R-02 V07 | 192.168.1.9 | Sirali HTTP okumasi. HB=0 ise degerler eski veya gecersiz olabilir.')
    $writer.WriteLine('Alt16: POSITION ikinci sayisinin isaretli 16 bit karsiligi. KNI olcumu degildir.')
    foreach ($i in 1..6) {
        $d = @{}
        $writer.WriteLine("===== E$i =====")
        foreach ($key in $keys) {
            $d[$key] = Read-Field $i $key
            $writer.WriteLine(('{0:o} {1} = {2}' -f [DateTimeOffset]::Now,$key,$d[$key]))
            Start-Sleep -Milliseconds 200
        }
        $low = '?'
        if ($d.POSITION -match '^[-+]?\d+\s*/\s*([-+]?\d{1,10})\s*Enc$') {
            $low = [long]$Matches[1] -band 65535
            if ($low -ge 32768) { $low -= 65536 }
        }
        $writer.WriteLine("Alt16 = $low")
        $rows += [pscustomobject]@{E=$i; HB=$d.HEARTBEAT; Durum=$d.AXIS_STATE; Hata=$d.AXIS_ERROR; Konum=$d.POSITION; Alt16=$low}
        Write-Host "E$i  HB=$($d.HEARTBEAT)  $($d.AXIS_STATE)"
    }
    $rows | Format-Table -AutoSize -Wrap
    $writer.WriteLine('6/6 tamamlandi')
} catch {
    $writer.WriteLine("Okuma durdu: $_")
    throw
} finally {
    $writer.Dispose()
}
