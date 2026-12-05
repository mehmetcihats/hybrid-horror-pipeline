param(
    [Parameter(Mandatory=$true)][string]$StoryPath,
    [Parameter(Mandatory=$true)][string]$OutDir
)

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

# 1. Organic framing palm tree silhouettes (planted cleanly into bottom beach shadow)
function Draw-Palm($g, [float]$baseX, [float]$baseY, [float]$topX, [float]$topY, [float]$ctrlX, [float]$ctrlY, [float]$scale) {
    $steps = 24
    for ($s = 0; $s -lt $steps; $s++) {
        $t0 = $s / [float]$steps
        $t1 = ($s + 1) / [float]$steps
        $x0 = (1-$t0)*(1-$t0)*$baseX + 2*(1-$t0)*$t0*$ctrlX + $t0*$t0*$topX
        $y0 = (1-$t0)*(1-$t0)*$baseY + 2*(1-$t0)*$t0*$ctrlY + $t0*$t0*$topY
        $x1 = (1-$t1)*(1-$t1)*$baseX + 2*(1-$t1)*$t1*$ctrlX + $t1*$t1*$topX
        $y1 = (1-$t1)*(1-$t1)*$baseY + 2*(1-$t1)*$t1*$ctrlY + $t1*$t1*$topY
        $wSeg = (28 - 14 * $t0) * $scale
        $pSeg = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(255, 8, 6, 5), $wSeg)
        $pSeg.StartCap = [System.Drawing.Drawing2D.LineCap]::Round
        $pSeg.EndCap = [System.Drawing.Drawing2D.LineCap]::Round
        $g.DrawLine($pSeg, $x0, $y0, $x1, $y1)
        $pSeg.Dispose()
    }
    $angles = @(-165, -140, -110, -75, -35, -10, 15, 38)
    $lengths = @(280, 320, 260, 240, 290, 330, 270, 210)
    for ($fi = 0; $fi -lt $angles.Length; $fi++) {
        $ang = $angles[$fi] * [Math]::PI / 180.0
        $len = $lengths[$fi] * $scale
        $midX = $topX + [Math]::Cos($ang) * ($len * 0.55)
        $midY = $topY + [Math]::Sin($ang) * ($len * 0.55) - 35 * $scale
        $endX = $topX + [Math]::Cos($ang) * $len
        $endY = $topY + [Math]::Sin($ang) * $len + 75 * $scale
        $ribPen = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(255, 8, 6, 5), (5.5 * $scale))
        $g.DrawBezier($ribPen, $topX, $topY, $midX, $midY, $midX, $midY, $endX, $endY)
        $ribPen.Dispose()
        $leafPen = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(255, 8, 6, 5), (3.0 * $scale))
        for ($li = 2; $li -le 18; $li++) {
            $lt = $li / 19.0
            $lx = (1-$lt)*(1-$lt)*$topX + 2*(1-$lt)*$lt*$midX + $lt*$lt*$endX
            $ly = (1-$lt)*(1-$lt)*$topY + 2*(1-$lt)*$lt*$midY + $lt*$lt*$endY
            $droopLen = (48 * [Math]::Sin($lt * [Math]::PI) + 14) * $scale
            $g.DrawLine($leafPen, $lx, $ly, ($lx + ([Math]::Cos($ang) * 0.35) * $droopLen), ($ly + $droopLen))
        }
        $leafPen.Dispose()
    }
}

$bmp, $g = New-Canvas
Draw-Palm $g 290 1760 115 350 220 960 1.05
Draw-Palm $g 980 1780 910 290 960 920 1.08
Save-Canvas $bmp $g "palms.png"

# 2. Creeping dark silhouette figure (for reveal shots)
$bmp, $g = New-Canvas 480 960
$ghostBrush = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 5, 6, 9))
$g.FillEllipse($ghostBrush, 185, 85, 92, 110)
$cloak = New-Object System.Drawing.Drawing2D.GraphicsPath
$cloak.AddBezier(192, 180, 120, 235, 95, 520, 72, 920)
$cloak.AddLine(72, 920, 375, 920)
$cloak.AddBezier(375, 920, 345, 510, 330, 240, 270, 180)
$cloak.CloseFigure()
$g.FillPath($ghostBrush, $cloak)
$cloak.Dispose()
$eyeBrush = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(185, 215, 235, 255))
$g.FillEllipse($eyeBrush, 242, 134, 9, 6)
$g.FillEllipse($eyeBrush, 259, 136, 8, 5)
$eyeBrush.Dispose()
$ghostBrush.Dispose()
Save-Canvas $bmp $g "creeping_figure.png"

