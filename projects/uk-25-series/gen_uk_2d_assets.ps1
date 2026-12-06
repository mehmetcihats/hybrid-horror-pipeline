# Generates crisp 1024x1024 TikTok/Shorts Avatar + 9 UK Gothic Organic 2D Silhouettes
# for THE LANTERN SHADE (@lanternshade) using smooth Bezier anatomy & warm lantern glow!
Add-Type -AssemblyName System.Drawing
$baseDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$brandDir = Join-Path $baseDir "brand"
$outDir = Join-Path $baseDir "assets_2d"
New-Item -ItemType Directory -Force -Path $brandDir,$outDir | Out-Null

function New-Canvas([int]$w, [int]$h) {
    $bmp = New-Object System.Drawing.Bitmap($w, $h, [System.Drawing.Imaging.PixelFormat]::Format32bppArgb)
    $g = [System.Drawing.Graphics]::FromImage($bmp)
    $g.SmoothingMode = [System.Drawing.Drawing2D.SmoothingMode]::AntiAlias
    $g.InterpolationMode = [System.Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
    $g.PixelOffsetMode = [System.Drawing.Drawing2D.PixelOffsetMode]::HighQuality
    $g.TextRenderingHint = [System.Drawing.Text.TextRenderingHint]::AntiAliasGridFit
    $g.Clear([System.Drawing.Color]::Transparent)
    return @($bmp, $g)
}

function Save-Canvas($bmp, $g, [string]$fullPath) {
    $bmp.Save($fullPath, [System.Drawing.Imaging.ImageFormat]::Png)
    $g.Dispose(); $bmp.Dispose()
}

function Draw-Glow($g, [float]$cx, [float]$cy, [float]$rx, [float]$ry, $c1, $c2) {
    $p = New-Object System.Drawing.Drawing2D.GraphicsPath
    $p.AddEllipse(($cx - $rx), ($cy - $ry), ($rx * 2), ($ry * 2))
    $b = New-Object System.Drawing.Drawing2D.PathGradientBrush($p)
    $b.CenterColor = $c1; $b.SurroundColors = @($c2)
    $g.FillPath($b, $p); $b.Dispose(); $p.Dispose()
}

function Draw-TaperedCurve($g, [float]$x0, [float]$y0, [float]$cx, [float]$cy, [float]$x1, [float]$y1, [float]$wStart, [float]$wEnd, $col) {
    $steps = 22
    for ($s = 0; $s -lt $steps; $s++) {
        $t0 = $s / [float]$steps; $t1 = ($s + 1) / [float]$steps
        $ax = (1-$t0)*(1-$t0)*$x0 + 2*(1-$t0)*$t0*$cx + $t0*$t0*$x1
        $ay = (1-$t0)*(1-$t0)*$y0 + 2*(1-$t0)*$t0*$cy + $t0*$t0*$y1
        $bx = (1-$t1)*(1-$t1)*$x0 + 2*(1-$t1)*$t1*$cx + $t1*$t1*$x1
        $by = (1-$t1)*(1-$t1)*$y0 + 2*(1-$t1)*$t1*$cy + $t1*$t1*$y1
        $ww = $wStart + ($wEnd - $wStart) * $t0
        $p = New-Object System.Drawing.Pen($col, $ww)
        $p.StartCap = [System.Drawing.Drawing2D.LineCap]::Round
        $p.EndCap = [System.Drawing.Drawing2D.LineCap]::Round
        $g.DrawLine($p, $ax, $ay, $bx, $by); $p.Dispose()
    }
}

function Draw-Leaf($g, [float]$cx, [float]$cy, [float]$ang, [float]$len, [float]$wid, $br) {
    $st = $g.Save()
    $g.TranslateTransform($cx, $cy); $g.RotateTransform($ang)
    $p = New-Object System.Drawing.Drawing2D.GraphicsPath
    $p.AddBezier(0, 0, ($len*0.35), (-$wid), ($len*0.75), (-$wid*0.65), $len, 0)
    $p.AddBezier($len, 0, ($len*0.75), ($wid*0.65), ($len*0.35), $wid, 0, 0)
    $p.CloseFigure(); $g.FillPath($br, $p); $p.Dispose()
    $g.Restore($st)
}

$colDark = [System.Drawing.Color]::FromArgb(255, 6, 5, 6)
$brDark  = New-Object System.Drawing.SolidBrush($colDark)

# =========================================================
# 0. Brand Avatar: THE LANTERN SHADE (1024x1024 Gothic Storm Lantern)
# =========================================================
$bmp, $g = New-Canvas 1024 1024
$g.Clear([System.Drawing.Color]::FromArgb(255, 6, 7, 10))
Draw-Glow $g 512 460 460 460 ([System.Drawing.Color]::FromArgb(160, 145, 92, 36)) ([System.Drawing.Color]::FromArgb(0, 6, 7, 10))
Draw-Glow $g 512 455 230 245 ([System.Drawing.Color]::FromArgb(225, 255, 182, 68)) ([System.Drawing.Color]::FromArgb(0, 255, 130, 28))
Draw-Glow $g 512 455 95 110 ([System.Drawing.Color]::FromArgb(250, 255, 244, 185)) ([System.Drawing.Color]::FromArgb(0, 255, 195, 75))
# Gothic pointed arch silhouette above lantern
$archPen = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(130, 212, 174, 108), 4)
$g.DrawEllipse($archPen, 74, 74, 876, 876); $archPen.Dispose()
# Storm lantern silhouette cage
$cagePen = New-Object System.Drawing.Pen($colDark, 14)
$g.DrawArc($cagePen, 412, 190, 200, 170, 180, 180)
$g.FillRectangle($brDark, 444, 278, 136, 36)
$g.FillRectangle($brDark, 418, 314, 188, 22)
$g.FillRectangle($brDark, 424, 578, 176, 34)
$g.FillRectangle($brDark, 404, 610, 216, 26)
$g.DrawLine($cagePen, 444, 336, 434, 580)
$g.DrawLine($cagePen, 580, 336, 590, 580)
$cagePen.Dispose()
$wireP = New-Object System.Drawing.Pen($colDark, 6)
$g.DrawLine($wireP, 456, 385, 568, 535)
$g.DrawLine($wireP, 568, 385, 456, 535)
$wireP.Dispose()
# Inner flame teardrop
$fp = New-Object System.Drawing.Drawing2D.GraphicsPath
$fp.AddBezier(512, 395, 476, 452, 480, 502, 512, 510)
$fp.AddBezier(512, 510, 544, 502, 548, 452, 512, 395)
$flb = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 255, 248, 208))
$g.FillPath($flb, $fp); $fp.Dispose(); $flb.Dispose()
# Serif brand typography
$sf = New-Object System.Drawing.StringFormat; $sf.Alignment = [System.Drawing.StringAlignment]::Center
$f1 = New-Object System.Drawing.Font("Georgia", 36, [System.Drawing.FontStyle]::Regular)
$b1 = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(242, 236, 208, 156))
$g.DrawString("THE LANTERN SHADE", $f1, $b1, 512, 706, $sf)
$f2 = New-Object System.Drawing.Font("Segoe UI", 21, [System.Drawing.FontStyle]::Regular)
$b2 = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(175, 210, 194, 166))
$g.DrawString("BRITISH FOLKLORE · @lanternshade", $f2, $b2, 512, 772, $sf)
$f1.Dispose(); $b1.Dispose(); $f2.Dispose(); $b2.Dispose(); $sf.Dispose()
Save-Canvas $bmp $g (Join-Path $brandDir "the_lantern_shade_avatar.png")

