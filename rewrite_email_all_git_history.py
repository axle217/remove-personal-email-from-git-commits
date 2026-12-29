import subprocess
from pathlib import Path
import sys

# ================= CONFIGURATION =================

print("GitHub email history rewrite")
print("--------------------------------")

NEW_EMAIL = input("Enter your GitHub new email: ").strip()
YOUR_OLD_EMAIL = input("Enter your old email to replace: ").strip()


REPOS_FILE = Path("repos.txt")
BACKUP_DIR = Path("backups")
WORK_DIR = Path("rewritten")


# ==================================================


def run(command, cwd=None, capture=False):
    print(f"\n> {' '.join(map(str, command))}")

    result = subprocess.run(
        command,
        cwd=cwd,
        check=True,
        text=True,
        capture_output=capture
    )

    return result.stdout.strip() if capture else None


def get_emails(repo_path, work_path):
    """
    Return all unique author and committer emails
    from reachable commits.
    """

    output = run(
        [
            "git", "log",
            "--all",
            "--format=%ae%n%ce"
        ],
        cwd=work_path,
        capture=True
    )

    return set(
        email.strip()
        for email in output.splitlines()
        if email.strip()
    )


def process_repo(url, index, work_path):

    name = url.rstrip("/").split("/")[-1]

    if name.endswith(".git"):
        name = name[:-4]

    repo_name = f"{index:03d}_{name}"

    backup_path = BACKUP_DIR / f"{repo_name}.git"

    print("\n" + "=" * 65)
    print(f"Processing: {url}")
    print("=" * 65)

    # ------------------------------------------------
    # 1. CREATE OR REUSE BACKUP
    # ------------------------------------------------

    print("\n[1/6] Checking backup...")

    if backup_path.exists():
        print(f"Backup already exists, reusing: {backup_path}")
    else:
        run([
            "git", "clone", "--mirror",
            url, str(backup_path.resolve())
        ])

        run([
            "git", "config", "remote.origin.mirror", "false"
        ], cwd=work_path)

    # ------------------------------------------------
    # 2. CREATE OR REUSE WORKING COPY
    # ------------------------------------------------

    print("\n[2/6] Checking working copy...")

    if work_path.exists():
        print(f"Working copy already exists, reusing: {work_path}")
        run([
            "git", "config", "remote.origin.mirror", "false"
        ], cwd=work_path)
    else:
        run([
            "git", "clone", "--mirror",
            str(backup_path.resolve()),
            str(work_path.resolve())
        ])

    # ------------------------------------------------
    # 3. CHECK ORIGINAL EMAILS
    # ------------------------------------------------

    print("\n[3/6] Checking original email addresses...")

    original_emails = get_emails(work_path, work_path)

    if YOUR_OLD_EMAIL not in original_emails:
        print(
            f"Old email not found: {YOUR_OLD_EMAIL}"
        )
        print("No rewrite necessary for this repository.")
        return

    print("\nOriginal email addresses:")

    for email in sorted(original_emails):
        print(f"  {email}")

    # ------------------------------------------------
    # 4. REWRITE ONLY YOUR EMAIL
    # ------------------------------------------------

    print("\n[4/6] Rewriting email addresses...")

    old_email = YOUR_OLD_EMAIL.encode("utf-8")
    new_email = NEW_EMAIL.encode("utf-8")

    # Replace ONLY the exact matching email.
    # All other contributor emails remain unchanged.

    callback = (
        f"return {new_email!r} "
        f"if email == {old_email!r} "
        f"else email"
    )

    run([
        "git", "filter-repo",
        "--force",
        "--email-callback",
        callback
    ], cwd=work_path)

    # filter-repo removes origin intentionally.
    # Restore it for pushing.

    run([
        "git", "remote", "add",
        "origin", url
    ], cwd=work_path)

    # ------------------------------------------------
    # 5. VERIFY REWRITTEN HISTORY
    # ------------------------------------------------

    print("\n[5/6] Verifying rewritten history...")

    rewritten_emails = get_emails(work_path, work_path)

    print("\nRewritten email addresses:")

    for email in sorted(rewritten_emails):
        print(f"  {email}")

    # Check 1: Old email must no longer exist.

    if YOUR_OLD_EMAIL in rewritten_emails:
        raise RuntimeError(
            "Verification failed: old email still exists!"
        )

    # Check 2: New email must exist.

    if NEW_EMAIL not in rewritten_emails:
        raise RuntimeError(
            "Verification failed: new email not found!"
        )

    # Check 3: Every other original email must remain.

    original_other_emails = (
        original_emails - {YOUR_OLD_EMAIL}
    )

    missing_emails = (
        original_other_emails - rewritten_emails
    )

    if missing_emails:
        raise RuntimeError(
            "Verification failed: other contributor emails "
            f"are missing: {sorted(missing_emails)}"
        )

    print("\nEmail verification PASSED.")

    print(f"  Old email removed: {YOUR_OLD_EMAIL}")
    print(f"  New email present: {NEW_EMAIL}")
    print(
        f"  Other contributor emails preserved: "
        f"{len(original_other_emails)}"
    )

    print(f"\nFinished: {repo_name}")
    print(f"Backup: {backup_path}")
    print(f"Rewritten: {work_path}")


