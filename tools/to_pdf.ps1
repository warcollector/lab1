# Конвертує всі звіти submissions\lab*\*.docx у PDF через встановлений MS Word
$root = Split-Path -Parent $PSScriptRoot
$word = New-Object -ComObject Word.Application
$word.Visible = $false
try {
    Get-ChildItem "$root\submissions" -Recurse -Filter *.docx | ForEach-Object {
        $doc = $word.Documents.Open($_.FullName, $false, $true)
        $doc.Fields.Update() | Out-Null
        $pdf = [IO.Path]::ChangeExtension($_.FullName, ".pdf")
        $doc.SaveAs([ref]$pdf, [ref]17)
        "{0}: {1} pages" -f $_.Name, $doc.ComputeStatistics(2)
        $doc.Close($false)
    }
} finally { $word.Quit() }