# =========================================================
# 1. uk_oak_frame.png (Gnarled English oak boughs & ivy framing top corners)
# =========================================================
$bmp, $g = New-Canvas 1080 1920
Draw-TaperedCurve $g -35 580 130 435 310 340 42 13 $colDark
Draw-TaperedCurve $g 120 440 200 325 275 235 22 8 $colDark
Draw-TaperedCurve $g 215 390 325 365 425 395 15 5 $colDark
Draw-TaperedCurve $g 1115 530 940 390 775 310 40 13 $colDark
Draw-TaperedCurve $g 945 395 880 285 820 205 20 7 $colDark
foreach ($tip in @(@(310,340,1.0),@(275,235,0.92),@(425,395,0.78),@(775,310,0.96),@(820,205,0.88),@(165,380,0.85),@(915,355,0.85))) {
    $tx = [float]$tip[0]; $ty = [float]$tip[1]; $sc = [float]$tip[2]
    foreach ($a in @(-150,-110,-70,-30,10,50,100,145)) {
        Draw-Leaf $g $tx $ty $a (54 * $sc) (16 * $sc) $brDark
    }
}
Save-Canvas $bmp $g (Join-Path $outDir "uk_oak_frame.png")

# =========================================================
# 2. uk_yew_frame.png (Churchyard drooping yew branches & gothic silhouette)
# =========================================================
$bmp, $g = New-Canvas 1080 1920
Draw-TaperedCurve $g -30 450 180 340 430 375 36 10 $colDark
Draw-TaperedCurve $g 1110 430 890 320 650 365 36 10 $colDark
for ($x = 40; $x -le 410; $x += 44) {
    $y = 355 + [int](28 * [Math]::Sin($x * 0.015))
    Draw-TaperedCurve $g $x $y ($x + 12) ($y + 95) ($x - 8) ($y + 185) 8 2 $colDark
    foreach ($dy in @(45, 95, 145)) { Draw-Leaf $g $x ($y + $dy) 55 34 6 $brDark; Draw-Leaf $g $x ($y + $dy) 125 34 6 $brDark }
}
for ($x = 670; $x -le 1040; $x += 44) {
    $y = 345 + [int](28 * [Math]::Cos($x * 0.015))
    Draw-TaperedCurve $g $x $y ($x - 12) ($y + 95) ($x + 8) ($y + 185) 8 2 $colDark
    foreach ($dy in @(45, 95, 145)) { Draw-Leaf $g $x ($y + $dy) 55 34 6 $brDark; Draw-Leaf $g $x ($y + $dy) 125 34 6 $brDark }
}
Save-Canvas $bmp $g (Join-Path $outDir "uk_yew_frame.png")

