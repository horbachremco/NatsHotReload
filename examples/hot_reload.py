import os
import sys
import time
import subprocess

def run_app():
    from natsapi import NatsAPI, SubjectRouter
    from pydantic import BaseModel
    import time

    class Message(BaseModel):
        message: str

    class Person(BaseModel):
        first_name: str
        last_name: str

    app = NatsAPI("natsapi")
    router = SubjectRouter()

    @router.request("persons.greet", result=Message)
    async def greet_person(app: NatsAPI, person: Person):
        msg = f"Hi {person.first_name} {person.last_name}! (reload test: {time.strftime('%H:%M:%S')})"
        return {"message": msg}

    app.include_router(router)
    app.run()

def run_server():
    cmd = [sys.executable, "-c", "from examples.hot_reload import run_app; run_app()"]
    return subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)

def check_syntax(file_path):
    try:
        with open(file_path, 'r') as f:
            compile(f.read(), file_path, 'exec')
        return True
    except SyntaxError as e:
        print(f"❌ Syntax error in {os.path.basename(file_path)} line {e.lineno}: {e}")
        return False

def main():
    print(f"🔍 Hot reload starting")
    py_files = []
    for root, _, files in os.walk(os.getcwd()):
        for file in files:
            if file.endswith(".py"):
                py_files.append(os.path.join(root, file))
    for file in py_files:
        if not check_syntax(file):
            print("❌ Fix syntax errors before starting")
            sys.exit(1)
    mtimes = {file: os.path.getmtime(file) for file in py_files}
    process = run_server()
    server_running = True
    print("⚡ Server running - press Ctrl+C to stop ⚡")
    try:
        while True:
            time.sleep(1)
            if server_running and process.poll() is not None:
                stdout, stderr = process.communicate()
                if stderr:
                    print(f"❌ Runtime error: {stderr.splitlines()[0]}")
                    print("  Save any file to restart")
                server_running = False
            for file in py_files:
                if os.path.exists(file):
                    current_mtime = os.path.getmtime(file)
                    if current_mtime > mtimes[file]:
                        print(f"🔄 File changed: {os.path.basename(file)}")
                        mtimes[file] = current_mtime
                        if check_syntax(file):
                            if server_running:
                                process.terminate()
                                try:
                                    process.wait(timeout=1)
                                except subprocess.TimeoutExpired:
                                    process.kill()
                            process = run_server()
                            server_running = True
                            print("✅ Server " + ("restarted" if server_running else "started"))
                        else:
                            print("❌ Fix syntax errors and save to restart")
    except KeyboardInterrupt:
        if server_running:
            process.terminate()
        print("\n👋 Server stopped")

if __name__ == "__main__":
    main()