def main():

    if not NEW_EMAIL or not YOUR_OLD_EMAIL:
        print("ERROR: Both email addresses are required.")
        sys.exit(1)

    if NEW_EMAIL == YOUR_OLD_EMAIL:
        print("ERROR: New email and old email are identical.")
        sys.exit(1)

    if not REPOS_FILE.exists():
        print("ERROR: repos.txt not found.")
        sys.exit(1)

    BACKUP_DIR.mkdir(exist_ok=True)
    WORK_DIR.mkdir(exist_ok=True)

    urls = [
        line.strip()
        for line in REPOS_FILE.read_text().splitlines()
        if line.strip() and not line.strip().startswith("#")
    ]

    if not urls:
        print("No repositories found in repos.txt.")
        return

    print(f"\nRepositories found: {len(urls)}")
    print(f"Old email: {YOUR_OLD_EMAIL}")
    print(f"New email: {NEW_EMAIL}")

    print("\nIMPORTANT:")
    print("Only your specified old email will be replaced.")
    print("Other contributors' emails will remain unchanged.")

    confirmation = input(
        "\nThis will rewrite Git history. Type YES to continue: "
    ).strip()

    if confirmation != "YES":
        print("Cancelled.")
        return

    for index, url in enumerate(urls, start=1):

        name = url.rstrip("/").split("/")[-1]

        if name.endswith(".git"):
            name = name[:-4]

        repo_name = f"{index:03d}_{name}"
        work_path = WORK_DIR / f"{repo_name}.git"

        try:
            process_repo(url, index, work_path)

        except Exception as error:

            print(f"\nERROR processing {url}: {error}")
            print("Stopping. Previous backups are preserved.")
            sys.exit(1)

    # ------------------------------------------------
    # PUSH CONFIRMATION (ONCE)
    # ------------------------------------------------
    print("\n" + "=" * 65)
    print("PUSH CONFIRMATION")
    print("=" * 65)

    print(f"Repositories: {len(urls)}")
    print(f"Old email: {YOUR_OLD_EMAIL}")
    print(f"New email: {NEW_EMAIL}")

    print("\nWARNING:")
    print("This will force-push rewritten Git history.")
    print("Commit hashes will change.")
    print("Collaborators may need to resynchronize.")

    confirmation = input(
        "\nType PUSH to confirm pushing ALL repositories: "
    ).strip()

    if confirmation == "PUSH":

        # ------------------------------------------------
        # PUSH ALL REPOSITORIES
        # ------------------------------------------------

        for index, url in enumerate(urls, start=1):

            name = url.rstrip("/").split("/")[-1]

            if name.endswith(".git"):
                name = name[:-4]

            repo_name = f"{index:03d}_{name}"
            work_path = WORK_DIR / f"{repo_name}.git"

            print(f"\nPushing: {url}")

            run([
                "git", "push",
                "--force",
                "origin",
                "+refs/heads/*:refs/heads/*",
                "+refs/tags/*:refs/tags/*"
            ], cwd=work_path)

            print("\nPush completed successfully.")


    print("\n" + "=" * 65)
    print("ALL REPOSITORIES PROCESSED")
    print(f"New email: {NEW_EMAIL}")
    print("=" * 65)


if __name__ == "__main__":
    main()