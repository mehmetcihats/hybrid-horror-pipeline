param(
    [Parameter(Mandatory=$true)][string]$OutDir
)

# Upgraded Organic 2D Silhouette Library for Gelap Gulita (East Java 25-Episode Series)
# Uses smooth multi-segment Bezier anatomy, tapered curved branches, feathered foliage clusters,
# and soft subtle rim-highlights so characters & trees look artistic, never blocky!
Add-Type -AssemblyName System.Drawing
New-Item -ItemType Directory -Force -Path $OutDir | Out-Null

$W = 1080
$H = 1920

function New-Canvas([int]$w = $W, [int]$h = $H) {
    $bmp = New-Object System.Drawing.Bitmap($w, $h, [System.Drawing.Imaging.PixelFormat]::Format32bppArgb)
    $g = [System.Drawing.Graphics]::FromImage($bmp)
    $g.SmoothingMode = [System.Drawing.Drawing2D.SmoothingMode]::AntiAlias
    $g.InterpolationMode = [System.Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
    $g.PixelOffsetMode = [System.Drawing.Drawing2D.PixelOffsetMode]::HighQuality
    $g.Clear([System.Drawing.Color]::Transparent)
    return @($bmp, $g)
}

function Save-Canvas($bmp, $g, [string]$name) {
    $bmp.Save((Join-Path $OutDir $name), [System.Drawing.Imaging.ImageFormat]::Png)
    $g.Dispose(); $bmp.Dispose()
}

function Draw-RadialGlow($g, [float]$cx, [float]$cy, [float]$rx, [float]$ry, $centerColor, $edgeColor) {
    $path = New-Object System.Drawing.Drawing2D.GraphicsPath
    $path.AddEllipse(($cx - $rx), ($cy - $ry), ($rx * 2), ($ry * 2))
    $brush = New-Object System.Drawing.Drawing2D.PathGradientBrush($path)
    $brush.CenterColor = $centerColor
    $brush.SurroundColors = @($edgeColor)
    $g.FillPath($brush, $path)
    $brush.Dispose(); $path.Dispose()
}

function Draw-TaperedCurve($g, [float]$x0, [float]$y0, [float]$cx, [float]$cy, [float]$x1, [float]$y1, [float]$wStart, [float]$wEnd, $col) {
    $steps = 20
    for ($s = 0; $s -lt $steps; $s++) {
        $t0 = $s / [float]$steps
        $t1 = ($s + 1) / [float]$steps
        $ax = (1-$t0)*(1-$t0)*$x0 + 2*(1-$t0)*$t0*$cx + $t0*$t0*$x1
        $ay = (1-$t0)*(1-$t0)*$y0 + 2*(1-$t0)*$t0*$cy + $t0*$t0*$y1
        $bx = (1-$t1)*(1-$t1)*$x0 + 2*(1-$t1)*$t1*$cx + $t1*$t1*$x1
        $by = (1-$t1)*(1-$t1)*$y0 + 2*(1-$t1)*$t1*$cy + $t1*$t1*$y1
        $ww = $wStart + ($wEnd - $wStart) * $t0
        $p = New-Object System.Drawing.Pen($col, $ww)
        $p.StartCap = [System.Drawing.Drawing2D.LineCap]::Round
        $p.EndCap = [System.Drawing.Drawing2D.LineCap]::Round
        $g.DrawLine($p, $ax, $ay, $bx, $by)
        $p.Dispose()
    }
}

function Draw-OrganicLeaf($g, [float]$cx, [float]$cy, [float]$angleDeg, [float]$len, [float]$wid, $brush) {
    $state = $g.Save()
    $g.TranslateTransform($cx, $cy)
    $g.RotateTransform($angleDeg)
    $p = New-Object System.Drawing.Drawing2D.GraphicsPath
    $p.AddBezier(0, 0, ($len * 0.35), (-$wid), ($len * 0.78), (-$wid * 0.7), $len, 0)
    $p.AddBezier($len, 0, ($len * 0.78), ($wid * 0.7), ($len * 0.35), $wid, 0, 0)
    $p.CloseFigure()
    $g.FillPath($brush, $p)
    $p.Dispose()
    $g.Restore($state)
}

$colDark = [System.Drawing.Color]::FromArgb(255, 6, 5, 5)
$brDark  = New-Object System.Drawing.SolidBrush($colDark)

# ---------------------------------------------------------
# 1. frame_kamboja_organik.png (Gnarled curved Javanese frangipani branches + pointed leaves)
# ---------------------------------------------------------
$bmp, $g = New-Canvas
Draw-TaperedCurve $g -30 620 120 470 295 380 38 14 $colDark
Draw-TaperedCurve $g 135 470 190 365 255 275 20 8 $colDark
Draw-TaperedCurve $g 220 415 315 395 410 420 15 6 $colDark
Draw-TaperedCurve $g 1110 540 945 415 795 340 36 13 $colDark
Draw-TaperedCurve $g 940 415 880 315 835 235 18 7 $colDark
foreach ($tip in @(@(295,380,1.0), @(255,275,0.92), @(410,420,0.80), @(795,340,0.96), @(835,235,0.88))) {
    $tx = [float]$tip[0]; $ty = [float]$tip[1]; $sc = [float]$tip[2]
    foreach ($ang in @(-145,-105,-65,-25,15,55,105)) {
        Draw-OrganicLeaf $g $tx $ty $ang (62 * $sc) (14 * $sc) $brDark
    }
}
Save-Canvas $bmp $g "frame_kamboja_organik.png"

# ---------------------------------------------------------
# 2. frame_bambu_rimbun.png (Curved arching Javanese bamboo culms + delicate lanceolate leaves)
# ---------------------------------------------------------
$bmp, $g = New-Canvas
Draw-TaperedCurve $g -10 1850 65 1050 185 260 26 9 $colDark
Draw-TaperedCurve $g 45 1880 110 1120 275 380 18 7 $colDark
Draw-TaperedCurve $g 1095 1860 1015 1040 885 240 28 9 $colDark
Draw-TaperedCurve $g 1025 1890 960 1180 820 410 17 6 $colDark
$rand = New-Object System.Random(25)
foreach ($node in @(@(145,520,1),@(172,340,1),@(245,450,1),@(105,780,1),@(925,480,-1),@(895,300,-1),@(845,460,-1),@(965,760,-1))) {
    $nx = [float]$node[0]; $ny = [float]$node[1]; $dir = [float]$node[2]
    Draw-TaperedCurve $g $nx $ny ($nx + $dir * 75) ($ny - 20) ($nx + $dir * 165) ($ny + 35) 5 2 $colDark
    for ($l = 0; $l -lt 7; $l++) {
        $lx = $nx + $dir * (35 + $l * 20)
        $ly = $ny - 8 + ($l * 5)
        $ang = if ($dir -gt 0) { -35 + $l * 16 } else { 215 - $l * 16 }
        Draw-OrganicLeaf $g $lx $ly $ang 58 6.5 $brDark
    }
}
Save-Canvas $bmp $g "frame_bambu_rimbun.png"

# ---------------------------------------------------------
# 3. frame_beringin_akar.png (Sacred Javanese banyan canopy + hanging aerial roots!)
# ---------------------------------------------------------
$bmp, $g = New-Canvas
Draw-TaperedCurve $g -40 420 210 290 480 320 44 12 $colDark
Draw-TaperedCurve $g 1120 390 860 270 610 310 42 12 $colDark
# Hanging aerial roots (akar gantung beringin)
foreach ($rx in @(95, 165, 245, 340, 740, 845, 935, 1005)) {
    $rLen = 280 + ($rx % 170)
    Draw-TaperedCurve $g $rx 325 ($rx + (($rx % 3) - 1) * 14) (325 + $rLen * 0.5) ($rx + (($rx % 2) * 12 - 6)) (325 + $rLen) 7 2 $colDark
}
# Leaf canopy clusters along top edge
for ($cx = 20; $cx -le 1060; $cx += 85) {
    $cy = 240 + [int](45 * [Math]::Sin($cx * 0.008))
    foreach ($a in @(-150,-110,-70,-30,10,50,120)) {
        Draw-OrganicLeaf $g $cx $cy $a 56 16 $brDark
    }
}
Save-Canvas $bmp $g "frame_beringin_akar.png"

# ---------------------------------------------------------
# 4. char_mbah_lentera.png (Detailed Javanese Elder + Blangkon + Sarong + Glowing Lantern)
# ---------------------------------------------------------
$bmp, $g = New-Canvas 540 980
# Realistic human head profile facing right + blangkon + mondolan
$g.FillEllipse($brDark, 198, 128, 76, 88)
$g.FillEllipse($brDark, 192, 114, 88, 42)
$g.FillEllipse($brDark, 174, 134, 34, 34)
# Slightly hunched dignified elder posture via smooth Bezier torso & sarong
$mb = New-Object System.Drawing.Drawing2D.GraphicsPath
$mb.AddBezier(212, 212, 168, 242, 148, 360, 154, 520)
$mb.AddBezier(154, 520, 152, 700, 146, 840, 142, 955)
$mb.AddLine(142, 955, 315, 955)
$mb.AddBezier(315, 955, 312, 740, 318, 520, 296, 320)
$mb.AddBezier(296, 320, 288, 250, 268, 218, 252, 212)
$mb.CloseFigure()
$g.FillPath($brDark, $mb); $mb.Dispose()
# Outstretched tapered arm holding hanging oil lantern
Draw-TaperedCurve $g 274 282 332 325 398 352 30 16 $colDark
# Lantern chain, warm radial glow, brass frame & glowing flame core
$chain = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(255, 18, 14, 10), 4)
$g.DrawLine($chain, 398, 352, 398, 405); $chain.Dispose()
Draw-RadialGlow $g 398 442 135 135 `
    ([System.Drawing.Color]::FromArgb(185, 255, 178, 66)) `
    ([System.Drawing.Color]::FromArgb(0, 255, 130, 30))