# =========================================================
# 3. uk_watchman_lantern.png (Rural English Elder / Watchman in Coat, Flat Cap & Glowing Storm Lantern)
# =========================================================
$bmp, $g = New-Canvas 640 1020
# Warm glowing storm lantern behind wire cage!
Draw-Glow $g 488 455 155 165 ([System.Drawing.Color]::FromArgb(205, 255, 178, 62)) ([System.Drawing.Color]::FromArgb(0, 255, 130, 24))
Draw-Glow $g 488 455 55 68 ([System.Drawing.Color]::FromArgb(245, 255, 242, 180)) ([System.Drawing.Color]::FromArgb(0, 255, 190, 70))
# Head + English flat tweed cap
$g.FillEllipse($brDark, 212, 132, 82, 94)
$cap = New-Object System.Drawing.Drawing2D.GraphicsPath
$cap.AddBezier(195, 152, 205, 108, 290, 106, 305, 142)
$cap.AddLine(305, 142, 326, 154)
$cap.AddLine(326, 154, 195, 158)
$cap.CloseFigure(); $g.FillPath($brDark, $cap); $cap.Dispose()
# Long rural overcoat with natural shoulder cape & slight elder stoop
$coat = New-Object System.Drawing.Drawing2D.GraphicsPath
$coat.AddBezier(226, 224, 168, 258, 146, 400, 134, 680)
$coat.AddLine(134, 680, 166, 695)
$coat.AddLine(166, 695, 170, 965)
$coat.AddLine(170, 965, 232, 965)
$coat.AddLine(232, 965, 244, 710)
$coat.AddLine(244, 710, 266, 965)
$coat.AddLine(266, 965, 326, 965)
$coat.AddLine(326, 965, 324, 695)
$coat.AddLine(324, 695, 356, 680)
$coat.AddBezier(356, 680, 348, 420, 336, 262, 282, 224)
$coat.CloseFigure(); $g.FillPath($brDark, $coat); $coat.Dispose()
# Outstretched arm holding lantern handle
Draw-TaperedCurve $g 304 295 395 322 486 338 38 20 $colDark
# Storm lantern black cage over glowing flame
$cp = New-Object System.Drawing.Pen($colDark, 6)
$g.DrawArc($cp, 456, 336, 64, 72, 180, 180)
$g.FillRectangle($brDark, 466, 378, 44, 16)
$g.FillRectangle($brDark, 454, 394, 68, 10)
$g.FillRectangle($brDark, 456, 502, 64, 16)
$g.DrawLine($cp, 462, 404, 458, 504)
$g.DrawLine($cp, 514, 404, 518, 504)
$g.DrawLine($cp, 468, 425, 508, 488)
$g.DrawLine($cp, 508, 425, 468, 488)
$cp.Dispose()
Save-Canvas $bmp $g (Join-Path $outDir "uk_watchman_lantern.png")

