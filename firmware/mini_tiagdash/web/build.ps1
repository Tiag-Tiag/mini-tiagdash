# Genere config_page.h (pour le sketch), simulateur.html et apercu_config.html a partir des fichiers de web/.
# A relancer apres chaque modification dans web/ :
#   powershell -ExecutionPolicy Bypass -File web\build.ps1
$ErrorActionPreference = 'Stop'
$web  = $PSScriptRoot
$root = Split-Path $web -Parent
$utf8 = New-Object System.Text.UTF8Encoding $false

function Read-WebFile($name) { [IO.File]::ReadAllText((Join-Path $web $name), $utf8).Trim() }

$css    = Read-WebFile 'cfg.css'
$body   = Read-WebFile 'cfg_body.html'
$js     = Read-WebFile 'cfg.js'
$rusefi = Read-WebFile 'default_config.json'     # preset rusEFI (uaEFI)
$maxx   = Read-WebFile 'preset_maxxecu.json'     # preset MaxxECU

$null = $rusefi | ConvertFrom-Json   # verifie que les JSON sont valides
$null = $maxx | ConvertFrom-Json

$presets = '<script>window.TD_PRESETS={rusefi:' + $rusefi + ',maxxecu:' + $maxx + '};</script>'

$page = '<!doctype html><html lang="fr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">' +
        '<title>Mini TiagDash</title><style>' + $css + '</style></head><body class="td-page">' + $body +
        $presets + '<script>' + $js + '</script></body></html>'

foreach ($s in @($page, $rusefi, $maxx)) { if ($s.Contains(')TDPAGE"') -or $s.Contains(')TDCFG"')) { throw 'Delimiteur de raw string present dans le contenu' } }

$h = "// Fichier genere par web/build.ps1 - ne pas modifier a la main.`n" +
     "#pragma once`n#include <pgmspace.h>`n`n" +
     "const char CONFIG_PAGE[] PROGMEM = R`"TDPAGE(" + $page + ")TDPAGE`";`n`n" +
     "const char CONFIG_RUSEFI[] PROGMEM = R`"TDCFG(" + $rusefi + ")TDCFG`";`n`n" +
     "const char CONFIG_MAXXECU[] PROGMEM = R`"TDCFG(" + $maxx + ")TDCFG`";`n"
[IO.File]::WriteAllText((Join-Path $root 'config_page.h'), $h, $utf8)

$sim = Read-WebFile 'sim_template.html'
$sim = $sim.Replace('{{CFG_CSS}}', $css).Replace('{{CFG_BODY}}', $body).Replace('{{DEFAULT_CFG}}', $rusefi).Replace('{{PRESETS}}', $presets).Replace('{{CFG_JS}}', $js)
[IO.File]::WriteAllText((Join-Path $root 'simulateur.html'), $sim, $utf8)

# Apercu de la page de config seule, avec une fausse API (valeurs de demo), pour la voir dans un navigateur.
$mock = '<script>(()=>{let cfg=' + $rusefi + ';const t0=Date.now();const ok=v=>new Promise(r=>setTimeout(()=>r(JSON.parse(JSON.stringify(v))),100));' +
        'const demo=[3200,96,0.62,92,38,3.4,104,13.9,13.1,3.2,3];' +
        'window.TD_API={get:()=>ok(cfg),save:c=>{cfg=c;return ok({ok:true})},reset:()=>ok(cfg),' +
        'live:()=>{const k=Math.sin((Date.now()-t0)/1500)*0.05;return ok({fps:212,page:0,can:true,vals:cfg.signals.map((s,i)=>i<demo.length?demo[i]*(1+k):null)})},' +
        'off:()=>ok({ok:true}),ledtest:()=>ok({ok:true})};})();</script>'
$preview = $page.Replace('<body class="td-page">', '<body class="td-page">' + $mock)
[IO.File]::WriteAllText((Join-Path $root 'apercu_config.html'), $preview, $utf8)

Write-Output ("config_page.h : {0} octets de page web" -f $utf8.GetByteCount($page))
Write-Output "simulateur.html et apercu_config.html : OK"