$g.FillRectangle($brDark, 375, 402, 46, 12)
$g.FillRectangle($brDark, 373, 468, 50, 14)
$lFlame = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 255, 232, 148))
$g.FillEllipse($lFlame, 386, 420, 24, 44); $lFlame.Dispose()
Save-Canvas $bmp $g "char_mbah_lentera.png"

# ---------------------------------------------------------
# 5. char_warga_pemuda.png (Natural proportioned young man leaning cautiously)
# ---------------------------------------------------------
$bmp, $g = New-Canvas 480 980
$g.FillEllipse($brDark, 198, 124, 78, 90)
$yp = New-Object System.Drawing.Drawing2D.GraphicsPath
$yp.AddBezier(214, 212, 168, 236, 152, 330, 162, 510)
$yp.AddBezier(162, 510, 156, 700, 150, 840, 148, 960)
$yp.AddLine(148, 960, 214, 960)
$yp.AddLine(214, 960, 234, 590)
$yp.AddLine(234, 590, 256, 960)
$yp.AddLine(256, 960, 322, 960)
$yp.AddBezier(322, 960, 318, 730, 316, 520, 308, 320)
$yp.AddBezier(308, 320, 302, 238, 276, 216, 258, 212)
$yp.CloseFigure()
$g.FillPath($brDark, $yp); $yp.Dispose()
Save-Canvas $bmp $g "char_warga_pemuda.png"

