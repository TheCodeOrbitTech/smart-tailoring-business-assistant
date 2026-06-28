# Run this script in PowerShell to copy the generated images into the project assets folder
# Right-click in the folder and "Open PowerShell here", or paste into any PowerShell window

$srcOld = "C:\Users\DELL\.gemini\antigravity\brain\046d2d6d-23fc-4d41-8e53-998e1127155c\"
$srcNew = "C:\Users\DELL\.gemini\antigravity\brain\cd007f74-b989-4dcd-86c0-7f11b19a95b5\"
$dst = "C:\Users\DELL\OneDrive\Dokumen\smart tailoring business assistant\assets\"

# Remove invalid placeholder files (38 bytes) if they exist
Remove-Item "${dst}architecture_diagram.png" -ErrorAction SilentlyContinue
Remove-Item "${dst}workflow_diagram.png"     -ErrorAction SilentlyContinue
Remove-Item "${dst}project_banner.png"       -ErrorAction SilentlyContinue
Remove-Item "${dst}youtube_thumbnail.png"    -ErrorAction SilentlyContinue

# Copy the real PNG files
Copy-Item "${srcOld}architecture_diagram_1782483470043.png" "${dst}architecture_diagram.png" -Force
Copy-Item "${srcOld}workflow_diagram_1782483482047.png"     "${dst}workflow_diagram.png"     -Force
Copy-Item "${srcOld}project_banner_1782483494018.png"       "${dst}project_banner.png"       -Force
Copy-Item "${srcNew}youtube_thumbnail_1782624638135.png"    "${dst}youtube_thumbnail.png"    -Force

# Verify
Get-Item "${dst}*.png" | Select-Object Name, @{N='Size (KB)';E={[math]::Round($_.Length/1KB,1)}}
Write-Host "`nDone! All images copied to assets/" -ForegroundColor Green
