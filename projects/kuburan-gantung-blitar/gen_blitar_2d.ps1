param(
    [Parameter(Mandatory=$true)][string]$ManifestPath,
    [Parameter(Mandatory=$true)][string]$StoryPath,
    [Parameter(Mandatory=$true)][string]$OutDir
)

Add-Type -AssemblyName System.Drawing

$story = Get-Content $StoryPath -Raw -Encoding UTF8 | ConvertFrom-Json
$manifest = Get-Content $ManifestPath -Raw -Encoding UTF8 | ConvertFrom-Json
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
    $g.Dispose()
    $bmp.Dispose()
}

function Draw-RadialGlow($g, [float]$cx, [float]$cy, [float]$rx, [float]$ry, $centerColor, $edgeColor) {
    $path = New-Object System.Drawing.Drawing2D.GraphicsPath
    $path.AddEllipse(($cx - $rx), ($cy - $ry), ($rx * 2), ($ry * 2))
    $brush = New-Object System.Drawing.Drawing2D.PathGradientBrush($path)
    $brush.CenterColor = $centerColor
    $brush.SurroundColors = @($edgeColor)
    $g.FillPath($brush, $path)
    $brush.Dispose()
    $path.Dispose()
}

# 1. Gnarled Javanese Kamboja (Frangipani) Cemetery Branch Framing
$bmp, $g = New-Canvas
$dark = [System.Drawing.Color]::FromArgb(255, 7, 6, 5)
$bBrush = New-Object System.Drawing.SolidBrush($dark)
function Draw-Branch($g, [float]$x0, [float]$y0, [float]$x1, [float]$y1, [float]$w) {
    $p = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(255, 7, 6, 5), $w)
    $p.StartCap = [System.Drawing.Drawing2D.LineCap]::Round
    $p.EndCap = [System.Drawing.Drawing2D.LineCap]::Round
    $g.DrawLine($p, $x0, $y0, $x1, $y1)
    $p.Dispose()
}
function Draw-LeafCluster($g, [float]$cx, [float]$cy, [float]$scale) {
    $angles = @(-140, -95, -45, 5, 55, 110)
    foreach ($a in $angles) {
        $rad = $a * [Math]::PI / 180.0
        $lx = $cx + [Math]::Cos($rad) * (46 * $scale)
        $ly = $cy + [Math]::Sin($rad) * (46 * $scale)
        $lp = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(255, 7, 6, 5), (14 * $scale))
        $lp.StartCap = [System.Drawing.Drawing2D.LineCap]::Round
        $lp.EndCap = [System.Drawing.Drawing2D.LineCap]::Round
        $g.DrawLine($lp, $cx, $cy, $lx, $ly)
        $lp.Dispose()
    }
}
# Left gnarled kamboja branch reaching into upper-left sky
Draw-Branch $g -20 560 155 410 34
Draw-Branch $g 155 410 310 345 20
Draw-Branch $g 155 410 225 270 18
Draw-Branch $g 310 345 410 370 11
Draw-LeafCluster $g 315 340 0.95
Draw-LeafCluster $g 225 268 0.90
Draw-LeafCluster $g 410 370 0.78
# Right gnarled kamboja branch framing upper-right corner
Draw-Branch $g 1100 500 925 360 32
Draw-Branch $g 925 360 770 305 18
Draw-Branch $g 925 360 850 230 16
Draw-LeafCluster $g 765 305 0.92
Draw-LeafCluster $g 850 230 0.85
$bBrush.Dispose()
Save-Canvas $bmp $g "kamboja_frame.png"

