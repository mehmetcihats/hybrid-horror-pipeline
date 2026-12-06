# Generates a seamless full-width feathered top-vignette blend + crisp "GELAP GULITA · @gelapgulitaw" (1080x1920)
Add-Type -AssemblyName System.Drawing
$outPath = "C:\Users\Sangar\.gemini\antigravity\scratch\hybrid-horror-pipeline\projects\jatim-25-series\brand\patch_handle_gelapgulitaw.png"

$W = 1080; $H = 1920
$bmp = New-Object System.Drawing.Bitmap($W, $H, [System.Drawing.Imaging.PixelFormat]::Format32bppArgb)
$g = [System.Drawing.Graphics]::FromImage($bmp)
$g.SmoothingMode = [System.Drawing.Drawing2D.SmoothingMode]::AntiAlias
$g.TextRenderingHint = [System.Drawing.Text.TextRenderingHint]::AntiAliasGridFit
$g.Clear([System.Drawing.Color]::Transparent)

# Full-width seamless vertical gradient band (ZERO oval edges!)
# y=198..212 fades 0 -> 252 (stays cleanly below subtitle tag at y=178..198)
# y=212..246 solid 252 dark tint (completely hides old @gelapgulita)
# y=246..395 fades 252 -> 0 smoothly melting into the dark top vignette!
$rect = New-Object System.Drawing.Rectangle(0, 198, $W, 200)
$lgb = New-Object System.Drawing.Drawing2D.LinearGradientBrush(
    $rect,
    [System.Drawing.Color]::FromArgb(0, 4, 5, 7),
    [System.Drawing.Color]::FromArgb(0, 4, 5, 7),
    90.0
)
$cb = New-Object System.Drawing.Drawing2D.ColorBlend(4)
$cb.Positions = [float[]]@(0.0, 0.08, 0.25, 1.0)
$cb.Colors = [System.Drawing.Color[]]@(
    [System.Drawing.Color]::FromArgb(0, 4, 5, 7),
    [System.Drawing.Color]::FromArgb(250, 4, 5, 7),
    [System.Drawing.Color]::FromArgb(245, 4, 5, 7),
    [System.Drawing.Color]::FromArgb(0, 4, 5, 7)
)
$lgb.InterpolationColors = $cb
$g.FillRectangle($lgb, $rect)
$lgb.Dispose()

# Draw crisp new handle line
$sf = New-Object System.Drawing.StringFormat
$sf.Alignment = [System.Drawing.StringAlignment]::Center
$f = New-Object System.Drawing.Font("Georgia", 15, [System.Drawing.FontStyle]::Italic)
$b = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(178, 224, 188, 124))
$g.DrawString("GELAP GULITA  ·  @gelapgulitaw", $f, $b, ($W / 2.0), 214, $sf)

$f.Dispose(); $b.Dispose(); $sf.Dispose()
$bmp.Save($outPath, [System.Drawing.Imaging.ImageFormat]::Png)
$g.Dispose(); $bmp.Dispose()
Write-Output "SEAMLESS_PATCH_READY: $outPath"
