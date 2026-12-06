param(
    [Parameter(Mandatory=$true)][string]$StoryPath,
    [Parameter(Mandatory=$true)][string]$OutDir
)

Add-Type -AssemblyName System.Drawing
$story = Get-Content $StoryPath -Raw -Encoding UTF8 | ConvertFrom-Json
New-Item -ItemType Directory -Force -Path $OutDir | Out-Null

$W = 1080; $H = 1920
$bmp = New-Object System.Drawing.Bitmap($W, $H, [System.Drawing.Imaging.PixelFormat]::Format32bppArgb)
$g = [System.Drawing.Graphics]::FromImage($bmp)
$g.SmoothingMode = [System.Drawing.Drawing2D.SmoothingMode]::AntiAlias
$g.TextRenderingHint = [System.Drawing.Text.TextRenderingHint]::AntiAliasGridFit
$g.Clear([System.Drawing.Color]::Transparent)

$topVig = New-Object System.Drawing.Drawing2D.LinearGradientBrush(
    (New-Object System.Drawing.Rectangle(0, 0, $W, 390)),
    [System.Drawing.Color]::FromArgb(232, 4, 4, 6),
    [System.Drawing.Color]::FromArgb(0, 4, 4, 6),
    90.0
)
$g.FillRectangle($topVig, 0, 0, $W, 390); $topVig.Dispose()

$botVig = New-Object System.Drawing.Drawing2D.LinearGradientBrush(
    (New-Object System.Drawing.Rectangle(0, 1240, $W, 680)),
    [System.Drawing.Color]::FromArgb(0, 4, 4, 6),
    [System.Drawing.Color]::FromArgb(245, 4, 4, 6),
    90.0
)
$g.FillRectangle($botVig, 0, 1240, $W, 680); $botVig.Dispose()

$sf = New-Object System.Drawing.StringFormat
$sf.Alignment = [System.Drawing.StringAlignment]::Center

$titleText = $story.title
$titleSize = if ($titleText.Length -gt 30) { 20 } elseif ($titleText.Length -gt 24) { 22 } else { 24 }
$spacedTitle = ($titleText.ToCharArray() -join " ")
if ($spacedTitle.Length -gt 50) { $spacedTitle = $titleText }

$titleFont  = New-Object System.Drawing.Font("Georgia", $titleSize, [System.Drawing.FontStyle]::Regular)
$tagFont    = New-Object System.Drawing.Font("Segoe UI", 15, [System.Drawing.FontStyle]::Regular)
$handleFont = New-Object System.Drawing.Font("Georgia", 15, [System.Drawing.FontStyle]::Italic)

$titleBrush  = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(235, 232, 204, 154))
$tagBrush    = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(175, 210, 200, 182))
$handleBrush = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(172, 224, 188, 124))

$titleRect = New-Object System.Drawing.RectangleF(45, 108, ($W - 90), 90)
$g.DrawString($spacedTitle, $titleFont, $titleBrush, $titleRect, $sf)
$g.DrawString($story.subtitle_tag, $tagFont, $tagBrush, ($W / 2.0), 178, $sf)
$g.DrawString(($story.brand_name + "  ·  " + $story.handle), $handleFont, $handleBrush, ($W / 2.0), 214, $sf)

$titleFont.Dispose(); $tagFont.Dispose(); $handleFont.Dispose()
$titleBrush.Dispose(); $tagBrush.Dispose(); $handleBrush.Dispose(); $sf.Dispose()

$bmp.Save((Join-Path $OutDir "overlay_header.png"), [System.Drawing.Imaging.ImageFormat]::Png)
$g.Dispose(); $bmp.Dispose()
