"""Publish only the named build sources to a new branch when run by the user."""
import datetime
from pathlib import Path
import shutil
import subprocess
import tempfile
import webbrowser

ROOT=Path(__file__).resolve().parents[1]
REPO="https://github.com/larpmaster95/AirBridge"
WORKFLOW=Path(".github/workflows/airdeck-r17.yml")
FILES=["README.md","build.sh","Build-Windows.cmd","src/AB.h","src/Rules.h","src/Spring.m","src/Night.m",
       "src/LaunchScreen.storyboard","src/App.m","src/Photos.m","src/Files.m","src/Maps.m","src/Web.m",
       "tests/test_build.py","tests/rules.c","tools/windows.py","tools/pack.py","tools/verify.py"]
def stage(repo,root=ROOT):
    target=repo/"airdeck-r17"
    if target.exists() or (repo/WORKFLOW).exists():
        raise RuntimeError("The target already contains R17. Run the existing workflow or use a clean repository.")
    for src in [*map(Path,FILES),WORKFLOW]:
        dst=repo/src if src==WORKFLOW else target/src
        dst.parent.mkdir(parents=True,exist_ok=True)
        source=root/src
        if src==WORKFLOW and not source.exists() and root.name=="airdeck-r17":
            source=root.parent/src
        if dst.resolve().is_relative_to(repo.resolve()) and source.is_file() and not source.is_symlink():
            shutil.copyfile(source,dst)
        else: raise RuntimeError("Missing or unsafe input: "+str(src))
def main():
    if not shutil.which("git"):
        raise SystemExit("Install Git for Windows or upload the source folder contents to your GitHub repo manually.")
    branch="airdeck-r17-"+datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%d-%H%M%S")
    print("This publishes the AirDeck source and workflow to a new branch in",REPO)
    print("The push starts a macOS Actions job that can use your GitHub Actions minutes. No change to main or your iPad.")
    if input("Type BUILD to continue: ").strip()!="BUILD":return
    with tempfile.TemporaryDirectory() as temp:
        repo=Path(temp)/"repo"
        subprocess.run(["git","clone","--depth","1","--single-branch","--branch","main",REPO+".git",str(repo)],check=True)
        def git(*args):
            subprocess.run(["git","-C",str(repo),*args],check=True)
        git("checkout","-b",branch)
        stage(repo)
        git("add","-f","--","airdeck-r17",WORKFLOW.as_posix())
        git("-c","user.name=AirDeck local builder","-c","user.email=airdeck@users.noreply.github.com","commit","-m","Build AirDeck R17 for iOS 12")
        git("push","origin","HEAD:refs/heads/"+branch)
        url=REPO+"/actions?query=branch%3A"+branch
        print(url);webbrowser.open(url)
if __name__=="__main__":main()
