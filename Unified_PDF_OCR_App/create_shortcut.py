import os
import sys

def create_vbs_shortcut():
    # Get paths
    desktop = os.path.join(os.path.join(os.environ['USERPROFILE']), 'Desktop')
    shortcut_path = os.path.join(desktop, 'PDF OCR App.lnk')

    current_dir = os.path.abspath(os.path.dirname(__file__))
    target_path = os.path.join(current_dir, 'run_app.bat')
    icon_path = os.path.join(current_dir, 'run_app.bat') # Or use an .ico file if available

    # VBS script to create shortcut
    vbs_script = f"""
Set oWS = WScript.CreateObject("WScript.Shell")
sLinkFile = "{shortcut_path}"
Set oLink = oWS.CreateShortcut(sLinkFile)
oLink.TargetPath = "{target_path}"
oLink.WorkingDirectory = "{current_dir}"
oLink.Description = "Launch Unified PDF OCR App"
oLink.WindowStyle = 1
oLink.Save
"""

    vbs_path = os.path.join(current_dir, "create_shortcut.vbs")

    try:
        with open(vbs_path, 'w') as f:
            f.write(vbs_script)

        os.system(f'cscript //nologo "{vbs_path}"')
        os.remove(vbs_path)
        print(f"Success! Shortcut created on Desktop: {shortcut_path}")
    except Exception as e:
        print(f"Error creating shortcut: {e}")

if __name__ == "__main__":
    if sys.platform == "win32":
        create_vbs_shortcut()
    else:
        print("This script is intended for Windows only. For other OS, please create a shortcut manually.")