# 3. Subtle coastal mist ribbon
$bmp, $g = New-Canvas 2160 700
$mRand = New-Object System.Random(77)
for ($m = 0; $m -lt 22; $m++) {
    $mx = [float]($mRand.Next(80, 2080))
    $my = [float]($mRand.Next(150, 560))
    $mrx = [float]($mRand.Next(260, 540))
    $mry = [float]($mRand.Next(75, 165))
    $ma = $mRand.Next(18, 38)
    Draw-RadialGlow $g $mx $my $mrx $mry `
        ([System.Drawing.Color]::FromArgb($ma, 205, 215, 228)) `
        ([System.Drawing.Color]::FromArgb(0, 180, 195, 210))
}
Save-Canvas $bmp $g "mist_band.png"

# 4. Cinematic top/bottom vignette + serif title & handle
$bmp, $g = New-Canvas
$topVig = New-Object System.Drawing.Drawing2D.LinearGradientBrush(
    (New-Object System.Drawing.Rectangle(0, 0, $W, 380)),
    [System.Drawing.Color]::FromArgb(220, 5, 4, 3),
    [System.Drawing.Color]::FromArgb(0, 5, 4, 3),
    90.0
)
$g.FillRectangle($topVig, 0, 0, $W, 380)
$topVig.Dispose()

$botVig = New-Object System.Drawing.Drawing2D.LinearGradientBrush(
    (New-Object System.Drawing.Rectangle(0, 1280, $W, 640)),
    [System.Drawing.Color]::FromArgb(0, 5, 4, 3),
    [System.Drawing.Color]::FromArgb(245, 5, 4, 3),
    90.0
)
$g.FillRectangle($botVig, 0, 1280, $W, 640)
$botVig.Dispose()

$spacedTitle = ($story.title.ToCharArray() -join " ")
$titleFont = New-Object System.Drawing.Font("Georgia", 26, [System.Drawing.FontStyle]::Regular)
$handleFont = New-Object System.Drawing.Font("Segoe UI", 20, [System.Drawing.FontStyle]::Regular)
$sfCenter = New-Object System.Drawing.StringFormat
$sfCenter.Alignment = [System.Drawing.StringAlignment]::Center

$titleBrush = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(220, 224, 196, 152))
$g.DrawString($spacedTitle, $titleFont, $titleBrush, ($W / 2.0), 125, $sfCenter)
$handleBrush = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(145, 210, 200, 185))
$g.DrawString($story.handle, $handleFont, $handleBrush, ($W / 2.0), 185, $sfCenter)

$titleFont.Dispose(); $handleFont.Dispose(); $titleBrush.Dispose(); $handleBrush.Dispose(); $sfCenter.Dispose()
Save-Canvas $bmp $g "overlay_header.png"

# 5. Subtitles generated dynamically per shot
function Save-Subtitle([string]$fileName, [string]$speaker, [string]$text, [bool]$isDialogue) {
    $bmp, $g = New-Canvas
    $sf = New-Object System.Drawing.StringFormat
    $sf.Alignment = [System.Drawing.StringAlignment]::Center

    $subFont = New-Object System.Drawing.Font("Georgia", 32, [System.Drawing.FontStyle]::Regular)
    $spkFont = New-Object System.Drawing.Font("Georgia", 20, [System.Drawing.FontStyle]::Bold)
    $shadowBrush = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(220, 0, 0, 0))

    $yBase = 1430
    if ($speaker -ne "") {
        $spkBrush = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(230, 228, 178, 96))
        $g.DrawString($speaker, $spkFont, $shadowBrush, ($W / 2.0 + 2), ($yBase - 46 + 2), $sf)
        $g.DrawString($speaker, $spkFont, $spkBrush, ($W / 2.0), ($yBase - 46), $sf)
        $spkBrush.Dispose()
    }

    $txtColor = if ($isDialogue) {
        [System.Drawing.Color]::FromArgb(255, 248, 214, 132)
    } else {
        [System.Drawing.Color]::FromArgb(255, 245, 242, 235)
    }
    $txtBrush = New-Object System.Drawing.SolidBrush($txtColor)
    $rectShadow = New-Object System.Drawing.RectangleF(72, ($yBase + 3), ($W - 140), 320)
    $rectText   = New-Object System.Drawing.RectangleF(70, $yBase, ($W - 140), 320)
    $g.DrawString($text, $subFont, $shadowBrush, $rectShadow, $sf)
    $g.DrawString($text, $subFont, $txtBrush, $rectText, $sf)

    $subFont.Dispose(); $spkFont.Dispose(); $shadowBrush.Dispose(); $txtBrush.Dispose(); $sf.Dispose()
    Save-Canvas $bmp $g $fileName
}

foreach ($shot in $story.shots) {
    $idx = 0
    foreach ($sub in $shot.subtitles) {
        $idx++
        Save-Subtitle ("sub_shot{0}_{1}.png" -f $shot.id, $idx) $sub.speaker $sub.text ($sub.role -eq "dialogue")
    }
}

Write-Output "LAYERS_READY: $OutDir"