# 2. Mbah Darso Silhouette (Javanese Elder with Peci/Blangkon + Glowing Lantern)
$bmp, $g = New-Canvas 520 960
$sil = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 6, 5, 5))
# Head + Blangkon/Peci profile
$g.FillEllipse($sil, 195, 118, 86, 98)
$g.FillRectangle($sil, 192, 98, 92, 42)
$g.FillEllipse($sil, 175, 122, 34, 34) # Javanese blangkon mondolan back knot!
# Draped Javanese sarong + surjan silhouette
$body = New-Object System.Drawing.Drawing2D.GraphicsPath
$body.AddPolygon([System.Drawing.PointF[]]@(
    (New-Object System.Drawing.PointF(195, 212)),
    (New-Object System.Drawing.PointF(282, 212)),
    (New-Object System.Drawing.PointF(320, 325)),
    (New-Object System.Drawing.PointF(308, 920)),
    (New-Object System.Drawing.PointF(152, 920)),
    (New-Object System.Drawing.PointF(165, 315))
))
$g.FillPath($sil, $body); $body.Dispose()
# Outstretched arm holding hanging lantern
$armPen = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(255, 6, 5, 5), 26)
$armPen.StartCap = [System.Drawing.Drawing2D.LineCap]::Round
$armPen.EndCap = [System.Drawing.Drawing2D.LineCap]::Round
$g.DrawLine($armPen, 285, 295, 388, 365)
$armPen.Dispose()
# Hanging oil lantern + warm amber glow
$wirePen = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(255, 15, 12, 10), 4)
$g.DrawLine($wirePen, 388, 365, 388, 412)
$wirePen.Dispose()
Draw-RadialGlow $g 388 442 120 120 `
    ([System.Drawing.Color]::FromArgb(165, 255, 175, 65)) `
    ([System.Drawing.Color]::FromArgb(0, 255, 130, 30))
$g.FillRectangle($sil, 368, 408, 40, 12)
$g.FillRectangle($sil, 368, 464, 40, 14)
$lCore = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 255, 224, 130))
$g.FillEllipse($lCore, 376, 422, 24, 40)
$lCore.Dispose()
$sil.Dispose()
Save-Canvas $bmp $g "char_mbah.png"

# 3. Raka Peeking Silhouette (Young traveler by doorway)
$bmp, $g = New-Canvas 460 960
$sil = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 6, 6, 8))
$g.FillEllipse($sil, 195, 130, 84, 96)
$torso = New-Object System.Drawing.Drawing2D.GraphicsPath
$torso.AddPolygon([System.Drawing.PointF[]]@(
    (New-Object System.Drawing.PointF(185, 222)),
    (New-Object System.Drawing.PointF(285, 226)),
    (New-Object System.Drawing.PointF(302, 540)),
    (New-Object System.Drawing.PointF(285, 920)),
    (New-Object System.Drawing.PointF(238, 920)),
    (New-Object System.Drawing.PointF(228, 600)),
    (New-Object System.Drawing.PointF(212, 920)),
    (New-Object System.Drawing.PointF(162, 920)),
    (New-Object System.Drawing.PointF(165, 520))
))
$g.FillPath($sil, $torso); $torso.Dispose()
$sil.Dispose()
Save-Canvas $bmp $g "char_raka.png"

# 4. Tall Imposing Patih / Royal Guardian Shadow Silhouette (Shot 7 climax!)
$bmp, $g = New-Canvas 520 1080
$sil = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 4, 5, 8))
# Tall royal silhouette with high Javanese kuluk / headdress & draped ceremonial cloak
$g.FillEllipse($sil, 212, 118, 94, 108)
$kuluk = New-Object System.Drawing.Drawing2D.GraphicsPath
$kuluk.AddPolygon([System.Drawing.PointF[]]@(
    (New-Object System.Drawing.PointF(220, 128)),
    (New-Object System.Drawing.PointF(236, 48)),
    (New-Object System.Drawing.PointF(282, 48)),
    (New-Object System.Drawing.PointF(298, 128))
))
$g.FillPath($sil, $kuluk); $kuluk.Dispose()
$cloak = New-Object System.Drawing.Drawing2D.GraphicsPath
$cloak.AddBezier(212, 220, 125, 270, 95, 620, 72, 1040)
$cloak.AddLine(72, 1040, 448, 1040)
$cloak.AddBezier(448, 1040, 425, 620, 395, 270, 306, 220)
$cloak.CloseFigure()
$g.FillPath($sil, $cloak); $cloak.Dispose()
# Faint eerie pale eyes
$eyes = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(180, 215, 232, 255))
$g.FillEllipse($eyes, 240, 162, 9, 6)
$g.FillEllipse($eyes, 268, 162, 9, 6)
$eyes.Dispose()
$sil.Dispose()
Save-Canvas $bmp $g "char_patih_shadow.png"

