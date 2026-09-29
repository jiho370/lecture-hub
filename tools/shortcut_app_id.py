"""Give a Windows shortcut (.lnk) the app's AppUserModelID so the taskbar groups the running app
with it (app icon, pinning). The id must match APP_ID in src/lecturehub/ui/app.py.

Plain ctypes COM (no pywin32/comtypes): ShellLink → IPersistFile.Load → IPropertyStore.SetValue
(System.AppUserModel.ID) → Commit → IPersistFile.Save.
Usage: .venv\\Scripts\\python.exe tools\\shortcut_app_id.py "<path to .lnk>" [...] [--id LectureHub.App]
       .venv\\Scripts\\python.exe tools\\shortcut_app_id.py --read "<path to .lnk>"
"""
from __future__ import annotations

import argparse
import ctypes
import sys
from ctypes import HRESULT, POINTER, WINFUNCTYPE, byref, c_uint32, c_ushort, c_void_p, c_wchar_p
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from lecturehub.ui.app import APP_ID

ole32 = ctypes.windll.ole32


class GUID(ctypes.Structure):
    _fields_ = [("data", ctypes.c_byte * 16)]


class PROPERTYKEY(ctypes.Structure):
    _fields_ = [("fmtid", GUID), ("pid", c_uint32)]


class PROPVARIANT(ctypes.Structure):
    _fields_ = [("vt", c_ushort), ("r1", c_ushort), ("r2", c_ushort), ("r3", c_ushort),
                ("value", c_void_p), ("extra", c_void_p)]


def _guid(text: str) -> GUID:
    guid = GUID()
    ole32.CLSIDFromString(c_wchar_p(text), byref(guid))
    return guid


def _call(obj: c_void_p, index: int, *args, argtypes=()):
    """Call vtable slot ``index`` of a COM object; a failing HRESULT raises OSError."""
    vtable = ctypes.cast(obj, POINTER(POINTER(c_void_p)))[0]
    return WINFUNCTYPE(HRESULT, c_void_p, *argtypes)(vtable[index])(obj, *args)


CLSID_SHELL_LINK = "{00021401-0000-0000-C000-000000000046}"
IID_PERSIST_FILE = "{0000010b-0000-0000-C000-000000000046}"
IID_PROPERTY_STORE = "{886D8EEB-8CF2-4446-8D02-CDBA1DBDCF99}"
PKEY_APP_USER_MODEL_ID = ("{9F4C2855-9F79-4B39-A8D0-E1D42DE1D5F3}", 5)
VT_LPWSTR = 31
# vtable slots: IUnknown 0-2; IPersistFile Load 5, Save 6; IPropertyStore GetValue 5, SetValue 6, Commit 7
QUERY_INTERFACE, RELEASE, LOAD, SAVE, GET_VALUE, SET_VALUE, COMMIT = 0, 2, 5, 6, 5, 6, 7


def _open(path: Path):
    persist, store = c_void_p(), c_void_p()
    ole32.CoCreateInstance(byref(_guid(CLSID_SHELL_LINK)), None, 1, byref(_guid(IID_PERSIST_FILE)), byref(persist))
    if not persist:
        raise OSError("ShellLink을 만들지 못했습니다")
    _call(persist, LOAD, c_wchar_p(str(path)), c_uint32(2), argtypes=(c_wchar_p, c_uint32))  # STGM_READWRITE
    _call(persist, QUERY_INTERFACE, byref(_guid(IID_PROPERTY_STORE)), byref(store), argtypes=(c_void_p, c_void_p))
    key = PROPERTYKEY(_guid(PKEY_APP_USER_MODEL_ID[0]), PKEY_APP_USER_MODEL_ID[1])
    return persist, store, key


def read(path: Path) -> str | None:
    persist, store, key = _open(path)
    value = PROPVARIANT()
    try:
        _call(store, GET_VALUE, byref(key), byref(value), argtypes=(c_void_p, c_void_p))
        return ctypes.wstring_at(value.value) if value.vt == VT_LPWSTR and value.value else None
    finally:
        ole32.PropVariantClear(byref(value))
        _call(store, RELEASE)
        _call(persist, RELEASE)


def stamp(path: Path, app_id: str = APP_ID) -> None:
    persist, store, key = _open(path)
    text = ctypes.create_unicode_buffer(app_id)
    value = PROPVARIANT(vt=VT_LPWSTR, value=ctypes.cast(text, c_void_p))
    try:
        _call(store, SET_VALUE, byref(key), byref(value), argtypes=(c_void_p, c_void_p))
        _call(store, COMMIT)
        _call(persist, SAVE, c_wchar_p(str(path)), ctypes.c_int(1), argtypes=(c_wchar_p, ctypes.c_int))
    finally:
        _call(store, RELEASE)
        _call(persist, RELEASE)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("shortcuts", nargs="+", type=Path)
    parser.add_argument("--id", default=APP_ID)
    parser.add_argument("--read", action="store_true", help="print the current id instead of setting it")
    args = parser.parse_args()
    ole32.CoInitialize(None)
    for shortcut in args.shortcuts:
        path = shortcut.resolve(strict=True)
        if args.read:
            print(f"{path}: {read(path)}")
        else:
            stamp(path, args.id)
            print(f"{path}: {read(path)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
