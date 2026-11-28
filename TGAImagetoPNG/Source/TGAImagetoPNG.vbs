Dim fso, strDir, strCmd
Set fso    = CreateObject("Scripting.FileSystemObject")
strDir     = fso.GetParentFolderName(WScript.ScriptFullName)
strCmd     = "cmd /c set PYTHONPATH= & G:\Python\pythonw.exe " & Chr(34) & strDir & "\TGAImagetoPNG.py" & Chr(34)
CreateObject("WScript.Shell").Run strCmd, 0, False
