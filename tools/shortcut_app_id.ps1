# Give a Windows shortcut (.lnk) the app's AppUserModelID so the taskbar groups the running app
# with it (app icon, pinning). Must match APP_ID in src/lecturehub/ui/app.py.
# Usage: powershell -NoProfile -File tools\shortcut_app_id.ps1 "<path to .lnk>" [LectureHub.App]
param([Parameter(Mandatory = $true)][string]$Shortcut, [string]$AppId = "LectureHub.App")
Add-Type -TypeDefinition @'
using System;
using System.Runtime.InteropServices;
[StructLayout(LayoutKind.Sequential, Pack = 4)] public struct PropertyKey { public Guid fmtid; public uint pid; }
[StructLayout(LayoutKind.Explicit)] public struct PropVariant {
    [FieldOffset(0)] public ushort vt; [FieldOffset(8)] public IntPtr p;
}
[ComImport, Guid("886D8EEB-8CF2-4446-8D02-CDBA1DBDCF99"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
public interface IPropertyStore {
    void GetCount(out uint c); void GetAt(uint i, out PropertyKey k); void GetValue(ref PropertyKey k, out PropVariant v);
    void SetValue(ref PropertyKey k, ref PropVariant v); void Commit();
}
[ComImport, Guid("0000010b-0000-0000-C000-000000000046"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
public interface IPersistFile {
    void GetClassID(out Guid g); [PreserveSig] int IsDirty();
    void Load([MarshalAs(UnmanagedType.LPWStr)] string f, uint mode);
    void Save([MarshalAs(UnmanagedType.LPWStr)] string f, bool remember);
    void SaveCompleted([MarshalAs(UnmanagedType.LPWStr)] string f); void GetCurFile([MarshalAs(UnmanagedType.LPWStr)] out string f);
}
public static class LnkAppId {
    public static void Set(string path, string id) {
        var link = Activator.CreateInstance(Type.GetTypeFromCLSID(new Guid("00021401-0000-0000-C000-000000000046")));
        ((IPersistFile)link).Load(path, 2);
        var key = new PropertyKey { fmtid = new Guid("9F4C2855-9F79-4B39-A8D0-E1D42DE1D5F3"), pid = 5 };
        var value = new PropVariant { vt = 31, p = Marshal.StringToCoTaskMemUni(id) };
        var store = (IPropertyStore)link;
        store.SetValue(ref key, ref value); store.Commit();
        ((IPersistFile)link).Save(path, true);
        Marshal.FreeCoTaskMem(value.p);
    }
}
'@
[LnkAppId]::Set((Resolve-Path $Shortcut).Path, $AppId)
Write-Output "AppUserModelID $AppId -> $Shortcut"
