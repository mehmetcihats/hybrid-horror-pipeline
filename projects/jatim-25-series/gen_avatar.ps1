# Generates crisp 1024x1024 TikTok avatar logo for "Gelap Gulita"
Add-Type -AssemblyName System.Drawing
$outDir = "C:\Users\Sangar\.gemini\antigravity\scratch\hybrid-horror-pipeline\projects\jatim-25-series\brand"
New-Item -ItemType Directory -Force -Path $outDir | Out-Null
$outPath = Join-Path $outDir "gelap_gulita_avatar.png"

$S = 1024
$bmp = New-Object System.Drawing.Bitmap($S, $S, [System.Drawing.Imaging.PixelFormat]::Format32bppArgb)
$g = [System.Drawing.Graphics]::FromImage($bmp)
$g.SmoothingMode = [System.Drawing.Drawing2D.SmoothingMode]::AntiAlias
$g.TextRenderingHint = [System.Drawing.Text.TextRenderingHint]::AntiAliasGridFit
$g.Clear([System.Drawing.Color]::FromArgb(255, 7, 5, 4))

function Draw-Glow($g, [float]$cx, [float]$cy, [float]$rx, [float]$ry, $c1, $c2) {
    $p = New-Object System.Drawing.Drawing2D.GraphicsPath
    $p.AddEllipse(($cx - $rx), ($cy - $ry), ($rx * 2), ($ry * 2))
    $b = New-Object System.Drawing.Drawing2D.PathGradientBrush($p)
    $b.CenterColor = $c1; $b.SurroundColors = @($c2)
    $g.FillPath($b, $p); $b.Dispose(); $p.Dispose()
}

# Warm backlit kelir halo + bright pelita flame glow
Draw-Glow $g 512 480 460 460 ([System.Drawing.Color]::FromArgb(165, 138, 82, 32)) ([System.Drawing.Color]::FromArgb(0, 7, 5, 4))
Draw-Glow $g 512 465 250 250 ([System.Drawing.Color]::FromArgb(210, 255, 168, 54)) ([System.Drawing.Color]::FromArgb(0, 255, 120, 20))
Draw-Glow $g 512 465 110 120 ([System.Drawing.Color]::FromArgb(245, 255, 236, 158)) ([System.Drawing.Color]::FromArgb(0, 255, 180, 60))

# Silhouetted Javanese pendopo arch framing top
$dark = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 6, 4, 3))
$arch = New-Object System.Drawing.Drawing2D.GraphicsPath
$arch.AddPolygon([System.Drawing.PointF[]]@(
    (New-Object System.Drawing.PointF(150, 260)),
    (New-Object System.Drawing.PointF(512, 115)),
    (New-Object System.Drawing.PointF(874, 260)),
    (New-Object System.Drawing.PointF(830, 285)),
    (New-Object System.Drawing.PointF(512, 165)),
    (New-Object System.Drawing.PointF(194, 285))
))
$g.FillPath($dark, $arch); $arch.Dispose()

# Traditional clay/brass Pelita oil lamp silhouette + glowing flame teardrop
$flamePath = New-Object System.Drawing.Drawing2D.GraphicsPath
$flamePath.AddBezier(512, 330, 445, 425, 455, 510, 512, 520)
$flamePath.AddBezier(512, 520, 569, 510, 579, 425, 512, 330)
$flBrush = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 255, 244, 198))
$g.FillPath($flBrush, $flamePath); $flamePath.Dispose(); $flBrush.Dispose()

# Pelita vessel body
$g.FillRectangle($dark, 496, 518, 32, 24)
$bowl = New-Object System.Drawing.Drawing2D.GraphicsPath
$bowl.AddBezier(395, 542, 410, 620, 614, 620, 629, 542)
$bowl.CloseFigure()
$g.FillPath($dark, $bowl); $bowl.Dispose()
$g.FillRectangle($dark, 476, 600, 72, 26)
$g.FillRectangle($dark, 422, 624, 180, 22)

# Subtle thin circular gold emblem ring (looks awesome in TikTok circular crop!)
$ringPen = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(145, 228, 182, 108), 5)
$g.DrawEllipse($ringPen, 76, 76, 872, 872); $ringPen.Dispose()

# Clean spaced serif wordmark at bottom inside safe circle
$sf = New-Object System.Drawing.StringFormat; $sf.Alignment = [System.Drawing.StringAlignment]::Center
$f1 = New-Object System.Drawing.Font("Georgia", 46, [System.Drawing.FontStyle]::Regular)
$b1 = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(242, 236, 206, 152))
$g.DrawString("G E L A P   G U L I T A", $f1, $b1, 512, 705, $sf)
$f2 = New-Object System.Drawing.Font("Segoe UI", 22, [System.Drawing.FontStyle]::Regular)
$b2 = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(175, 212, 194, 164))
$g.DrawString("CERITA TAHAYUL JAWA TIMUR", $f2, $b2, 512, 778, $sf)

$f1.Dispose(); $b1.Dispose(); $f2.Dispose(); $b2.Dispose(); $sf.Dispose(); $dark.Dispose()
$bmp.Save($outPath, [System.Drawing.Imaging.ImageFormat]::Png)
$g.Dispose(); $bmp.Dispose()
Write-Output "AVATAR_READY: $outPath"
