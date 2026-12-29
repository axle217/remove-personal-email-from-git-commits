
import subprocess
import sys
from pathlib import Path

BACKUP_DIR = Path("backups")

def run(command, cwd):
    env = {
        **__import__("os").environ,
        "GIT_CONFIG_COUNT": "1",
        "GIT_CONFIG_KEY_0": "remote.origin.mirror",
        "GIT_CONFIG_VALUE_0": "false",
    }

    subprocess.run(
        command,
        cwd=cwd,
        check=True,
        env=env
    )

def main():
    backups = sorted(BACKUP_DIR.glob("*.git"))

    if not backups:
        print("ERROR: No backup repositories found!")
        sys.exit(1)

    print(f"Found {len(backups)} original backups.")

    for repo in backups:
        print(f"\nRepository: {repo.name}")

        remote = subprocess.check_output(
            ["git", "remote", "get-url", "origin"],
            cwd=repo,
            text=True
        ).strip()

        print(f"Remote: {remote}")

        refs = [
            "+refs/heads/*:refs/heads/*",
            "+refs/tags/*:refs/tags/*"
        ]

        print("Checking restoration (dry run)...")
        run(["git", "push", "--force", "--dry-run",
             "origin", *refs], repo)

    print("\nDry run completed for all repositories.")
    confirm = input(
        "\nRestore ORIGINAL GitHub histories? Type RESTORE: "
    )

    if confirm != "RESTORE":
        print("Cancelled. Nothing was pushed.")
        return

    for repo in backups:
        print(f"\nRestoring: {repo.name}")

        refs = [
            "+refs/heads/*:refs/heads/*",
            "+refs/tags/*:refs/tags/*"
        ]

        run(["git", "push", "--force",
             "origin", *refs], repo)

        print("Restored successfully!")

    print("\nALL ORIGINAL HISTORIES RESTORED.")

if __name__ == "__main__":
    main()
