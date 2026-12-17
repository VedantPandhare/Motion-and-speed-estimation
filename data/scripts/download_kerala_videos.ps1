param([Parameter(Mandatory=$true)][string]$Contact)
# Downloads the 17 Kerala snake boat race videos (all CC BY-SA 4.0) from Wikimedia Commons
# into Desktop\Boat race videos\01 Snake boat races (Kerala). Safe to re-run: skips finished files.
$dir = Join-Path ([Environment]::GetFolderPath("Desktop")) "Boat race videos\01 Snake boat races (Kerala)"
New-Item -ItemType Directory -Force -Path $dir | Out-Null
$ProgressPreference = "SilentlyContinue"
# Wikimedia requires scripts to identify themselves with contact info, or they get HTTP 429.
$ua = "BoatSpeedDatasetCollector/1.1 (personal computer-vision research; contact: $Contact) PowerShell"
$videos = @(
  @("70th Nehru Trophy Boat Race Heats.webm", "https://upload.wikimedia.org/wikipedia/commons/4/44/70th_Nehru_Trophy_Boat_Race_Heats.webm"),
  @("70th Nehru trophy Snake Boat Race.webm", "https://upload.wikimedia.org/wikipedia/commons/8/85/70th_Nehru_trophy_Snake_Boat_Race.webm"),
  @("Chundan Heats Nehru Trophy.webm", "https://upload.wikimedia.org/wikipedia/commons/f/fc/Chundan_Heats_Nehru_Trophy.webm"),
  @("NTBR26 -Heats4.webm", "https://upload.wikimedia.org/wikipedia/commons/7/7d/NTBR26_-Heats4.webm"),
  @("NTBR26-Snakeboat Heats3.webm", "https://upload.wikimedia.org/wikipedia/commons/9/99/NTBR26-Snakeboat_Heats3.webm"),
  @("Nehru Trophy Boat Race - നെഹ്‌റു ട്രോഫി വള്ളംകളി - Wiki Loves Onam 2024.webm", "https://upload.wikimedia.org/wikipedia/commons/7/72/Nehru_Trophy_Boat_Race_-_%E0%B4%A8%E0%B5%86%E0%B4%B9%E0%B5%8D%E2%80%8C%E0%B4%B1%E0%B5%81_%E0%B4%9F%E0%B5%8D%E0%B4%B0%E0%B5%8B%E0%B4%AB%E0%B4%BF_%E0%B4%B5%E0%B4%B3%E0%B5%8D%E0%B4%B3%E0%B4%82%E0%B4%95%E0%B4%B3%E0%B4%BF_-_Wiki_Loves_Onam_2024.webm"),
  @("NehruTrophy24Heats3Chundan.webm", "https://upload.wikimedia.org/wikipedia/commons/c/c5/NehruTrophy24Heats3Chundan.webm"),
  @("NehruTrophyBoatRaceIruttukuthiAGradeFinal2025.webm", "https://upload.wikimedia.org/wikipedia/commons/6/67/NehruTrophyBoatRaceIruttukuthiAGradeFinal2025.webm"),
  @("NehruTrophyVeppuAGradeFinal25.webm", "https://upload.wikimedia.org/wikipedia/commons/9/97/NehruTrophyVeppuAGradeFinal25.webm"),
  @("Nehrutrophy24heats5.webm", "https://upload.wikimedia.org/wikipedia/commons/5/5a/Nehrutrophy24heats5.webm"),
  @("Nehrutrophyboatrace25.webm", "https://upload.wikimedia.org/wikipedia/commons/e/e2/Nehrutrophyboatrace25.webm"),
  @("Night view from Punnamada Lake.webm", "https://upload.wikimedia.org/wikipedia/commons/6/69/Night_view_from_Punnamada_Lake.webm"),
  @("Pre-Race View from Kayalkurishadi -NTBR.webm", "https://upload.wikimedia.org/wikipedia/commons/7/7d/Pre-Race_View_from_Kayalkurishadi_-NTBR.webm"),
  @("Punnamada Nehru Trophy Boat Race.webm", "https://upload.wikimedia.org/wikipedia/commons/3/3a/Punnamada_Nehru_Trophy_Boat_Race.webm"),
  @("Snakeboatrowing.webm", "https://upload.wikimedia.org/wikipedia/commons/d/db/Snakeboatrowing.webm"),
  @("Veppvallamntbr24.webm", "https://upload.wikimedia.org/wikipedia/commons/9/90/Veppvallamntbr24.webm"),
  @("ചുരുളൻ വള്ളം.webm", "https://upload.wikimedia.org/wikipedia/commons/1/13/%E0%B4%9A%E0%B5%81%E0%B4%B0%E0%B5%81%E0%B4%B3%E0%B5%BB_%E0%B4%B5%E0%B4%B3%E0%B5%8D%E0%B4%B3%E0%B4%82.webm")
)
$i = 0
foreach ($v in $videos) {
  $i++; $out = Join-Path $dir $v[0]
  if (Test-Path $out) { Write-Host "[$i/$($videos.Count)] already have $($v[0])"; continue }
  for ($try = 1; $try -le 8; $try++) {
    try {
      Write-Host "[$i/$($videos.Count)] downloading $($v[0]) ..."
      Invoke-WebRequest -Uri $v[1] -OutFile "$out.part" -UserAgent $ua
      Move-Item "$out.part" $out -Force; break
    } catch {
      $wait = 120 * $try
      try { $ra = [int]$_.Exception.Response.Headers["Retry-After"]; if ($ra -gt $wait) { $wait = $ra + 5 } } catch {}
      Write-Host "  failed ($($_.Exception.Message)), waiting $wait s (try $try of 8)"
      Remove-Item "$out.part" -ErrorAction SilentlyContinue
      Start-Sleep $wait
    }
  }
  Start-Sleep 20
}
Write-Host "Done. Videos are in $dir"
explorer $dir
