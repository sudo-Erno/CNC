Attribute VB_Name = "BuildCNC"
' BuildCNC - builds the CNC router as native SolidWorks parts and assemblies.
'
' Reads output\placements.csv (written by src/export_sw.py) and:
'   1. converts each parts\<Part>.STEP into output\parts\<Part>.SLDPRT and assigns
'      its material from the CSV. An existing SLDPRT is left untouched.
'   2. builds the sub-assemblies CNC_Frame, CNC_Table, CNC_XCarriage, CNC_ZSlide
'      and the top assembly CNC_Router_Budget_300 in output\, every component fixed in place.
'
' Use: copy the whole sw\ folder to the Windows PC (BuildCNC.bas, parts\, output\).
'   Tools > Macro > New, save as BuildCNC.swp inside that sw\ folder,
'   in the VBA editor: File > Import File > BuildCNC.bas,
'   delete the empty module SolidWorks created and run main.
'   Before running: Tools > Options > Import > STEP: untick
'   "Import multiple bodies as parts" so each STEP opens as one part.
'
' Running it again replaces the SLDASM files and keeps the SLDPRT files.
' To float a moving group for mates: open CNC_Router_Budget_300, right-click the
' sub-assembly (CNC_Table, CNC_XCarriage, CNC_ZSlide) > Float.
Option Explicit

Const CSV_NAME As String = "placements.csv"
Const MAT_DB As String = "SOLIDWORKS Materials"

Dim swApp As SldWorks.SldWorks
Dim baseDir As String, outDir As String, partDir As String
Dim matWarn As String

Sub main()
    Set swApp = Application.SldWorks
    baseDir = swApp.GetCurrentMacroPathFolder & "\"
    outDir = baseDir & "output\"
    partDir = outDir & "parts\"
    If Dir(outDir & CSV_NAME) = "" Then
        MsgBox "Cannot find " & outDir & CSV_NAME & vbCrLf & _
               "Run src/export_sw.py and save this macro in the sw folder (next to parts\ and output\)."
        Exit Sub
    End If
    If Dir(partDir, vbDirectory) = "" Then MkDir partDir

    Dim rows As Collection, asmNames As Collection, r As Variant, a As Variant
    Set rows = ReadRows(outDir & CSV_NAME)
    If rows.Count = 0 Then
        MsgBox "No rows in " & outDir & CSV_NAME & vbCrLf & _
               "Run src/export_sw.py again.", vbExclamation
        Exit Sub
    End If
    Set asmNames = New Collection
    Dim seen As Object: Set seen = CreateObject("Scripting.Dictionary")
    For Each r In rows
        If Not seen.Exists("asm:" & r(0)) Then seen.Add "asm:" & r(0), True: asmNames.Add r(0)
    Next

    Dim busy As String
    busy = OpenConflicts(rows)
    If busy <> "" Then
        MsgBox "Open documents have the same name as CNC components:" & busy & vbCrLf & _
               "SolidWorks cannot open two files with the same name." & vbCrLf & _
               "Close them (File > Close All) and run the macro again."
        Exit Sub
    End If

    Dim existing As String
    For Each a In asmNames
        If Dir(outDir & a & ".SLDASM") <> "" Then existing = existing & vbCrLf & "  " & a & ".SLDASM"
    Next
    If existing <> "" Then
        If MsgBox("These will be replaced:" & existing & vbCrLf & _
                  "Changes made in those assemblies are lost (parts are not touched). Continue?", _
                  vbYesNo + vbExclamation) <> vbYes Then Exit Sub
        For Each a In asmNames
            swApp.CloseDoc outDir & a & ".SLDASM"
        Next
    End If

    ' 1) parts: STEP -> SLDPRT, only the missing ones
    ' every part is tried and the failures are listed at the end
    Dim made As Long, kept As Long, failed As String, why As String
    swApp.DocumentVisible False, swDocPART
    For Each r In rows
        If r(3) = "part" And Not seen.Exists("prt:" & r(2)) Then
            seen.Add "prt:" & r(2), True
            If Dir(partDir & r(2) & ".SLDPRT") <> "" Then
                kept = kept + 1
            Else
                why = ImportPart(CStr(r(2)), MaterialOf(r))
                If why = "" Then made = made + 1 Else failed = failed & vbCrLf & "  " & r(2) & ": " & why
            End If
        End If
    Next
    If failed <> "" Then
        swApp.DocumentVisible True, swDocPART
        MsgBox "Parts imported: " & made & ", existing: " & kept & vbCrLf & _
               "Could not convert:" & failed & vbCrLf & vbCrLf & _
               "Assemblies were not built. Converted parts are saved.", vbExclamation
        Exit Sub
    End If

    ' 2) assemblies in CSV order (sub-assemblies first, top last)
    For Each a In asmNames
        If Not BuildAssembly(CStr(a), rows) Then
            swApp.DocumentVisible True, swDocPART
            Exit Sub
        End If
    Next
    swApp.DocumentVisible True, swDocPART

    Dim msg As String
    msg = "Done." & vbCrLf & _
          "Parts imported: " & made & ", existing unchanged: " & kept & vbCrLf & _
          "Assemblies: " & asmNames.Count & " in " & outDir
    If matWarn <> "" Then msg = msg & vbCrLf & vbCrLf & "Material not found in '" & MAT_DB & "':" & matWarn
    MsgBox msg