# =========================================================
# 4. uk_traveler_coat.png (Modern/rural British coat silhouette leaning cautiously)
# =========================================================
$bmp, $g = New-Canvas 520 1000
$g.FillEllipse($brDark, 214, 128, 80, 92)
$tr = New-Object System.Drawing.Drawing2D.GraphicsPath
$tr.AddBezier(228, 218, 174, 248, 160, 380, 152, 620)
$tr.AddLine(152, 620, 178, 632)
$tr.AddLine(178, 632, 172, 970)
$tr.AddLine(172, 970, 232, 970)
$tr.AddLine(232, 970, 250, 645)
$tr.AddLine(250, 645, 274, 970)
$tr.AddLine(274, 970, 336, 970)
$tr.AddLine(336, 970, 326, 625)
$tr.AddLine(326, 625, 348, 612)
$tr.AddBezier(348, 612, 342, 380, 330, 248, 282, 218)
$tr.CloseFigure(); $g.FillPath($brDark, $tr); $tr.Dispose()
Save-Canvas $bmp $g (Join-Path $outDir "uk_traveler_coat.png")

# =========================================================
# 5. uk_victorian_lady.png (Victorian woman in bonnet/bun & long sweeping gown)
# =========================================================
$bmp, $g = New-Canvas 540 1020
$g.FillEllipse($brDark, 224, 128, 76, 88)
$g.FillEllipse($brDark, 198, 146, 38, 42) # Victorian bun/bonnet back
$vl = New-Object System.Drawing.Drawing2D.GraphicsPath
$vl.AddBezier(238, 216, 194, 248, 192, 360, 212, 438)
$vl.AddBezier(212, 438, 148, 610, 122, 810, 110, 990)
$vl.AddLine(110, 990, 412, 990)
$vl.AddBezier(412, 990, 398, 810, 372, 610, 310, 438)
$vl.AddBezier(310, 438, 330, 360, 328, 248, 286, 216)
$vl.CloseFigure(); $g.FillPath($brDark, $vl); $vl.Dispose()
Save-Canvas $bmp $g (Join-Path $outDir "uk_victorian_lady.png")

# =========================================================
# 6. uk_hooded_monk.png (Eerie medieval English abbey monk in deep cowl & robe)
# =========================================================
$bmp, $g = New-Canvas 560 1060
$hm = New-Object System.Drawing.Drawing2D.GraphicsPath
$hm.AddBezier(280, 96, 225, 110, 212, 185, 222, 232)
$hm.AddBezier(222, 232, 146, 290, 118, 640, 92, 1030)
$hm.AddLine(92, 1030, 468, 1030)
$hm.AddBezier(468, 1030, 442, 640, 414, 290, 338, 232)
$hm.AddBezier(338, 232, 348, 185, 335, 110, 280, 96)
$hm.CloseFigure(); $g.FillPath($brDark, $hm); $hm.Dispose()
Save-Canvas $bmp $g (Join-Path $outDir "uk_hooded_monk.png")

# =========================================================
# 7. uk_tall_shade.png (7-foot Highgate/Highwayman Victorian tall silhouette + pale eyes)
# =========================================================
$bmp, $g = New-Canvas 600 1120
# Tall Victorian hat / wide brim + towering long coat with ragged tails
$g.FillRectangle($brDark, 246, 60, 108, 86)
$g.FillRectangle($brDark, 210, 138, 180, 16)
$g.FillEllipse($brDark, 254, 150, 92, 102)
$ts = New-Object System.Drawing.Drawing2D.GraphicsPath
$ts.AddBezier(250, 248, 154, 286, 128, 560, 102, 1090)
$ts.AddLine(102, 1090, 222, 1042)
$ts.AddLine(222, 1042, 246, 1095)
$ts.AddLine(246, 1095, 300, 1048)
$ts.AddLine(300, 1048, 356, 1095)
$ts.AddLine(356, 1095, 382, 1042)
$ts.AddLine(382, 1042, 498, 1090)
$ts.AddBezier(498, 1090, 472, 560, 446, 286, 350, 248)
$ts.CloseFigure(); $g.FillPath($brDark, $ts); $ts.Dispose()
$eye = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(205, 220, 238, 255))
$g.FillEllipse($eye, 274, 194, 11, 6)
$g.FillEllipse($eye, 315, 194, 11, 6)
$eye.Dispose()
Save-Canvas $bmp $g (Join-Path $outDir "uk_tall_shade.png")

