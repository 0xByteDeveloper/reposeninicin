# v501 filtre2 - bellek havuzundan heap bolgelerinin stringleri
$c = Get-Content 'C:\Users\Admib\Desktop\mobware_mt2\v501_bellek.txt'
$hepsi = @()
foreach ($on in @('19b','98000','20000','1e000','cf000')) {
  $d = $c | Where-Object { $_ -like "[$on*" }
  $hepsi += $d
}
Write-Output ("TOPLAM=" + $hepsi.Count)
$hepsi | ForEach-Object { Write-Output $_ }
Write-Output '=== FILTRE2 TAMAM ==='
