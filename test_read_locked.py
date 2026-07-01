import os
import sys

def copy_locked_file(src, dest):
    try:
        # On Windows, os.O_RDONLY | os.O_BINARY allows reading locked files if opened correctly
        # In Python 3, standard open() might fail, but os.open with O_RDONLY works on Windows
        # since it defaults to sharing read access.
        fd_src = os.open(src, os.O_RDONLY | os.O_BINARY)
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        fd_dest = os.open(dest, os.O_WRONLY | os.O_CREAT | os.O_TRUNC | os.O_BINARY)
        
        print("Reading locked file...")
        while True:
            chunk = os.read(fd_src, 64 * 1024) # 64KB chunks
            if not chunk:
                break
            os.write(fd_dest, chunk)
            
        os.close(fd_src)
        os.close(fd_dest)
        print("Copy of locked file succeeded!")
        return True
    except Exception as e:
        print("Failed to copy locked file:", e)
        return False

if __name__ == "__main__":
    src = r"C:\Users\SimiLemi\AppData\Local\Google\Chrome\User Data\Profile 1\Network\Cookies"
    dest = r"c:\Users\SimiLemi\Desktop\gp data collection\chrome_profile_scraper_ui\Profile 1\Network\Cookies"
    copy_locked_file(src, dest)