# ---------------------------------------------------------
# 6. char_perempuan_kebaya.png (Graceful Javanese woman with sanggul hair bun + kebaya + jarik)
# ---------------------------------------------------------
$bmp, $g = New-Canvas 480 980
$g.FillEllipse($brDark, 204, 126, 72, 86)
$g.FillEllipse($brDark, 174, 152, 42, 42) # Sanggul konde Jawa
$pk = New-Object System.Drawing.Drawing2D.GraphicsPath
$pk.AddBezier(216, 212, 182, 238, 176, 335, 192, 440)
$pk.AddBezier(192, 440, 166, 610, 162, 790, 166, 960)
$pk.AddLine(166, 960, 306, 960)
$pk.AddBezier(306, 960, 308, 790, 302, 600, 280, 440)
$pk.AddBezier(280, 440, 296, 335, 290, 238, 260, 212)
$pk.CloseFigure()
$g.FillPath($brDark, $pk); $pk.Dispose()
Save-Canvas $bmp $g "char_perempuan_kebaya.png"

# ---------------------------------------------------------
# 7. char_sopir_pekerja.png (Grassroots worker/driver in cap + jacket holding flashlight)
# ---------------------------------------------------------
$bmp, $g = New-Canvas 520 980
$g.FillEllipse($brDark, 194, 128, 80, 88)
$g.FillRectangle($brDark, 192, 118, 92, 24)
$g.FillRectangle($brDark, 252, 134, 48, 10) # Cap visor
$sp = New-Object System.Drawing.Drawing2D.GraphicsPath
$sp.AddBezier(206, 214, 156, 242, 146, 360, 156, 540)
$sp.AddLine(156, 540, 148, 960)
$sp.AddLine(148, 960, 218, 960)
$sp.AddLine(218, 960, 238, 610)
$sp.AddLine(238, 610, 264, 960)
$sp.AddLine(264, 960, 332, 960)
$sp.AddBezier(332, 960, 326, 720, 322, 520, 314, 320)
$sp.AddBezier(314, 320, 306, 240, 276, 218, 260, 214)
$sp.CloseFigure()
$g.FillPath($brDark, $sp); $sp.Dispose()
Draw-TaperedCurve $g 296 290 348 330 392 342 28 16 $colDark
# Subtle flashlight cone beam
Draw-RadialGlow $g 430 342 85 52 `
    ([System.Drawing.Color]::FromArgb(95, 220, 236, 255)) `
    ([System.Drawing.Color]::FromArgb(0, 180, 210, 255))