# 5. Subtle Drifting Mist Band
$bmp, $g = New-Canvas 2160 640
$mRand = New-Object System.Random(1909)
for ($m = 0; $m -lt 22; $m++) {
    $mx = [float]($mRand.Next(80, 2080))
    $my = [float]($mRand.Next(140, 500))
    $mrx = [float]($mRand.Next(260, 540))
    $mry = [float]($mRand.Next(70, 155))
    $ma = $mRand.Next(18, 36)
    Draw-RadialGlow $g $mx $my $mrx $mry `
        ([System.Drawing.Color]::FromArgb($ma, 205, 215, 228)) `
        ([System.Drawing.Color]::FromArgb(0, 180, 195, 210))
}
Save-Canvas $bmp $g "mist_band.png"

# 6. Header + Vignette Overlay
$bmp, $g = New-Canvas
$topVig = New-Object System.Drawing.Drawing2D.LinearGradientBrush(
    (New-Object System.Drawing.Rectangle(0, 0, $W, 380)),
    [System.Drawing.Color]::FromArgb(225, 4, 4, 4),
    [System.Drawing.Color]::FromArgb(0, 4, 4, 4),
    90.0
)
$g.FillRectangle($topVig, 0, 0, $W, 380); $topVig.Dispose()

$botVig = New-Object System.Drawing.Drawing2D.LinearGradientBrush(
    (New-Object System.Drawing.Rectangle(0, 1260, $W, 660)),
    [System.Drawing.Color]::FromArgb(0, 4, 4, 4),
    [System.Drawing.Color]::FromArgb(245, 4, 4, 4),
    90.0
)
$g.FillRectangle($botVig, 0, 1260, $W, 660); $botVig.Dispose()

$spacedTitle = ($story.title.ToCharArray() -join " ")
$titleFont = New-Object System.Drawing.Font("Georgia", 24, [System.Drawing.FontStyle]::Regular)
$tagFont   = New-Object System.Drawing.Font("Segoe UI", 16, [System.Drawing.FontStyle]::Regular)
$sfCenter  = New-Object System.Drawing.StringFormat
$sfCenter.Alignment = [System.Drawing.StringAlignment]::Center

$titleBrush = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(225, 228, 198, 148))
$g.DrawString($spacedTitle, $titleFont, $titleBrush, ($W / 2.0), 118, $sfCenter)
$tagBrush = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(165, 210, 198, 178))
$g.DrawString($story.subtitle_tag, $tagFont, $tagBrush, ($W / 2.0), 174, $sfCenter)

$titleFont.Dispose(); $tagFont.Dispose(); $titleBrush.Dispose(); $tagBrush.Dispose(); $sfCenter.Dispose()
Save-Canvas $bmp $g "overlay_header.png"

# 7. Auto-generated Crisp Serif Subtitles for all 8 shots (auto-wrapped cleanly!)
function Save-Subtitle([string]$fileName, [string]$speaker, [string]$text, [bool]$isDialogue) {
    $bmp, $g = New-Canvas
    $sf = New-Object System.Drawing.StringFormat
    $sf.Alignment = [System.Drawing.StringAlignment]::Center

    $subFont = New-Object System.Drawing.Font("Georgia", 30, [System.Drawing.FontStyle]::Regular)
    $spkFont = New-Object System.Drawing.Font("Georgia", 19, [System.Drawing.FontStyle]::Bold)
    $shadowBrush = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(230, 0, 0, 0))

    $yBase = 1410
    if ($speaker -ne "") {
        $spkBrush = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(235, 234, 184, 98))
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
    $rectShadow = New-Object System.Drawing.RectangleF(82, ($yBase + 3), ($W - 160), 360)
    $rectText   = New-Object System.Drawing.RectangleF(80, $yBase, ($W - 160), 360)
    $g.DrawString($text, $subFont, $shadowBrush, $rectShadow, $sf)
    $g.DrawString($text, $subFont, $txtBrush, $rectText, $sf)

    $subFont.Dispose(); $spkFont.Dispose(); $shadowBrush.Dispose(); $txtBrush.Dispose(); $sf.Dispose()
    Save-Canvas $bmp $g $fileName
}

foreach ($shot in $manifest.shots) {
    $fn = ("sub_shot{0:D2}.png" -f [int]$shot.id)
    Save-Subtitle $fn $shot.speaker $shot.text ($shot.role -eq "dialogue")
}

Write-Output "BLITAR_2D_READY: $OutDir"
