# Windows PowerShell, STA. In-memory WPF layout only. No UI, HTML, network or browser.
$ErrorActionPreference='Stop'
Add-Type -AssemblyName WindowsBase,PresentationCore,PresentationFramework
function Measure-PanelOffset([double]$height) {
    $canvas = New-Object System.Windows.Controls.Canvas
    $canvas.Width=210
    $canvas.Height=80
    $canvas.ClipToBounds=$true
    $panel = New-Object System.Windows.Controls.Border
    $panel.Width=24
    $panel.Height=$height
    [void]$canvas.Children.Add($panel)
    [System.Windows.Controls.Canvas]::SetTop($panel,$canvas.Height/2)
    $canvas.Measure([System.Windows.Size]::new(210,80))
    $canvas.Arrange([System.Windows.Rect]::new(0,0,210,80))
    $panel.RenderTransform=[System.Windows.Media.TranslateTransform]::new(0,-$panel.ActualHeight/2)
    $canvas.UpdateLayout()
    $panel.TranslatePoint([System.Windows.Point]::new(0,0),$canvas).Y
}
function Measure-Clip([string]$sample){
    $area=New-Object System.Windows.Controls.Canvas
    $area.Width=75
    $area.Height=28
    $area.ClipToBounds=$true
    $run=New-Object System.Windows.Controls.TextBlock
    $run.Text=$sample
    $run.FontFamily=[System.Windows.Media.FontFamily]::new('Consolas')
    $run.FontSize=16
    $run.TextWrapping='NoWrap'
    [void]$area.Children.Add($run)
    $area.Measure([System.Windows.Size]::new(75,28))
    $area.Arrange([System.Windows.Rect]::new(0,0,75,28))
    $area.UpdateLayout()
    [ordered]@{content=$run.DesiredSize.Width;child=$run.ActualWidth;parent=$area.ActualWidth;parentClip=($run.DesiredSize.Width -gt $area.ActualWidth);ownClip=($run.DesiredSize.Width -gt $run.ActualWidth+0.001)}
}
$tall=Measure-PanelOffset 124
$short=Measure-PanelOffset 60
$long=Measure-Clip 'orchid violet poppy aster'
$tiny=Measure-Clip 'poppy'
if ($tall -ne -22 -or $short -ne 10) { throw 'Offset mismatch' }
if (-not $long.parentClip -or $long.ownClip -or $tiny.parentClip -or $tiny.ownClip) {throw 'Clipping mismatch'}
$result = [ordered]@{engine=[System.Windows.Controls.Canvas].Assembly.FullName; OS=[Environment]::OSVersion.VersionString;unit='device independent pixels'; R101=@{tall=$tall;short=$short}; R152=@{long=$long;short=$tiny}}
$raw=ConvertTo-Json $result -Depth 6
[IO.Directory]::CreateDirectory((Join-Path $PSScriptRoot 'results')) | Out-Null
[IO.File]::WriteAllText((Join-Path $PSScriptRoot 'results/layout.json'),$raw+[Environment]::NewLine)
$raw
