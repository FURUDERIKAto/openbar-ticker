Option Explicit
Dim fso, sh, dir, scriptPath, extraArgs, i, pyCmd, launched
Set fso = CreateObject("Scripting.FileSystemObject")
Set sh = CreateObject("WScript.Shell")
dir = fso.GetParentFolderName(WScript.ScriptFullName)
scriptPath = dir & "\openbar_ticker.pyw"

extraArgs = ""
For i = 0 To WScript.Arguments.Count - 1
    extraArgs = extraArgs & " """ & WScript.Arguments(i) & """"
Next

launched = False
On Error Resume Next
For Each pyCmd In Array("pythonw.exe", "pyw.exe")
    Err.Clear
    sh.Run pyCmd & " """ & scriptPath & """" & extraArgs, 0, False
    If Err.Number = 0 Then
        launched = True
        Exit For
    End If
Next
On Error GoTo 0

If Not launched Then
    MsgBox "Python (pythonw.exe / pyw.exe) was not found in PATH." & vbCrLf & _
           "Please install Python 3.10+ from https://www.python.org/ and add it to PATH.", _
           vbExclamation, "OpenBar Ticker"
End If