Save-Canvas $bmp $g "char_sopir_pekerja.png"

# ---------------------------------------------------------
# 8. char_pendaki_ransel.png (Hiker silhouette with large mountain backpack)
# ---------------------------------------------------------
$bmp, $g = New-Canvas 520 980
$g.FillEllipse($brDark, 224, 134, 78, 88)
# Large mountain carrier backpack on back (left side)
$pack = New-Object System.Drawing.Drawing2D.GraphicsPath
$pack.AddBezier(130, 175, 118, 245, 116, 445, 136, 520)
$pack.AddLine(136, 520, 218, 510)
$pack.AddLine(218, 510, 218, 195)
$pack.AddBezier(218, 195, 185, 165, 145, 165, 130, 175)
$pack.CloseFigure()
$g.FillPath($brDark, $pack); $pack.Dispose()
$hk = New-Object System.Drawing.Drawing2D.GraphicsPath
$hk.AddBezier(226, 218, 196, 260, 190, 440, 196, 560)
$hk.AddLine(196, 560, 188, 960)
$hk.AddLine(188, 960, 250, 960)
$hk.AddLine(250, 960, 266, 610)
$hk.AddLine(266, 610, 286, 960)
$hk.AddLine(286, 960, 348, 960)
$hk.AddBezier(348, 960, 342, 720, 336, 480, 326, 310)
$hk.AddBezier(326, 310, 316, 240, 294, 220, 278, 218)
$hk.CloseFigure()
$g.FillPath($brDark, $hk); $hk.Dispose()
Save-Canvas $bmp $g "char_pendaki_ransel.png"

# ---------------------------------------------------------
# 9. char_sosok_kuluk_patih.png (Imposing royal Javanese guardian with kuluk + cloak + faint eyes)
# ---------------------------------------------------------
$bmp, $g = New-Canvas 540 1100
$g.FillEllipse($brDark, 222, 124, 94, 108)
$kl = New-Object System.Drawing.Drawing2D.GraphicsPath
$kl.AddPolygon([System.Drawing.PointF[]]@(
    (New-Object System.Drawing.PointF(230, 134)),
    (New-Object System.Drawing.PointF(246, 50)),
    (New-Object System.Drawing.PointF(294, 50)),
    (New-Object System.Drawing.PointF(310, 134))
))
$g.FillPath($brDark, $kl); $kl.Dispose()
$ck = New-Object System.Drawing.Drawing2D.GraphicsPath
$ck.AddBezier(222, 226, 125, 280, 92, 650, 68, 1075)
$ck.AddLine(68, 1075, 472, 1075)
$ck.AddBezier(472, 1075, 448, 650, 415, 280, 316, 226)
$ck.CloseFigure()
$g.FillPath($brDark, $ck); $ck.Dispose()
$eye = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(185, 215, 232, 255))
$g.FillEllipse($eye, 250, 170, 9, 6)
$g.FillEllipse($eye, 278, 170, 9, 6)
$eye.Dispose()
Save-Canvas $bmp $g "char_sosok_kuluk_patih.png"

