param(
    [Parameter(Mandatory=$true)][string]$StoryPath,
    [Parameter(Mandatory=$true)][string]$OutDir
)

# Generates Gelap Gulita vertical UI header + 8 crisp serif subtitles for one episode
Add-Type -AssemblyName System.Drawing

$story = Get-Content $StoryPath -Raw -Encoding UTF8 | ConvertFrom-Json
New-Item -ItemType Directory -Force -Path $OutDir | Out-Null

$W = [int]$story.resolution[0]
$H = [int]$story.resolution[1]

function New-Canvas([int]$w = $W, [int]$h = $H) {
    $bmp = New-Object System.Drawing.Bitmap($w, $h, [System.Drawing.Imaging.PixelFormat]::Format32bppArgb)
    $g = [System.Drawing.Graphics]::FromImage($bmp)
    $g.SmoothingMode = [System.Drawing.Drawing2D.SmoothingMode]::AntiAlias
    $g.InterpolationMode = [System.Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
    $g.PixelOffsetMode = [System.Drawing.Drawing2D.PixelOffsetMode]::HighQuality
    $g.TextRenderingHint = [System.Drawing.Text.TextRenderingHint]::AntiAliasGridFit
    $g.Clear([System.Drawing.Color]::Transparent)
    return @($bmp, $g)
}

function Save-Canvas($bmp, $g, [string]$name) {
    $bmp.Save((Join-Path $OutDir $name), [System.Drawing.Imaging.ImageFormat]::Png)
    $g.Dispose(); $bmp.Dispose()
}

# 1. Header + top/bottom dark vignette with Gelap Gulita branding
$bmp, $g = New-Canvas
$topVig = New-Object System.Drawing.Drawing2D.LinearGradientBrush(
    (New-Object System.Drawing.Rectangle(0, 0, $W, 390)),
    [System.Drawing.Color]::FromArgb(230, 4, 4, 4),
    [System.Drawing.Color]::FromArgb(0, 4, 4, 4),
    90.0
)
$g.FillRectangle($topVig, 0, 0, $W, 390); $topVig.Dispose()

$botVig = New-Object System.Drawing.Drawing2D.LinearGradientBrush(
    (New-Object System.Drawing.Rectangle(0, 1240, $W, 680)),
    [System.Drawing.Color]::FromArgb(0, 4, 4, 4),
    [System.Drawing.Color]::FromArgb(245, 4, 4, 4),
    90.0
)
$g.FillRectangle($botVig, 0, 1240, $W, 680); $botVig.Dispose()

$sfCenter = New-Object System.Drawing.StringFormat
$sfCenter.Alignment = [System.Drawing.StringAlignment]::Center

$titleText = $story.title
$titleSize = if ($titleText.Length -gt 28) { 21 } elseif ($titleText.Length -gt 22) { 23 } else { 25 }
$spacedTitle = ($titleText.ToCharArray() -join " ")
if ($spacedTitle.Length -gt 48) { $spacedTitle = $titleText }

$titleFont  = New-Object System.Drawing.Font("Georgia", $titleSize, [System.Drawing.FontStyle]::Regular)
$tagFont    = New-Object System.Drawing.Font("Segoe UI", 15, [System.Drawing.FontStyle]::Regular)
$handleFont = New-Object System.Drawing.Font("Georgia", 15, [System.Drawing.FontStyle]::Italic)

$titleBrush  = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(232, 232, 202, 152))
$tagBrush    = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(175, 212, 200, 180))
$handleBrush = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(165, 224, 188, 124))

$titleRect = New-Object System.Drawing.RectangleF(50, 108, ($W - 100), 90)
$g.DrawString($spacedTitle, $titleFont, $titleBrush, $titleRect, $sfCenter)
$g.DrawString($story.subtitle_tag, $tagFont, $tagBrush, ($W / 2.0), 178, $sfCenter)
$g.DrawString(("GELAP GULITA  ·  " + $story.handle), $handleFont, $handleBrush, ($W / 2.0), 214, $sfCenter)

$titleFont.Dispose(); $tagFont.Dispose(); $handleFont.Dispose()
$titleBrush.Dispose(); $tagBrush.Dispose(); $handleBrush.Dispose(); $sfCenter.Dispose()
Save-Canvas $bmp $g "overlay_header.png"

# 2. All 8 synced serif subtitles
function Save-Subtitle([string]$fileName, [string]$speaker, [string]$text, [bool]$isDialogue) {
    $bmp, $g = New-Canvas
    $sf = New-Object System.Drawing.StringFormat
    $sf.Alignment = [System.Drawing.StringAlignment]::Center

    $subSize = if ($text.Length -gt 125) { 27 } else { 29 }
    $subFont = New-Object System.Drawing.Font("Georgia", $subSize, [System.Drawing.FontStyle]::Regular)
    $spkFont = New-Object System.Drawing.Font("Georgia", 19, [System.Drawing.FontStyle]::Bold)
    $shadowBrush = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(235, 0, 0, 0))

    $yBase = 1395
    if ($speaker -ne "") {
        $spkBrush = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(240, 238, 188, 98))
        $g.DrawString($speaker, $spkFont, $shadowBrush, ($W / 2.0 + 2), ($yBase - 46 + 2), $sf)
        $g.DrawString($speaker, $spkFont, $spkBrush, ($W / 2.0), ($yBase - 46), $sf)
        $spkBrush.Dispose()
    }

    $txtColor = if ($isDialogue) {
        [System.Drawing.Color]::FromArgb(255, 248, 214, 132)
    } else {
        [System.Drawing.Color]::FromArgb(255, 246, 243, 236)
    }
    $txtBrush = New-Object System.Drawing.SolidBrush($txtColor)
    $rectShadow = New-Object System.Drawing.RectangleF(77, ($yBase + 3), ($W - 150), 390)
    $rectText   = New-Object System.Drawing.RectangleF(75, $yBase, ($W - 150), 390)
    $g.DrawString($text, $subFont, $shadowBrush, $rectShadow, $sf)
    $g.DrawString($text, $subFont, $txtBrush, $rectText, $sf)

    $subFont.Dispose(); $spkFont.Dispose(); $shadowBrush.Dispose(); $txtBrush.Dispose(); $sf.Dispose()
    Save-Canvas $bmp $g $fileName
}

foreach ($shot in $story.shots) {
    Save-Subtitle ("sub_shot{0:D2}.png" -f [int]$shot.id) $shot.speaker $shot.text ($shot.role -eq "dialogue")
}
