import sys
from pathlib import Path
from install_common import install,uninstall
from identity import HELPER_VERSION
def main():
 import tkinter as tk
 from tkinter import messagebox
 title=f'Hamage v{HELPER_VERSION}'
 root=tk.Tk();root.title(title);root.geometry('420x80');root.attributes('-topmost',True);tk.Label(root,text=f'Hamage Video Downloader v{HELPER_VERSION}',padx=20,pady=20).pack();root.update()
 try:
  if 'kaldir' in Path(sys.executable).stem.lower() or '--uninstall' in sys.argv:uninstall();text='Yerel yardımcı kaydı kaldırıldı. Videolarınız korunur.\nNative helper unregistered. Videos are preserved.'
  else:
   base=Path(sys.executable).parent if getattr(sys,'frozen',False) else Path(__file__).parent.parent
   folder=install(base/'native/HamageNative.exe');text='Yerel yardımcı kuruldu. Chrome / Edge eklentisini yükleyin.\nNative helper installed. Load the browser extension.\n\n'+folder
  messagebox.showinfo(title,text,parent=root)
 except Exception:messagebox.showerror(title,'İşlem tamamlanamadı. Paketi tamamen çıkarıp tekrar deneyin.\nExtract the entire package and try again.',parent=root)
 finally:root.destroy()
if __name__=='__main__':main()