# =========================================================
# 8. uk_black_hound.png (Black Shuck — spectral English mastiff hound + glowing ember eyes!)
# =========================================================
$bmp, $g = New-Canvas 760 540
$hd = New-Object System.Drawing.Drawing2D.GraphicsPath
# Crouching stalking mastiff body, pointed ears, snout, muscular legs, low tail
$hd.AddPolygon([System.Drawing.PointF[]]@(
    (New-Object System.Drawing.PointF(150, 270)),
    (New-Object System.Drawing.PointF(108, 235)),
    (New-Object System.Drawing.PointF(74,  255)),
    (New-Object System.Drawing.PointF(145, 295)),
    (New-Object System.Drawing.PointF(175, 495)),
    (New-Object System.Drawing.PointF(225, 495)),
    (New-Object System.Drawing.PointF(248, 355)),
    (New-Object System.Drawing.PointF(442, 350)),
    (New-Object System.Drawing.PointF(476, 495)),
    (New-Object System.Drawing.PointF(528, 495)),
    (New-Object System.Drawing.PointF(536, 330)),
    (New-Object System.Drawing.PointF(602, 265)),
    (New-Object System.Drawing.PointF(682, 268)),
    (New-Object System.Drawing.PointF(692, 232)),
    (New-Object System.Drawing.PointF(620, 206)),
    (New-Object System.Drawing.PointF(604, 148)),
    (New-Object System.Drawing.PointF(572, 186)),
    (New-Object System.Drawing.PointF(546, 152)),
    (New-Object System.Drawing.PointF(532, 198)),
    (New-Object System.Drawing.PointF(452, 212)),
    (New-Object System.Drawing.PointF(238, 224))
))
$g.FillPath($brDark, $hd); $hd.Dispose()
# Faint glowing ember eye!
Draw-Glow $g 608 224 22 18 ([System.Drawing.Color]::FromArgb(220, 255, 130, 42)) ([System.Drawing.Color]::FromArgb(0, 255, 60, 10))
$eb = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(245, 255, 205, 110))
$g.FillEllipse($eb, 601, 219, 13, 8); $eb.Dispose()
Save-Canvas $bmp $g (Join-Path $outDir "uk_black_hound.png")

# =========================================================
# 9. uk_coach_phantom.png (Phantom Victorian stagecoach silhouette)
# =========================================================
$bmp, $g = New-Canvas 920 560
$g.FillRectangle($brDark, 240, 155, 440, 225)
$roofC = New-Object System.Drawing.Drawing2D.GraphicsPath
$roofC.AddBezier(220, 165, 320, 110, 600, 110, 700, 165)
$roofC.CloseFigure(); $g.FillPath($brDark, $roofC); $roofC.Dispose()
# Dim coach side lamp
Draw-Glow $g 685 215 62 62 ([System.Drawing.Color]::FromArgb(175, 255, 178, 72)) ([System.Drawing.Color]::FromArgb(0, 255, 130, 30))
# Spokes wheels
$wp = New-Object System.Drawing.Pen($colDark, 14)
$g.DrawEllipse($wp, 250, 330, 165, 165)
$g.DrawEllipse($wp, 515, 330, 165, 165)
$wp.Dispose()
$sp = New-Object System.Drawing.Pen($colDark, 6)
foreach ($cx in @(332, 597)) {
    foreach ($a in @(0, 45, 90, 135)) {
        $rad = $a * [Math]::PI / 180.0
        $g.DrawLine($sp, ($cx - 78*[Math]::Cos($rad)), (412 - 78*[Math]::Sin($rad)), ($cx + 78*[Math]::Cos($rad)), (412 + 78*[Math]::Sin($rad)))
    }
}
$sp.Dispose()
Save-Canvas $bmp $g (Join-Path $outDir "uk_coach_phantom.png")

# 10. mist_band.png
$bmp, $g = New-Canvas 2160 640
$mRand = New-Object System.Random(1612)
for ($m = 0; $m -lt 22; $m++) {
    $mx = [float]($mRand.Next(80, 2080)); $my = [float]($mRand.Next(140, 500))
    $mrx = [float]($mRand.Next(260, 540)); $mry = [float]($mRand.Next(70, 155))
    Draw-Glow $g $mx $my $mrx $mry ([System.Drawing.Color]::FromArgb(($mRand.Next(18, 34)), 200, 214, 232)) ([System.Drawing.Color]::FromArgb(0, 175, 195, 218))
}
Save-Canvas $bmp $g (Join-Path $outDir "mist_band.png")

$brDark.Dispose()
Write-Output "UK_2D_ASSETS_AND_AVATAR_READY"
