import time
import os
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler

FOLDER = r"C:\Users\User\Desktop\project"

class Handler(FileSystemEventHandler):
    def on_modified(self, event):
        if event.is_directory:
            return

        print("Change detected. Syncing to GitHub...")

        os.system("git add .")
        os.system('git commit -m "auto update"')
        os.system("git push")

observer = Observer()
observer.schedule(Handler(), FOLDER, recursive=True)

observer.start()
print("Watching folder...")

try:
    while True:
        time.sleep(2)
except KeyboardInterrupt:
    observer.stop()

observer.join()