# ---------------------------------------------------------
# 10. char_sosok_tinggi_gelap.png (Looming towering forest/corridor shadow entity)
# ---------------------------------------------------------
$bmp, $g = New-Canvas 540 1140
$g.FillEllipse($brDark, 218, 72, 104, 118)
$tg = New-Object System.Drawing.Drawing2D.GraphicsPath
$tg.AddBezier(216, 182, 108, 228, 86, 520, 102, 1120)
$tg.AddLine(102, 1120, 438, 1120)
$tg.AddBezier(438, 1120, 454, 520, 432, 228, 324, 182)
$tg.CloseFigure()
$g.FillPath($brDark, $tg); $tg.Dispose()
# Subtle eerie pale pinpoint eyes
$eye2 = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(165, 215, 230, 245))
$g.FillEllipse($eye2, 248, 126, 8, 5)
$g.FillEllipse($eye2, 282, 126, 8, 5)
$eye2.Dispose()
Save-Canvas $bmp $g "char_sosok_tinggi_gelap.png"

# ---------------------------------------------------------
# 11. char_sosok_putih_kabut.png (Ethereal misty pale apparition in fog)
# ---------------------------------------------------------
$bmp, $g = New-Canvas 520 1020
Draw-RadialGlow $g 260 440 190 420 `
    ([System.Drawing.Color]::FromArgb(115, 210, 225, 242)) `
    ([System.Drawing.Color]::FromArgb(0, 150, 175, 205))
$ghostP = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(175, 212, 224, 238))
$g.FillEllipse($ghostP, 218, 130, 84, 96)
$gown = New-Object System.Drawing.Drawing2D.GraphicsPath
$gown.AddBezier(220, 220, 155, 310, 135, 680, 125, 960)
$gown.AddLine(125, 960, 395, 960)
$gown.AddBezier(395, 960, 385, 680, 365, 310, 300, 220)
$gown.CloseFigure()
$g.FillPath($ghostP, $gown); $gown.Dispose()
$hair = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(210, 10, 12, 16))
$g.FillEllipse($hair, 212, 122, 96, 84)
$hair.Dispose(); $ghostP.Dispose()
Save-Canvas $bmp $g "char_sosok_putih_kabut.png"

# ---------------------------------------------------------
# 12. prop_keranda_bayangan.png (Hovering Lampor shadow bier flanked by two dark figures)
# ---------------------------------------------------------
$bmp, $g = New-Canvas 960 480
Draw-RadialGlow $g 480 240 420 170 `
    ([System.Drawing.Color]::FromArgb(85, 165, 185, 215)) `
    ([System.Drawing.Color]::FromArgb(0, 80, 95, 120))
# Arched keranda cloth silhouette + carrying poles
$ker = New-Object System.Drawing.Drawing2D.GraphicsPath
$ker.AddBezier(250, 260, 290, 120, 670, 120, 710, 260)
$ker.AddLine(710, 315, 250, 315)
$ker.CloseFigure()
$g.FillPath($brDark, $ker); $ker.Dispose()
$g.FillRectangle($brDark, 120, 285, 720, 16)
# Flanking ghostly bearers
$g.FillEllipse($brDark, 152, 162, 54, 62)
$g.FillRectangle($brDark, 148, 224, 62, 185)
$g.FillEllipse($brDark, 754, 162, 54, 62)
$g.FillRectangle($brDark, 750, 224, 62, 185)
Save-Canvas $bmp $g "prop_keranda_bayangan.png"

# ---------------------------------------------------------
# 13. mist_band.png (Ultra-soft layered mist ribbon)
# ---------------------------------------------------------
$bmp, $g = New-Canvas 2160 640
$mRand = New-Object System.Random(2026)
for ($m = 0; $m -lt 22; $m++) {
    $mx = [float]($mRand.Next(80, 2080))
    $my = [float]($mRand.Next(140, 500))
    $mrx = [float]($mRand.Next(260, 540))
    $mry = [float]($mRand.Next(70, 155))
    $ma = $mRand.Next(18, 35)
    Draw-RadialGlow $g $mx $my $mrx $mry `
        ([System.Drawing.Color]::FromArgb($ma, 205, 215, 228)) `
        ([System.Drawing.Color]::FromArgb(0, 180, 195, 210))
}
Save-Canvas $bmp $g "mist_band.png"

$brDark.Dispose()
Write-Output "UPGRADED_2D_LIBRARY_READY: $OutDir"
