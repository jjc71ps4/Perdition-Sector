function New-PSCreditsDialog {
    param([string]$CreditsPath=(Join-Path (Split-Path -Parent $PSScriptRoot) 'Documentation\Credits.txt'))
    $window=New-Object Windows.Forms.Form
    $window.Text='Perdition Sector - Credits'
    $screen=[Windows.Forms.Screen]::PrimaryScreen.WorkingArea
    $window.ClientSize=New-Object Drawing.Size(([Math]::Min(900,[Math]::Max(500,$screen.Width-100))),([Math]::Min(700,[Math]::Max(420,$screen.Height-100))))
    $window.MinimumSize=New-Object Drawing.Size(500,420)
    $window.StartPosition='CenterParent';$window.Font=New-Object Drawing.Font('Segoe UI',10)
    $window.BackColor=[Drawing.Color]::FromArgb(25,27,30);$window.ForeColor=[Drawing.Color]::Gainsboro
    $window.AutoScaleMode=[Windows.Forms.AutoScaleMode]::Dpi
    $window.KeyPreview=$true
    $layout=New-Object Windows.Forms.TableLayoutPanel
    $layout.Dock='Fill';$layout.ColumnCount=1;$layout.RowCount=3;$layout.Padding=New-Object Windows.Forms.Padding(12)
    [void]$layout.RowStyles.Add((New-Object Windows.Forms.RowStyle([Windows.Forms.SizeType]::Absolute,40)))
    [void]$layout.RowStyles.Add((New-Object Windows.Forms.RowStyle([Windows.Forms.SizeType]::Percent,100)))
    [void]$layout.RowStyles.Add((New-Object Windows.Forms.RowStyle([Windows.Forms.SizeType]::Absolute,36)))
    $toolbar=New-Object Windows.Forms.TableLayoutPanel
    $toolbar.Dock='Fill';$toolbar.ColumnCount=3;$toolbar.RowCount=1
    [void]$toolbar.ColumnStyles.Add((New-Object Windows.Forms.ColumnStyle([Windows.Forms.SizeType]::Absolute,65)))
    [void]$toolbar.ColumnStyles.Add((New-Object Windows.Forms.ColumnStyle([Windows.Forms.SizeType]::Percent,100)))
    [void]$toolbar.ColumnStyles.Add((New-Object Windows.Forms.ColumnStyle([Windows.Forms.SizeType]::Absolute,110)))
    $label=New-Object Windows.Forms.Label;$label.Text='Search';$label.Dock='Fill';$label.TextAlign='MiddleLeft'
    $search=New-Object Windows.Forms.TextBox;$search.Name='CreditsSearch';$search.Dock='Fill'
    $next=New-Object Windows.Forms.Button;$next.Text='Find next';$next.Dock='Fill';$next.ForeColor=[Drawing.Color]::Black;$next.UseVisualStyleBackColor=$true
    [void]$toolbar.Controls.Add($label,0,0);[void]$toolbar.Controls.Add($search,1,0);[void]$toolbar.Controls.Add($next,2,0)
    $body=New-Object Windows.Forms.RichTextBox
    $body.Name='CreditsText';$body.Dock='Fill';$body.ReadOnly=$true;$body.DetectUrls=$true;$body.WordWrap=$true
    $body.ScrollBars='Vertical';$body.BackColor=[Drawing.Color]::FromArgb(32,34,38);$body.ForeColor=[Drawing.Color]::Gainsboro
    $body.Font=New-Object Drawing.Font('Segoe UI',10);$body.BorderStyle='None';$body.HideSelection=$false
    if ([IO.File]::Exists($CreditsPath)) { $body.Text=[IO.File]::ReadAllText($CreditsPath,[Text.Encoding]::UTF8) }
    else { $body.Text='Credits are missing from this setup folder. Extract the complete installer ZIP and open Credits again.' }
    $footer=New-Object Windows.Forms.TableLayoutPanel;$footer.Dock='Fill';$footer.ColumnCount=2
    [void]$footer.ColumnStyles.Add((New-Object Windows.Forms.ColumnStyle([Windows.Forms.SizeType]::Percent,100)))
    [void]$footer.ColumnStyles.Add((New-Object Windows.Forms.ColumnStyle([Windows.Forms.SizeType]::Absolute,95)))
    $status=New-Object Windows.Forms.Label;$status.Text='Thank you to the mod creators. Ctrl+F searches; links open in your browser.';$status.Dock='Fill';$status.TextAlign='MiddleLeft'
    $close=New-Object Windows.Forms.Button;$close.Text='Close';$close.Dock='Fill';$close.ForeColor=[Drawing.Color]::Black;$close.UseVisualStyleBackColor=$true
    $close.DialogResult=[Windows.Forms.DialogResult]::Cancel;$window.CancelButton=$close
    [void]$footer.Controls.Add($status,0,0);[void]$footer.Controls.Add($close,1,0)
    [void]$layout.Controls.Add($toolbar,0,0);[void]$layout.Controls.Add($body,0,1);[void]$layout.Controls.Add($footer,0,2)
    $window.Controls.Add($layout)
    $window.Tag=@{Body=$body;Search=$search;Next=$next;Status=$status}
    $next.Add_Click({
        $root=$this.FindForm();$ui=$root.Tag;$query=$ui.Search.Text
        if ([string]::IsNullOrWhiteSpace($query)) { $ui.Search.Focus();return }
        $position=$ui.Body.SelectionStart+$ui.Body.SelectionLength
        $found=$ui.Body.Find($query,$position,[Windows.Forms.RichTextBoxFinds]::None)
        if ($found -lt 0) { $found=$ui.Body.Find($query,0,[Windows.Forms.RichTextBoxFinds]::None) }
        if ($found -ge 0) { $ui.Body.ScrollToCaret();$ui.Status.Text='Found: '+$query }
        else { $ui.Status.Text='No match for: '+$query }
    })
    $search.Add_KeyDown({if ($_.KeyCode -eq [Windows.Forms.Keys]::Enter) {$this.FindForm().Tag.Next.PerformClick();$_.SuppressKeyPress=$true}})
    $window.Add_KeyDown({if ($_.Control -and $_.KeyCode -eq [Windows.Forms.Keys]::F) {$this.Tag.Search.Focus();$this.Tag.Search.SelectAll();$_.SuppressKeyPress=$true}})
    $body.Add_LinkClicked({
        $uri=$null
        if ([Uri]::TryCreate($_.LinkText,[UriKind]::Absolute,[ref]$uri) -and $uri.Scheme -eq 'https') {
            try { [void][Diagnostics.Process]::Start($_.LinkText) } catch { $this.FindForm().Tag.Status.Text='Could not open the link. Copy it into your browser.' }
        }
    })
    return $window
}