End Sub

Function ReadRows(path As String) As Collection
    ' Reads the whole file and splits on LF: Line Input does not split on a bare LF
    ' and would read the CSV (written with LF) as a single line.
    Dim f As Integer, txt As String, lines() As String, i As Long
    Set ReadRows = New Collection
    f = FreeFile
    Open path For Binary Access Read As #f
    txt = Space$(LOF(f))
    Get #f, , txt
    Close #f
    txt = Replace(txt, vbCr, "")
    lines = Split(txt, vbLf)
    For i = 1 To UBound(lines)
        If Len(Trim(lines(i))) > 0 Then ReadRows.Add Split(lines(i), ",")
    Next
End Function

Function MaterialOf(r As Variant) As String
    If UBound(r) >= 16 Then MaterialOf = Trim(r(16))
End Function

Function BaseName(fileName As String) As String
    ' file name without folder or extension
    Dim b As String
    b = Mid(fileName, InStrRev(fileName, "\") + 1)
    If InStrRev(b, ".") > 0 Then b = Left(b, InStrRev(b, ".") - 1)
    BaseName = LCase(b)
End Function

Function OpenConflicts(rows As Collection) As String
    ' Open documents named like a component but from another folder.
    ' Unsaved imports (left over from a failed run) are closed.
    Dim docs As Variant, d As Variant, r As Variant, p As String, msg As String
    docs = swApp.GetDocuments
    If IsEmpty(docs) Then Exit Function
    For Each d In docs
        p = d.GetPathName
        For Each r In rows
            If p = "" Then
                If BaseName(d.GetTitle) = LCase(r(2)) Then
                    swApp.CloseDoc d.GetTitle
                    Exit For
                End If
            ElseIf BaseName(p) = LCase(r(2)) And LCase(p) <> LCase(CompPath(r)) Then
                msg = msg & vbCrLf & "  " & p
                Exit For
            End If
        Next
    Next
    OpenConflicts = msg
End Function

Function CompPath(r As Variant) As String
    If r(3) = "part" Then
        CompPath = partDir & r(2) & ".SLDPRT"
    Else
        CompPath = outDir & r(2) & ".SLDASM"
    End If
End Function

Function ArrayData(r As Variant) As Variant
    ' Val always reads a dot as the decimal separator, whatever the regional settings
    Dim d(15) As Double, i As Integer
    For i = 0 To 8
        d(i) = Val(UCase(r(4 + i)))
    Next
    For i = 0 To 2
        d(9 + i) = Val(UCase(r(13 + i))) / 1000#     ' mm -> m
    Next
    d(12) = 1#
    ArrayData = d
End Function

Function ImportPart(partName As String, matName As String) As String
    ' Returns "" when the STEP was converted, otherwise the reason it failed.
    Dim stepPath As String, importData As Object, errs As Long, warns As Long
    Dim doc As SldWorks.ModelDoc2, target As String
    stepPath = baseDir & "parts\" & partName & ".STEP"
    target = partDir & partName & ".SLDPRT"
    If Dir(stepPath) = "" Then
        ImportPart = "missing " & stepPath
        Exit Function
    End If
    Set importData = swApp.GetImportFileData(stepPath)
    Set doc = swApp.LoadFile4(stepPath, "r", importData, errs)
    If doc Is Nothing Then
        ImportPart = "could not import the STEP (error " & errs & ")"
        Exit Function
    End If
    If doc.GetType <> swDocPART Then
        ImportPart = "imported as an assembly; untick 'Import multiple bodies as parts' in Options > Import"
        swApp.CloseDoc doc.GetTitle
        Exit Function
    End If
    If matName <> "" Then SetMaterial doc, partName, matName
    If Not doc.Extension.SaveAs(target, swSaveAsCurrentVersion, swSaveAsOptions_Silent, Nothing, errs, warns) Then
        ' second try with the older call, which returns its own code
        Dim code As Long
        code = doc.SaveAs3(target, swSaveAsCurrentVersion, swSaveAsOptions_Silent)
        If code <> 0 Or Dir(target) = "" Then
            ImportPart = "could not save (error " & errs & ", warning " & warns & ", SaveAs3 " & code & _
                         ", bodies " & BodyCount(doc) & ", title '" & doc.GetTitle & "'" & _
                         ", read-only " & doc.IsOpenedReadOnly & ")"
            swApp.CloseDoc doc.GetTitle
            Exit Function
        End If
    End If
    swApp.CloseDoc doc.GetPathName
End Function

Sub SetMaterial(doc As SldWorks.ModelDoc2, partName As String, matName As String)
    ' A wrong name fails silently in SolidWorks, so read it back and report it.
    Dim part As SldWorks.PartDoc, cfg As String, db As String
    Set part = doc
    cfg = doc.ConfigurationManager.ActiveConfiguration.Name
    part.SetMaterialPropertyName2 cfg, MAT_DB, matName
    If part.GetMaterialPropertyName2(cfg, db) <> matName Then
        matWarn = matWarn & vbCrLf & "  " & partName & ": " & matName
    End If
End Sub

Function BodyCount(doc As SldWorks.ModelDoc2) As Long
    Dim part As SldWorks.PartDoc, bodies As Variant
    Set part = doc
    bodies = part.GetBodies2(swAllBodies, False)
    If Not IsEmpty(bodies) Then BodyCount = UBound(bodies) + 1
End Function

Function OpenComponent(path As String) As SldWorks.ModelDoc2
    Dim doc As SldWorks.ModelDoc2, errs As Long, warns As Long, t As Long
    Set doc = swApp.GetOpenDocumentByName(path)
    If doc Is Nothing Then
        If LCase(Right(path, 7)) = ".sldprt" Then t = swDocPART Else t = swDocASSEMBLY
        Set doc = swApp.OpenDoc6(path, t, swOpenDocOptions_Silent, "", errs, warns)
    End If
    If doc Is Nothing Then MsgBox "Could not open " & path & " (error " & errs & ")"
    Set OpenComponent = doc
End Function

Function BuildAssembly(asmName As String, rows As Collection) As Boolean
    Dim r As Variant, c As Variant, errs As Long, warns As Long
    ' AddComponent5 needs every component open in memory
    For Each r In rows
        If r(0) = asmName Then
            If OpenComponent(CompPath(r)) Is Nothing Then Exit Function
        End If
    Next

    Dim doc As SldWorks.ModelDoc2, asm As SldWorks.AssemblyDoc
    Set doc = swApp.NewDocument(swApp.GetUserPreferenceStringValue(swDefaultTemplateAssembly), 0, 0, 0)
    If doc Is Nothing Then
        MsgBox "No default assembly template (Options > Default Templates)."
        Exit Function
    End If
    Set asm = doc

    Dim mu As SldWorks.MathUtility, comp As SldWorks.Component2, comps As New Collection
    Set mu = swApp.GetMathUtility
    For Each r In rows
        If r(0) = asmName Then
            Set comp = asm.AddComponent5(CompPath(r), swAddComponentConfigOptions_CurrentSelectedConfig, _
                                         "", False, "", 0, 0, 0)
            If comp Is Nothing Then
                MsgBox "Could not insert " & CompPath(r) & " into " & asmName
                Exit Function
            End If
            comp.Transform2 = mu.CreateTransform(ArrayData(r))
            comps.Add comp
        End If
    Next

    doc.ClearSelection2 True
    For Each c In comps
        c.Select4 True, Nothing, False
    Next
    asm.FixComponent
    doc.ClearSelection2 True
    doc.ForceRebuild3 False
    doc.ShowNamedView2 "*Isometric", 7
    doc.ViewZoomtofit2

    ' SaveReferenced: without it a component with pending changes cancels the save silently
    Dim target As String, opts As Long, code As Long
    target = outDir & asmName & ".SLDASM"
    opts = swSaveAsOptions_Silent Or swSaveAsOptions_SaveReferenced
    If Not doc.Extension.SaveAs(target, swSaveAsCurrentVersion, opts, Nothing, errs, warns) Then
        code = doc.SaveAs3(target, swSaveAsCurrentVersion, opts)
        If code <> 0 Or Dir(target) = "" Then
            MsgBox "Could not save " & target & vbCrLf & _
                   "error " & errs & ", warning " & warns & ", SaveAs3 " & code & vbCrLf & _
                   "components with unsaved changes:" & DirtyComponents(comps), vbExclamation
            Exit Function
        End If
    End If
    BuildAssembly = True
End Function

Function DirtyComponents(comps As Collection) As String
    Dim c As Variant, m As SldWorks.ModelDoc2, seen As Object, msg As String
    Set seen = CreateObject("Scripting.Dictionary")
    For Each c In comps
        Set m = c.GetModelDoc2
        If Not m Is Nothing Then
            If m.GetSaveFlag And Not seen.Exists(m.GetTitle) Then
                seen.Add m.GetTitle, True
                msg = msg & vbCrLf & "  " & m.GetTitle
            End If
        End If
    Next
    If msg = "" Then msg = " none"
    DirtyComponents = msg
End Function
